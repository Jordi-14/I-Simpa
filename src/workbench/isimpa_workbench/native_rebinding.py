"""Preserve partial scene bindings by planar subdivision, never array indices."""
from collections import Counter
from .contracts import ValidationError
from .legacy_geometry import read_face_group
from .mapping_polygon import basis, local, cross, sub, dot
from .native_planar import geometry_library, triangles


def prepare(doc, rows, choices, old_groups, overrides=None):
    engine = geometry_library()
    if not old_groups:
        if any(n.get('pointer') for n in doc.root.iter('gr')):raise ValidationError('Rebind the existing regions before replacing missing scene geometry')
        return []
    old = doc.geometry()
    faces = {(f.group_index, f.face_index): f for f in old.faces}
    references = []
    for node in doc.root.iter('gr'):
        if not node.get('pointer') or node in (overrides or {}):
            continue
        pairs = read_face_group(doc.working_member(node.get('facesFile')))
        if any(p not in faces for p in pairs):
            raise ValidationError('A scene binding references unavailable original faces; rebind it before replacing geometry')
        selected = [faces[p] for p in pairs]
        counts = Counter(f.entity_id for f in selected)
        full = {eid for eid, count in counts.items() if count == sum(len(r.get('trianglesM', [r['points']])) for r in old_groups[eid])}
        references.append((node, counts, full, [(f.entity_id, [old.vertices[v] for v in f.vertices]) for f in selected]))
    if not references and not overrides:
        return []

    def region(reference, row_index, frame):
        _, counts, full, selected = reference
        parents = choices[row_index]['previousIds']
        if parents and all(parent in full for parent in parents):
            return True
        if not any(parent in counts for parent in parents):
            return False
        normal = cross(frame[1], frame[2])
        shapes = [engine.Polygon([local(p, frame) for p in tri]) for parent, tri in selected if parent in parents and all(abs(dot(normal, sub(p, frame[0]))) <= 1e-5 for p in tri)]
        return engine.union_all(shapes) if shapes else False

    # Split a newly merged triangle where a partial original binding crosses it.
    # Both pieces stay in its logical surface/material; only binding membership
    # differs. This avoids silently broadening a receiver or fitting zone.
    for i, row in enumerate(rows):
        pieces = [];uvs=[];original_uvs=row.get('appearance',{}).get('uvTriangles',[])
        source_triangles=row.get('trianglesM', [row['points']])
        for tri_index,tri in enumerate(source_triangles):
            frame = basis(tri)
            original = engine.Polygon([local(p, frame) for p in tri])
            parts = [original]
            for reference in references:
                boundary = region(reference, i, frame)
                if isinstance(boundary, bool):
                    continue
                cut = []
                for part in parts:
                    for shape in (part.intersection(boundary), part.difference(boundary)):
                        cut.extend(p for p in engine.get_parts(shape) if p.geom_type == 'Polygon' and p.area > 1e-10)
                parts = cut
            if len(parts) == 1 and abs(parts[0].area - original.area) <= 1e-10:
                created=[tri]
            else:
                created=[t for shape in parts for t in triangles(shape,frame)]
            pieces.extend(created)
            if len(original_uvs)==len(source_triangles):
                from .mapping_polygon import orient
                a,b,c=[local(p,frame) for p in tri];den=orient(a,b,c)
                for child in created:
                    uv=[]
                    for p in child:
                        q=local(p,frame);weights=[orient(b,c,q)/den,orient(c,a,q)/den,orient(a,b,q)/den];uv.append([sum(weights[i]*original_uvs[tri_index][i][axis] for i in range(3)) for axis in (0,1)])
                    uvs.append(uv)
        row['trianglesM'] = pieces
        if uvs:row['appearance']['uvTriangles']=uvs
    results = []
    for reference in references:
        matches = []
        for i, row in enumerate(rows):
            for j, tri in enumerate(row['trianglesM']):
                frame = basis(tri)
                boundary = region(reference, i, frame)
                if boundary is True:
                    matches.append((i, j))
                elif boundary is not False:
                    shape = engine.Polygon([local(p, frame) for p in tri])
                    covered = shape.intersection(boundary).area
                    if covered > 1e-10:
                        if abs(covered - shape.area) > max(1e-8, shape.area * 1e-8):
                            raise ValidationError('A partial scene binding could not be preserved exactly; explicitly rebind this region')
                        matches.append((i, j))
        if reference[1] and not matches:
            raise ValidationError('A referenced region lost all of its faces; explicitly rebind it before applying this revision')
        results.append((reference[0], matches))
    for node, (_, decision) in (overrides or {}).items():
        pairs = []
        if decision['mode'] == 'rebind':
            pairs = [(index, triangle) for index in decision['incomingIndexes'] for triangle in range(len(rows[index]['trianglesM']))]
        results.append((node, pairs))
    return results
