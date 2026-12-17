"""Actionable read-only model findings, with original owners and exact edges."""
from collections import defaultdict
import hashlib
import math

from .contracts import EntityKind, ValidationError


def point_on_boundary(point, part, tolerance=1e-7):
    from .native_regions import cross, dot, sub
    for a, b, c in part['triangles']:
        u, v, w = sub(b, a), sub(c, a), sub(point, a)
        n = cross(u, v)
        nn = dot(n, n)
        if nn < 1e-24 or dot(w, n)**2 > tolerance*tolerance*nn:
            continue
        uu, uv, vv, wu, wv = dot(u, u), dot(u, v), dot(v, v), dot(w, u), dot(w, v)
        denominator = uu*vv-uv*uv
        x, y = (vv*wu-uv*wv)/denominator, (uu*wv-uv*wu)/denominator
        if x >= -1e-8 and y >= -1e-8 and x+y <= 1+1e-8:
            return True
    return False


def in_air(point, parts, boundary=False):
    from .native_air import point_space
    if point_space(point, parts):
        return True
    return boundary and any(point_on_boundary(point, p) or any(point_on_boundary(point, c) for c in p['excluded']) for p in parts)


def object_findings(doc, parts, source_ids=None, receiver_ids=None):
    findings = []
    for entity in doc.entities():
        kind = entity.ref.kind
        if kind not in (EntityKind.SOURCE, EntityKind.POINT_RECEIVER, EntityKind.SURFACE_RECEIVER):
            continue
        if any(entity.properties.get(k) and entity.properties[k].value is False for k in ('enable', 'enabled', 'useforcalculation')):
            continue
        chosen = source_ids if kind == EntityKind.SOURCE else receiver_ids
        if chosen is not None and entity.ref.entity_id not in chosen:
            continue
        if kind == EntityKind.SURFACE_RECEIVER:
            # Independent receiving polygons need valid air at every vertex;
            # mesh-linked boundary receivers legitimately lie on a boundary.
            import json
            node = doc.node_for(entity.ref.entity_id)
            raw = node.get('{urn:isimpa:workbench:1}mapping_polygon')
            if not raw:
                continue
            points = json.loads(raw)
            from .native_planar import polygon
            from .mapping_polygon import world
            holes = json.loads(node.get('{urn:isimpa:workbench:1}mapping_holes', '[]'))
            domain, frame = polygon(points, holes)
            witness = domain.representative_point()
            points.append(world([witness.x, witness.y], frame))
        else:
            points = [[float(entity.properties['position.'+a].value) for a in 'xyz']]
        if not parts or any(not in_air(p, parts, boundary=kind != EntityKind.SOURCE) for p in points):
            code = 'source_outside_air' if kind == EntityKind.SOURCE else 'receiver_outside_air'
            findings.append({'code': code, 'severity': 'error', 'message': entity.label+': outside the detected air regions or inside a solid obstacle. Review its position or the boundary role.',
                             'entityIds': [entity.ref.entity_id], 'edgesM': []})
    return findings


def overlaps(g):
    """Coplanar positive-area intersections, independent of triangulation."""
    from .native_planar import geometry_library
    from .native_regions import sub, cross
    library = geometry_library()
    planes = defaultdict(list)
    for face in g.faces:
        a, b, c = [g.vertices[i] for i in face.vertices]
        n = cross(sub(b, a), sub(c, a))
        length = math.sqrt(sum(x*x for x in n))
        if length < 1e-12:
            continue
        n = [x/length for x in n]
        if next((x for x in n if abs(x) > 1e-8), 0) < 0:
            n = [-x for x in n]
        key = tuple(round(x, 6) for x in n)+ (round(sum(n[k]*a[k] for k in range(3)), 6),)
        axis = max(range(3), key=lambda k: abs(n[k]))
        polygon = library.Polygon([[p[k] for k in range(3) if k != axis] for p in (a, b, c)])
        planes[key].append((face.entity_id, polygon, a, n))
    pairs = set()
    for entries in planes.values():
        shapes = [entry[1] for entry in entries]
        tree = library.STRtree(shapes)
        for i, (owner, shape, origin, normal) in enumerate(entries):
            for j in tree.query(shape):
                if j <= i:
                    continue
                other, candidate, other_origin, other_normal = entries[j]
                if abs(sum(normal[k]*(other_origin[k]-origin[k]) for k in range(3))) > 1e-8 or sum((normal[k]-other_normal[k])**2 for k in range(3)) > 1e-16:
                    continue
                if shape.intersection(candidate).area > max(1e-10, min(shape.area, candidate.area)*1e-8):
                    pairs.add(tuple(sorted({x for x in (owner, other) if x})))
    return sorted(pairs)


