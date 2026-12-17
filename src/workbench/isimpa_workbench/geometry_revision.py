"""Reviewed CAD correspondence bound to an immutable preview and document revision."""
from collections import Counter, defaultdict
import copy
import hashlib
import json
import math
import time
import uuid
import xml.etree.ElementTree as ET

from .contracts import EntityKind, ValidationError
from .model import NS
from .native_geometry_tools import records, flattened, mesh_groups, replace_geometry
from .native_planar import geometry_library
from .native_room import area as triangle_area
from .mapping_polygon import basis, local, world, sub, cross, dot

WB = '{' + NS + '}'
TOLERANCE = 1e-5


def physical_signature(rows):
    """Boundary signatures survive triangle order, diagonals and collinear seams."""
    engine = geometry_library()
    planes = {}
    for row in flattened(rows):
        points = row['points']
        frame = basis(points)
        normal = cross(frame[1], frame[2])
        if next((v for v in normal if abs(v) > 1e-8), 1) < 0:
            normal = [-v for v in normal]
        distance = dot(normal, points[0])
        key = tuple(round(v, 6) for v in normal) + (round(distance, 5),)
        if key not in planes:
            planes[key] = (frame, [])
        common, shapes = planes[key]
        shapes.append(engine.Polygon([local(p, common) for p in points]))
    result = []
    for frame, shapes in planes.values():
        merged = engine.union_all(shapes).simplify(TOLERANCE, preserve_topology=True)
        rings = []
        for polygon in engine.get_parts(merged):
            if polygon.geom_type != 'Polygon':
                continue
            for ring in [polygon.exterior, *polygon.interiors]:
                points = [tuple(round(v / TOLERANCE) for v in world(p, frame)) for p in list(ring.coords)[:-1]]
                variants = []
                for order in (points, list(reversed(points))):
                    variants.extend(tuple(order[i:] + order[:i]) for i in range(len(order)))
                rings.append(min(variants))
        result.append(tuple(sorted(rings)))
    return tuple(sorted(result))


def planar_overlap(parent, child):
    engine = geometry_library()
    triangles = flattened([child])
    frame = basis(triangles[0]['points'])
    normal = cross(frame[1], frame[2])
    def shape(row):
        polygons = []
        for face in flattened([row]):
            if all(abs(dot(normal, sub(point, frame[0]))) <= TOLERANCE for point in face['points']):
                polygons.append(engine.Polygon([local(point, frame) for point in face['points']]))
        return engine.union_all(polygons)
    old, new = shape(parent), shape(child)
    if old.is_empty or new.is_empty:
        return 0.0, new.area
    return old.intersection(new).area, new.area


def winding_agrees(parent, child):
    # Compare each child's triangle normal with the corresponding old plane.
    for face in flattened([child]):
        frame = basis(face['points'])
        normal = cross(frame[1], frame[2])
        for old in flattened([parent]):
            if all(abs(dot(normal, sub(point, frame[0]))) <= TOLERANCE for point in old['points']):
                other = basis(old['points'])
                if dot(normal, cross(other[1], other[2])) < 0:
                    return False
                break
    return True


def boundary_equivalent(parent, child):
    """Check actual boundaries where quantization puts equivalent points in adjacent bins."""
    faces = flattened([parent, child])
    frame = basis(faces[0]['points'])
    normal = cross(frame[1], frame[2])
    if any(abs(dot(normal, sub(point, frame[0]))) > TOLERANCE for face in faces for point in face['points']):
        return False
    engine = geometry_library()
    def domain(row):
        return engine.union_all([engine.Polygon([local(point, frame) for point in face['points']]) for face in flattened([row])])
    old, new = domain(parent), domain(child)
    return old.boundary.hausdorff_distance(new.boundary) <= TOLERANCE and old.symmetric_difference(new).area <= TOLERANCE * max(old.length, new.length)


def retained_triangulation(parent, incoming):
    """Keep conforming seam vertices when a CAD export has the same boundary."""
    incoming_faces = flattened([incoming])
    result = []
    for face in flattened([parent]):
        points = copy.deepcopy(face['points'])
        frame = basis(points)
        normal = cross(frame[1], frame[2])
        for candidate in incoming_faces:
            if all(abs(dot(normal, sub(point, frame[0]))) <= TOLERANCE for point in candidate['points']):
                other = basis(candidate['points'])
                if dot(normal, cross(other[1], other[2])) < 0:
                    points.reverse()
                break
        result.append(points)
    return result


