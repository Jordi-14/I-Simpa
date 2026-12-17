"""DXF surface intake with block transforms and source-qualified identifiers."""
from collections import Counter
import hashlib
import io
import math
import uuid

from .contracts import ValidationError
from .mapping_polygon import basis, local, triangulate

SCALES = {'m': 1.0, 'mm': .001, 'cm': .01, 'ft': .3048, 'in': .0254}
NON_SPATIAL = {'LINE', 'ARC', 'CIRCLE', 'ELLIPSE', 'SPLINE', 'POINT', 'TEXT',
               'MTEXT', 'DIMENSION', 'HATCH', 'LEADER', 'MLEADER', 'VIEWPORT',
               'IMAGE', 'WIPEOUT', 'ATTDEF', 'ATTRIB', 'XLINE', 'RAY'}


def parse_layout(data, unit_override=None):
    import ezdxf
    from ezdxf.lldxf.const import DXFError

    if len(data) > 64 * 1024 * 1024:
        raise ValidationError('CAD reference exceeds 64 MiB')
    if data.startswith(b'AutoCAD Binary DXF'):
        raise ValidationError('Export an ASCII DXF for CAD layout import')
    from .cad_layout import records
    handles = [value for record in records(data) if record['section'] in ('ENTITIES', 'BLOCKS')
               for code, value in record['pairs'] if code == 5]
    if len(set(handles)) != len(handles):
        raise ValidationError('Duplicate CAD entity handles')
    try:
        text = data.decode('utf-8-sig')
    except UnicodeDecodeError:
        text = data.decode('cp1252')
    try:
        drawing = ezdxf.read(io.StringIO(text, newline=None))
    except (DXFError, ValueError, IndexError) as error:
        raise ValidationError('Invalid DXF drawing: ' + str(error)) from error
    declared = drawing.header.get('$INSUNITS', 0)
    if unit_override not in (None, *SCALES):
        raise ValidationError('Unsupported drawing units')
    if unit_override is None and declared not in (0, 6):
        raise ValidationError('Select the drawing units before importing this DXF')
    scale = SCALES.get(unit_override, 1.0)
    # The reader synthesizes defaults for missing header variables. Only an
    # identifier physically present in the source can qualify correspondence.
    lines = text.splitlines()
    fingerprint = next((lines[index + 3].strip() for index in range(0, len(lines) - 3, 2)
                        if lines[index].strip() == '9' and lines[index + 1].strip() == '$FINGERPRINTGUID'), '')
    try:
        model_id = str(uuid.UUID(fingerprint.strip('{}')))
        if uuid.UUID(model_id).int == 0:
            model_id = ''
    except (ValueError, AttributeError):
        model_id = ''
    result = []
    skipped = Counter()

    def add(entity, points, path, layer, transforms, suffix=''):
        xdata = []
        if entity.has_xdata('AE_EASE_SETUP'):
            xdata = [tag.value for tag in entity.get_xdata('AE_EASE_SETUP') if tag.code in (1000, 1040)]
        role = xdata[1] if len(xdata) > 1 and xdata[0] == 'v1' else None
        receiving = layer.upper() == 'EASE-AREAS' or role == 'RECEIVER'
        points = list(points)
        if len(points) == 4 and points[-1] == points[-2]:
            points.pop()
        if len(points) > 3 and points[0] == points[-1]:
            points.pop()
        converted = []
        for point in points:
            for transform in transforms:
                point = transform.transform(point)
            converted.append([float(value) * scale for value in point])
        if len(converted) < 3 or any(not math.isfinite(value) for point in converted for value in point):
            raise ValidationError('Invalid CAD polygon')
        frame = basis(converted)
        triangulate([local(point, frame) for point in converted])
        handle = '/'.join((*path, entity.dxf.get('handle', '') + suffix))
        if not handle.strip('/'):
            raise ValidationError('CAD spatial entities must retain handles')
        name = str(xdata[2]) if receiving and len(xdata) > 2 else layer + ' · ' + handle
        group = str(xdata[4]) if receiving and len(xdata) > 4 else layer
        if len(name) > 512 or len(group) > 2048 or len(layer) > 2048:
            raise ValidationError('CAD name or group exceeds native layout limits')
        result.append({'handle': handle, 'sourceModelId': model_id, 'layer': layer,
                       'role': role, 'group': group, 'name': name, 'receiving': receiving,
                       'points': converted, 'xdata': xdata,
                       'sourceParent': str(xdata[3]) if receiving and role == 'RECEIVER' and len(xdata) > 3 else None})
        if len(result) > 200000:
            raise ValidationError('The drawing exceeds 200,000 faces')

    def visit(entities, transforms=(), path=(), inherited_layer='0', blocks=()):
        for entity in entities:
            kind = entity.dxftype()
            layer = entity.dxf.get('layer', '0')
            if layer == '0':
                layer = inherited_layer
            layer_record = drawing.layers.get(layer) if layer in drawing.layers else None
            receiving = layer.upper() == 'EASE-AREAS'
            if entity.has_xdata('AE_EASE_SETUP'):
                receiving = receiving or any(tag.code == 1000 and tag.value == 'RECEIVER' for tag in entity.get_xdata('AE_EASE_SETUP'))
            hidden = entity.dxf.get('invisible', 0) or layer_record and (layer_record.is_off() or layer_record.is_frozen())
            if hidden and not receiving:
                skipped['hidden ' + kind] += 1
                continue
            if kind == 'INSERT':
                block_name = entity.dxf.name
                if block_name in blocks or len(blocks) >= 32:
                    raise ValidationError('Recursive or excessively nested DXF blocks')
                block = entity.block()
                if block is None:
                    raise ValidationError('DXF block definition is unavailable: ' + block_name)
                if block.block.dxf.get('flags', 0) & 12:
                    raise ValidationError('Bind external DXF references before import: ' + block_name)
                inserts = list(entity.multi_insert()) if entity.mcount > 1 else [entity]
                for index, insert in enumerate(inserts):
                    identity = entity.dxf.get('handle', '') + (':' + str(index) if len(inserts) > 1 else '')
                    visit(block, (insert.matrix44(), *transforms), (*path, identity), layer, (*blocks, block_name))
            elif kind == '3DFACE':
                add(entity, entity.wcs_vertices(), path, layer, transforms)
            elif kind == 'POLYLINE' and entity.is_poly_face_mesh:
                for index, face in enumerate(entity.faces()):
                    add(entity, [vertex.dxf.location for vertex in face[:-1]], path, layer, transforms, ':' + str(index))
            elif kind == 'POLYLINE' and entity.is_3d_polyline and entity.is_closed:
                add(entity, entity.points(), path, layer, transforms)
            elif kind == 'MESH':
                vertices = list(entity.vertices)
                for index, face in enumerate(entity.faces):
                    add(entity, [vertices[vertex] for vertex in face], path, layer, transforms, ':' + str(index))
            elif kind in NON_SPATIAL:
                skipped[kind] += 1
            else:
                raise ValidationError('Export this spatial DXF entity as planar faces before import: ' + kind)

    try:
        visit(drawing.modelspace())
    except (DXFError, ValueError, IndexError, KeyError) as error:
        raise ValidationError('Invalid DXF surface or block: ' + str(error)) from error
    if not result:
        raise ValidationError('No supported CAD faces or receiving areas found')
    if len({row['handle'] for row in result}) != len(result):
        raise ValidationError('Duplicate CAD entity handles')
    return {'sha256': hashlib.sha256(data).hexdigest(), 'sourceModelId': model_id,
            'units': 'm', 'unitsDeclared': declared == 6, 'skipped': dict(skipped),
            'boundaries': [row for row in result if not row['receiving']],
            'areas': [row for row in result if row['receiving']]}