def checks(doc):
    from .native_air import classify
    from .native_project_overview import physical_enclosure
    from .native_topology import diagnostics
    from .native_workspace import report
    g, parts, status, issue_ids = physical_enclosure(doc)
    findings = []
    def add(code, message, ids=(), edges=(), severity='error'):
        findings.append({'code': code, 'severity': severity, 'message': message,
                         'entityIds': sorted(x for x in ids if x), 'edgesM': [[list(point) for point in edge] for edge in edges]})
    if status != 'closed':
        add('open_enclosure', 'Close the room boundary before mesh-based calculation.', issue_ids)
    edge_owners = defaultdict(list)
    for face in g.faces:
        points = [g.vertices[i] for i in face.vertices]
        for a, b in zip(points, points[1:]+points[:1]):
            edge_owners[tuple(sorted((tuple(round(x, 6) for x in a), tuple(round(x, 6) for x in b))))].append(face.entity_id)
    leaking = [(edge, owners) for edge, owners in edge_owners.items() if len(owners) == 1 and any(x in issue_ids for x in owners)]
    if leaking:
        add('open_edges', f'{len(leaking)} open boundary edges. Locate the gap and correct the CAD model.', {x for _, owners in leaking for x in owners}, [edge for edge, _ in leaking])
    nonmanifold = [(edge, owners) for edge, owners in edge_owners.items() if len(owners) > 2]
    if nonmanifold:
        add('nonmanifold_edges', f'{len(nonmanifold)} edges have more than two incident triangles. Review the junctions before meshing.', {x for _, owners in nonmanifold for x in owners}, [edge for edge, _ in nonmanifold], severity='warning')
    for owner, message in diagnostics(g):
        add('triangle_topology', message, [owner])
    for owners in overlaps(g):
        add('overlapping_faces', 'Coplanar acoustic faces overlap over a positive area. Review duplicates or opposing faces; no geometry has been removed.', owners)
    materials = {m.native_key for m in doc.materials()}
    for entity in doc.entities(EntityKind.SURFACE):
        if doc.node_for(entity.ref.entity_id).get('{urn:isimpa:workbench:1}surface_enabled') == '0':
            continue
        prop = entity.properties.get('idmat')
        if not prop or str(prop.value) not in materials:
            add('missing_material', entity.label+': assign a material before calculating.', [entity.ref.entity_id])
    if parts:
        findings.extend(object_findings(doc, parts))
    if not any(e.ref.kind == EntityKind.SOURCE and not (e.properties.get('enable') and e.properties['enable'].value is False) for e in doc.entities()):
        add('no_sources', 'Create or enable a source before running an acoustic calculation.')
    if not any(e.ref.kind in (EntityKind.POINT_RECEIVER, EntityKind.SURFACE_RECEIVER) for e in doc.entities()):
        add('no_receivers', 'Create a point receiver or mapping surface before requesting receiver results.')
    shells = classify(doc, g)[1]
    from .native_workspace import retained
    retired = sorted(set(retained(doc,'boundary-roles',{}))-{s['id'] for s in shells})
    if retired:
        add('stale_boundary_role','A reviewed air/solid boundary no longer exists. Review the retired boundary roles before preparing another mesh.')
    for shell in shells:
        if shell['inconsistentFaces']:
            add('inconsistent_normals', 'Some faces have inconsistent winding within this closed boundary. Inspect normals; room volume uses a coherent orientation without changing live faces.', {g.faces[i].entity_id for i in shell['inconsistentFaces']}, severity='warning')
    for index, finding in enumerate(findings):
        finding['id'] = finding['code']+'-'+hashlib.sha256(str((finding['entityIds'], index)).encode()).hexdigest()[:16]
    result = report('Model checks', notices=['Read-only checks. Coplanar overlaps are detected; other intersections and native meshing suitability are checked during preparation.'])
    result['modelChecks'] = {'boundaryStatus': status, 'spaceCount': len(parts),
                             'airVolumeM3': sum(p['volume'] for p in parts), 'findings': findings, 'retiredBoundaryRoleIds': retired,
                             'boundaries': [{'id': s['id'], 'role': s['role'], 'override': s['override'],
                                             'shellVolumeM3': s['shellVolume'], 'parentId': s['parent'],
                                             'entityIds': sorted({g.faces[i].entity_id for i in s['shellFaces'] if g.faces[i].entity_id})} for s in shells]}
    return result


def validate_objects(doc, parts, source_ids=None, receiver_ids=None):
    findings = object_findings(doc, parts, source_ids, receiver_ids)
    if findings:
        raise ValidationError(findings[0]['message']+' Open Check model to locate it.')