def acoustic_meaning(doc, eid):
    node = doc.node_for(eid)
    front = node.find("p[@name='idmat']")
    # Unknown extension attributes stay part of conflict detection and history.
    attributes = {k: v for k, v in node.attrib.items()
                  if k.startswith(WB) and not any(word in k for word in ('cad_', 'entity_id', 'parents', 'appearance', 'group_path'))}
    properties = []
    for child in node:
        if child.tag == 'p' and child.get('name') in ('aire', 'idmat'):
            continue
        value = copy.deepcopy(child)
        for item in value.iter():
            for key in ('wxid', WB + 'entity_id', 'label'):
                item.attrib.pop(key, None)
        properties.append(ET.tostring(value, encoding='unicode'))
    return {'material': front.get('value') if front is not None else '0',
            'attributes': attributes, 'properties': properties, 'group': node.get(WB+'group_path','')}



def correspondence(doc, incoming):
    old = records(doc)
    signatures = defaultdict(list)
    old_by_id = {row['entityId']: row for row in old}
    def bounds(row):
        points = [point for face in flattened([row]) for point in face['points']]
        return tuple(min(point[axis] for point in points) for axis in range(3)) + tuple(max(point[axis] for point in points) for axis in range(3))
    old_bounds = {row['entityId']: bounds(row) for row in old}
    handles = defaultdict(list)
    for row in old:
        signatures[physical_signature([row])].append(row['entityId'])
        if row.get('handle'):
            handles[(row.get('sourceModelId', ''), row['handle'])].append(row['entityId'])
    counts = Counter((row.get('sourceModelId', ''), row.get('handle')) for row in incoming if row.get('handle'))
    answers = []
    for index, row in enumerate(incoming):
        exact = signatures.get(physical_signature([row]), [])
        if not exact:
            incoming_bounds = bounds(row)
            exact = [parent['entityId'] for parent in old
                     if all(abs(a - b) <= TOLERANCE for a, b in zip(old_bounds[parent['entityId']], incoming_bounds))
                     and boundary_equivalent(parent, row)]
        identity = (row.get('sourceModelId', ''), row.get('handle'))
        candidates = handles.get(identity, []) if identity[0] and counts[identity] == 1 else []
        collision = bool(exact and candidates and set(exact) != set(candidates))
        if collision:
            status, parents, reason = 'ambiguous', [], 'CAD identity and physical boundary disagree. Review this possible recycled identifier.'
        elif len(exact) == 1:
            if winding_agrees(old_by_id[exact[0]], row):
                status, parents, reason = 'unchanged', exact, 'Physical boundary agrees within 0.01 mm, independently of triangulation.'
            else:
                status, parents, reason = 'changed', exact, 'The same boundary has reversed orientation. Review side-sensitive acoustic settings.'
        elif exact:
            status, parents, reason = 'ambiguous', [], 'Several prior surfaces have this boundary.'
        elif candidates:
            status, parents, reason = 'changed', candidates if len(candidates) == 1 else [], 'Source-qualified CAD identity agrees. Confirm inheritance for the changed boundary.'
        else:
            status, parents, reason = 'new', [], 'No verified prior boundary. New surfaces start unassigned.'
        answers.append({'index': index, 'name': row['name'], 'group': row.get('layer', ''),
                        'status': status, 'previousIds': parents, 'candidates': list(dict.fromkeys(exact + candidates)),
                        'evidence': reason, 'needsReview': status in ('changed', 'ambiguous')})
    proposed_uses = Counter(eid for answer in answers for eid in answer['previousIds'])
    for answer in answers:
        if any(proposed_uses[eid] > 1 for eid in answer['previousIds']):
            answer.update(status='ambiguous', previousIds=[], needsReview=True,
                          evidence='Several incoming surfaces claim this prior identity. Review each correspondence explicitly.')
    # Only propose partitions among surfaces absent from unchanged matches.
    # A new coplanar panel beside a retained wall cannot become its child.
    retained = {eid for answer in answers if answer['status']=='unchanged' for eid in answer['previousIds']}
    pending = [answer for answer in answers if answer['status']=='new']
    for parent in old:
        if parent['entityId'] in retained:
            continue
        children = []
        total = 0.0
        for answer in pending:
            overlap, area = planar_overlap(parent, incoming[answer['index']])
            if area > 1e-10 and abs(overlap-area) <= max(1e-8, area*1e-7):
                children.append(answer)
                total += area
        parent_area = sum(triangle_area(face['points']) for face in flattened([parent]))
        if len(children)>1 and abs(total-parent_area)<=max(1e-8,parent_area*1e-7):
            # Union equality excludes overlapping copies masquerading as a split.
            if physical_signature([incoming[row['index']] for row in children])==physical_signature([parent]):
                for answer in children:
                    answer.update(status='split',previousIds=[parent['entityId']],candidates=[parent['entityId']],needsReview=True,evidence='Complete geometric partition of one prior surface. Confirm parent/child inheritance.')
    for answer in pending:
        if answer['status']!='new':
            continue
        child=incoming[answer['index']]
        parents=[]
        for parent in old:
            if parent['entityId'] in retained:
                continue
            overlap, _=planar_overlap(child,parent)
            parent_area=sum(triangle_area(face['points']) for face in flattened([parent]))
            if parent_area>1e-10 and abs(overlap-parent_area)<=max(1e-8,parent_area*1e-7):
                parents.append(parent)
        if len(parents)>1 and physical_signature(parents)==physical_signature([child]):
            answer.update(status='merge',previousIds=[row['entityId'] for row in parents],candidates=[row['entityId'] for row in parents],needsReview=True,evidence='Union of prior boundaries. Review material and acoustic settings conflicts.')
    return answers


