"""One atomic transform for actor points, aiming vectors and editable surfaces."""
import json
import math
from .contracts import EntityKind, ValidationError
from .model import NS
from .authoring import point
from .native_edit import update_entity

WB = '{' + NS + '}'


def transform(doc, action, ids, centre, angle_deg=0, axis=(0, 0, 1)):
    centre = point(centre)
    axis = point(axis)
    length = math.sqrt(sum(v*v for v in axis))
    if not ids or not math.isfinite(angle_deg) or (action == 'rotate' and length <= 1e-12):
        raise ValidationError('Select objects and use a finite angle with a nonzero rotation axis')
    axis = [v / length for v in axis] if length else [0, 0, 1]
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))

    def direction(p):
        dot = sum(p[i] * axis[i] for i in range(3))
        cross = [axis[1]*p[2]-axis[2]*p[1], axis[2]*p[0]-axis[0]*p[2], axis[0]*p[1]-axis[1]*p[0]]
        return [p[i]*c + cross[i]*s + axis[i]*dot*(1-c) for i in range(3)]

    def position(p):
        if action == 'translate':
            return [p[i] + centre[i] for i in range(3)]
        q = direction([p[i]-centre[i] for i in range(3)])
        return [q[i]+centre[i] for i in range(3)]

    from .native_geometry_tools import records, replace_geometry
    rows = records(doc)
    chosen = set(ids)
    with doc.commands.transaction(action.title() + ' selection'):
        surfaces = []
        for eid in ids:
            entity = doc.entity(eid)
            node = doc.node_for(eid)
            if entity.ref.kind == EntityKind.SURFACE:
                if node.get(WB+'geometry_editable') != '1':
                    raise ValidationError('Enable geometry editing for the selected surfaces first')
                surfaces.append(eid)
                continue
            if entity.ref.kind in (EntityKind.FITTING_ZONE,EntityKind.VOLUME) and node.get(WB+'region_triangles'):
                before=node.get(WB+'region_triangles');points=[[position(p) for p in tri] for tri in json.loads(before)];doc._execute_deltas('Transform detached region',[(node,WB+'region_triangles',before,json.dumps(points))]);p=position([float(entity.properties['position.'+a].value) for a in 'xyz']);update_entity(doc,eid,dict(zip(['position.'+a for a in 'xyz'],p)));continue
            if entity.ref.kind == EntityKind.FITTING_ZONE and 'ba.x' in entity.properties:
                if action == 'rotate':
                    raise ValidationError('A cuboid fitting is axis-aligned. Use a scene-bound region for inclined fitting geometry')
                update_entity(doc, eid, {key+'.'+a: float(entity.properties[key+'.'+a].value)+centre[i] for key in ('ba', 'hc') for i, a in enumerate('xyz')})
            elif entity.ref.kind in (EntityKind.FITTING_ZONE, EntityKind.VOLUME):
                raise ValidationError('Transform the region boundary surfaces; moving its inside point alone does not move its geometry')
            elif entity.ref.kind == EntityKind.SURFACE_RECEIVER:
                raw = node.get(WB+'mapping_polygon')
                if not raw:
                    raise ValidationError('Transform an authored plane or its scene-bound acoustic surfaces')
                from .mapping_polygon import cover_rectangle
                points = [position(p) for p in json.loads(raw)]
                holes = [[position(p) for p in ring] for ring in json.loads(node.get(WB+'mapping_holes', '[]'))]
                deltas = [(node, WB+'mapping_polygon', raw, json.dumps(points)), (node, WB+'mapping_holes', node.get(WB+'mapping_holes'), json.dumps(holes))]
                for key, p in zip(('verta', 'vertb', 'vertc'), cover_rectangle(points)):
                    for a, v in zip('xyz', p):
                        child = node.find(f"position[@name='{key}']/p[@name='{a}']")
                        deltas.append((child, 'value', child.get('value'), repr(v)))
                doc._execute_deltas('Transform receiving polygon', deltas)
            elif entity.ref.kind in (EntityKind.SOURCE, EntityKind.POINT_RECEIVER):
                p = [float(entity.properties['position.'+a].value) for a in 'xyz']
                values = dict(zip(['position.'+a for a in 'xyz'], position(p)))
                if not node.get(WB+'orientation_target') and entity.ref.kind == EntityKind.POINT_RECEIVER and all('direction_dot.'+a in entity.properties for a in 'xyz'):
                    target = position([float(entity.properties['direction_dot.'+a].value) for a in 'xyz'])
                    values.update(zip(['direction_dot.'+a for a in 'xyz'], target))
                update_entity(doc, eid, values)
                if action == 'rotate' and entity.ref.kind == EntityKind.SOURCE and all(a in entity.properties for a in 'uvw'):
                    aiming = direction([float(entity.properties[a].value) for a in 'uvw'])
                    bindings = doc._bindings(eid)
                    doc._execute_deltas('Rotate source aiming', [(bindings[a].node, bindings[a].attribute, bindings[a].node.get(bindings[a].attribute), repr(v)) for a, v in zip('uvw', aiming)])
            else:
                raise ValidationError('This object has no transformable geometry')
        if surfaces:
            for row in rows:
                if row['entityId'] in chosen:
                    row['trianglesM'] = [[position(p) for p in tri] for tri in row['trianglesM']]
            replace_geometry(doc, rows, [{'index': i, 'previousIds': [row['entityId']]} for i, row in enumerate(rows)])
