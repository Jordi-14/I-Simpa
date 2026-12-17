#!/usr/bin/env python3
"""Prepare a separate Example Theatre CAD study without altering the source."""
from pathlib import Path
import argparse
import hashlib
import io
import json
import re
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/workbench'))
from isimpa_workbench.model import ProjectDocument
from isimpa_workbench.native_geometry_tools import records
from isimpa_workbench.native_planar import geometry_library
from isimpa_workbench.mapping_polygon import basis, local, world


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    import ezdxf
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    original_hash = hashlib.sha256(args.source.read_bytes()).hexdigest()
    document = ProjectDocument.open(args.source)
    for node in document.root.iter():
        if node.get('name') == 'projectname':
            node.set('textValue', 'Example Theatre CAD study')
    study = output / 'Example Theatre CAD study.isimpa'
    document.save_copy(study)
    drawing = ezdxf.new('R2018')
    drawing.units = 6
    drawing.header['$FINGERPRINTGUID'] = '{' + str(uuid.uuid5(uuid.UUID(document.project_id), 'example-cad-revision')).upper() + '}'
    drawing.appids.new('AE_EASE_SETUP')
    mapping = {}
    engine = geometry_library()
    for row in records(document):
        frame = basis(row['trianglesM'][0])
        domain = engine.union_all([engine.Polygon([local(point, frame) for point in triangle]) for triangle in row['trianglesM']]).simplify(1e-7, preserve_topology=True)
        if domain.geom_type != 'Polygon' or domain.interiors:
            raise ValueError('The demonstration export needs explicit handling of ' + row['name'])
        points = [world(point, frame) for point in list(domain.exterior.coords)[:-1]]
        # Shapely's boundary order is arbitrary. Keep the original face normal.
        original = row['trianglesM'][0]
        from isimpa_workbench.geometry_revision import winding_agrees
        if not winding_agrees(row, {'points': points, 'trianglesM': [[points[0], points[1], points[2]]]}):
            points.reverse()
        layer = re.sub(r'[<>/\\":;?*|=]', '_', row['layer'] or 'Surfaces')
        if layer not in drawing.layers:
            drawing.layers.new(layer)
        entity = drawing.modelspace().add_polyline3d(points, close=True, dxfattribs={'layer': layer})
        mapping[entity.dxf.handle] = {'id': row['entityId'], 'name': row['name']}
    for entity in document.entities():
        node = document.node_for(entity.ref.entity_id)
        raw = node.get('{urn:isimpa:workbench:1}mapping_polygon')
        if entity.ref.kind.value != 'surface_receiver' or not raw:
            continue
        area = drawing.modelspace().add_polyline3d(json.loads(raw), close=True, dxfattribs={'layer': 'EASE-AREAS'})
        area.set_xdata('AE_EASE_SETUP', [(1000, 'v1'), (1000, 'RECEIVER'), (1000, entity.label),
                                        (1000, entity.ref.entity_id), (1000, node.get('{urn:isimpa:workbench:1}group_path', 'Audience'))])
    drawing.saveas(output / 'example-theatre-baseline.dxf')
    proof = {'sourceSha256': original_hash, 'source': str(args.source.resolve()), 'study': str(study),
             'cadFaces': mapping, 'drawingVersion': drawing.dxfversion, 'sourceModelId': drawing.header['$FINGERPRINTGUID']}
    (output / 'demo-inputs.json').write_text(json.dumps(proof, indent=2) + '\n')
    assert hashlib.sha256(args.source.read_bytes()).hexdigest() == original_hash
    print(study)


if __name__ == '__main__':
    main()