def reference_review(doc, answers):
    from .legacy_geometry import read_face_group
    geometry = doc.geometry()
    faces = {(face.group_index, face.face_index): face for face in geometry.faces}
    changed = {parent for answer in answers if answer['status'] != 'unchanged' for parent in answer['previousIds']}
    retained = {parent for answer in answers for parent in answer['previousIds']}
    changed.update(face.entity_id for face in geometry.faces if face.entity_id not in retained)
    results = []
    nodes = {}
    for node in doc.root.iter('gr'):
        if not node.get('pointer') or not node.get('facesFile'):
            continue
        owner = doc.parent_for(node)
        while owner is not None and owner not in doc._node_ids:
            owner = doc._parents.get(owner)
        if owner is None:
            continue
        owner_id = doc._node_ids[owner]
        pairs = read_face_group(doc.working_member(node.get('facesFile')))
        parents = {faces[pair].entity_id for pair in pairs if pair in faces}
        if not parents.intersection(changed):
            continue
        key = str(node.get('wxid') or owner_id + '-' + str(len(results)))
        indices = [answer['index'] for answer in answers if parents.intersection(answer['previousIds'])]
        results.append({'id': key, 'ownerId': owner_id, 'name': doc.entity(owner_id).label,
                        'previousIds': sorted(parents), 'incomingIndexes': indices})
        nodes[key] = (node, owner)
    return results, nodes


def preview(service, did, doc, rows, data, filename, options):
    if not hasattr(service, 'geometry_previews'):
        service.geometry_previews = {}
    # Keep only recent previews, never evict a live document or modify its model.
    now = time.monotonic()
    service.geometry_previews = {k: v for k, v in service.geometry_previews.items() if now - v['created'] < 3600}
    if len(service.geometry_previews) >= 20:
        oldest = min(service.geometry_previews, key=lambda k: service.geometry_previews[k]['created'])
        del service.geometry_previews[oldest]
    answers = correspondence(doc, rows)
    used = {eid for row in answers for eid in row['previousIds']}
    removed = [{'id': row['entityId'], 'name': row['name']} for row in records(doc) if row['entityId'] not in used]
    references, reference_nodes = reference_review(doc, answers)
    layout = rows[0].get('cadLayout') if rows else None
    receiving_areas = []
    if layout:
        from .cad_layout import preview_layout, receiving_lookup
        layout, _, _ = preview_layout(doc, data, layout)
        lookup = receiving_lookup(doc, layout.get('sourceModelId'))
        for area in layout['areas']:
            entity = lookup.get(area['handle'])
            previous = json.loads(doc.node_for(entity.ref.entity_id).get(WB + 'mapping_polygon', '[]')) if entity else None
            receiving_areas.append({'name': area['name'], 'group': area['group'], 'handle': area['handle'],
                                    'pointsM': area['points'], 'existingId': entity.ref.entity_id if entity else None,
                                    'status': 'new' if entity is None else 'unchanged' if previous == area['points'] else 'changed'})
    token = str(uuid.uuid4())
    context = service.context(did)
    plan = {'previewId': token, 'sourceSha256': hashlib.sha256(data).hexdigest(),
            'rows': answers, 'removed': removed, 'documentRevision': context['revision'],
            'filename': filename, 'toleranceM': TOLERANCE, 'references': references, 'receivingAreas': receiving_areas}
    service.geometry_previews[token] = {'created': now, 'context': context, 'rows': copy.deepcopy(rows),
                                        'data': data, 'filename': filename, 'options': copy.deepcopy(options), 'plan': plan,
                                        'references': reference_nodes, 'layout': layout}
    return plan


def apply(service, did, doc, args):
    review = args.get('geometryReview')
    if not review:
        raise ValidationError('Preview and review this geometry update before applying it.')
    staged = getattr(service, 'geometry_previews', {}).get(review['previewId'])
    if staged is None or time.monotonic() - staged['created'] >= 3600:
        raise ValidationError('This geometry preview expired. Preview the file again.')
    if staged['context'] != service.context(did):
        raise ValidationError('The project changed after this preview. Preview the file again.')
    asset = service.assets.get(args.get('assetId'))
    if asset is None or hashlib.sha256(asset.read_bytes()).hexdigest() != staged['plan']['sourceSha256']:
        raise ValidationError('The CAD file changed after this preview. Preview it again.')
    choices = {row['index']: row for row in review['decisions']}
    if any(index<0 or index>=len(staged['rows']) for index in choices):
        raise ValidationError('The review contains an unknown incoming surface.')
    if len(choices) != len(review['decisions']):
        raise ValidationError('Each incoming surface needs a single review decision.')
    old_ids = {row['entityId'] for row in records(doc)}
    old_rows = {row['entityId']: row for row in records(doc)}
    incoming_rows = copy.deepcopy(staged['rows'])
    resolved = []
    for answer in staged['plan']['rows']:
        decision = choices.get(answer['index'])
        if answer['needsReview'] and (not decision or not decision.get('confirmed')):
            raise ValidationError('Confirm every changed or ambiguous surface correspondence.')
        parents = decision['previousIds'] if decision else answer['previousIds']
        if len(set(parents)) != len(parents) or any(eid not in old_ids for eid in parents):
            raise ValidationError('Choose existing, distinct prior surfaces.')
        if decision and decision.get('materialId') and doc.entity(decision['materialId']).ref.kind != EntityKind.MATERIAL:
            raise ValidationError('Choose a material for the reviewed assignment.')
        meanings = [acoustic_meaning(doc, eid) for eid in parents]
        conflict = len({json.dumps(value, sort_keys=True) for value in meanings}) > 1
        if conflict and (not decision or not decision.get('propertyParentId') or not decision.get('materialId')):
            raise ValidationError('Merged surfaces have different acoustic settings. Choose the inherited settings and material explicitly.')
        if decision and decision.get('propertyParentId'):
            if decision['propertyParentId'] not in parents:
                raise ValidationError('Choose inherited settings from one of the reviewed parents.')
            parents = [decision['propertyParentId']] + [eid for eid in parents if eid != decision['propertyParentId']]
        if len(parents) == 1:
            previous = old_rows[parents[0]]
            incoming = incoming_rows[answer['index']]
            if not incoming.get('appearance', {}).get('uvTriangles') and (physical_signature([previous]) == physical_signature([incoming]) or boundary_equivalent(previous, incoming)):
                incoming['trianglesM'] = retained_triangulation(previous, incoming)
        resolved.append({'index': answer['index'], 'previousIds': parents,
                         **({'materialId': decision['materialId']} if decision and decision.get('materialId') else {})})
    used = {eid for row in resolved for eid in row['previousIds']}
    removed = old_ids - used
    if removed and not review['acknowledgeRemoved']:
        raise ValidationError('Review the retired surfaces before applying the update.')
    # All geometry, references, assets and lineage are validated by the existing
    # atomic geometry command before any mutation is executed.
    overrides = {}
    reference_ids = [decision['id'] for decision in review.get('references', [])]
    if len(set(reference_ids)) != len(reference_ids):
        raise ValidationError('Each geometry binding needs a single review decision.')
    for decision in review.get('references', []):
        if decision['id'] not in staged['references']:
            raise ValidationError('The reference review contains an unknown binding.')
        indices = decision.get('incomingIndexes', [])
        if len(set(indices)) != len(indices) or any(index < 0 or index >= len(staged['rows']) for index in indices):
            raise ValidationError('Choose valid incoming surfaces for the binding.')
        if decision['mode'] == 'rebind' and not indices:
            raise ValidationError('Choose at least one incoming surface for this binding.')
        node, owner = staged['references'][decision['id']]
        overrides[node] = (owner, decision)
    evidence = {'preview': staged['plan'], 'review': review, 'importOptions': staged['options'],
                'previousContext': staged['context']}
    with doc.commands.transaction('Apply reviewed geometry revision'):
        report = replace_geometry(doc, incoming_rows, resolved, staged['data'], staged['filename'], overrides, evidence)
        if review.get('updateReceivingAreas') and staged['layout']:
            from .cad_layout import apply_layout
            apply_layout(doc, staged['data'], parsed_layout=staged['layout'], review_geometry=True, receivers_only=True)

    del service.geometry_previews[review['previewId']]
    return report
