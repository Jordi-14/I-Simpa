"""DXF decoder regressions for transformed instances and qualified identities."""
import io
import unittest
import uuid
import ezdxf
from isimpa_workbench.cad_dxf import parse_layout
from isimpa_workbench.contracts import ValidationError
from isimpa_workbench.geometry_bundle import intake


def encoded(drawing):
    stream = io.StringIO()
    drawing.write(stream)
    return stream.getvalue().encode()


class DxfIntakeTests(unittest.TestCase):
    def drawing(self):
        drawing = ezdxf.new('R2013')
        drawing.units = 6
        return drawing

    def test_nested_blocks_use_wcs_and_instance_qualified_handles(self):
        drawing = self.drawing()
        leaf = drawing.blocks.new('leaf')
        leaf.add_3dface([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)])
        branch = drawing.blocks.new('branch')
        branch.add_blockref('leaf', (2, 0, 0))
        drawing.modelspace().add_blockref('branch', (10, 0, 0), dxfattribs={'rotation': 90})
        drawing.modelspace().add_blockref('branch', (20, 0, 0))
        layout = parse_layout(encoded(drawing))
        first, second = layout['boundaries']
        self.assertEqual(len({first['handle'], second['handle']}), 2)
        self.assertAlmostEqual(first['points'][0][0], 10)
        self.assertAlmostEqual(first['points'][0][1], 2)
        self.assertEqual(second['points'][0], [22, 0, 0])
        self.assertEqual(layout['sourceModelId'], str(uuid.UUID(drawing.header['$FINGERPRINTGUID'].strip('{}'))))

    def test_polyface_faces_and_mesh_faces_are_accepted(self):
        drawing = self.drawing()
        drawing.modelspace().add_polyface().append_faces([[(0, 0, 0), (2, 0, 0), (0, 2, 0)]])
        mesh = drawing.modelspace().add_mesh()
        with mesh.edit_data() as data:
            data.vertices = [(0, 0, 2), (2, 0, 2), (0, 2, 2)]
            data.faces = [(0, 1, 2)]
        self.assertEqual(len(parse_layout(encoded(drawing))['boundaries']), 2)

    def test_arrayed_blocks_do_not_collide(self):
        drawing = self.drawing()
        block = drawing.blocks.new('panel')
        block.add_3dface([(0, 0, 0), (1, 0, 0), (0, 1, 0)])
        insert = drawing.modelspace().add_blockref('panel', (0, 0))
        insert.grid(size=(2, 2), spacing=(3, 3))
        faces = parse_layout(encoded(drawing))['boundaries']
        self.assertEqual(len(faces), 4)
        self.assertEqual(len({row['handle'] for row in faces}), 4)

    def test_spatial_omissions_are_rejected_and_annotations_are_counted(self):
        drawing = self.drawing()
        drawing.modelspace().add_3dface([(0, 0, 0), (1, 0, 0), (0, 1, 0)])
        drawing.modelspace().add_line((0, 0), (1, 0))
        self.assertEqual(parse_layout(encoded(drawing))['skipped'], {'LINE': 1})
        drawing.modelspace().add_lwpolyline([(0, 0), (1, 0), (0, 1)], close=True)
        with self.assertRaisesRegex(ValidationError, 'LWPOLYLINE'):
            parse_layout(encoded(drawing))

    def test_unit_axis_origin_and_receiving_coordinates_share_transform(self):
        drawing = self.drawing()
        drawing.units = 4
        drawing.modelspace().add_3dface([(0, 0, 0), (1000, 0, 0), (0, 1000, 0)])
        drawing.modelspace().add_3dface([(0, 0, 1200), (1000, 0, 1200), (0, 1000, 1200)], dxfattribs={'layer': 'EASE-AREAS'})
        rows = intake(encoded(drawing), 'dxf', 'from_file', up='y', origin=[1, 2, 3])
        self.assertEqual(rows[0]['points'][1], [2, 2, 3])
        self.assertEqual(rows[0]['cadLayout']['areas'][0]['points'][0], [1, .8, 3])

    def test_autocad_crlf_uses_the_same_modelspace_as_lf(self):
        drawing = self.drawing()
        drawing.modelspace().add_3dface([(0, 0, 0), (1, 0, 0), (0, 1, 0)])
        data = encoded(drawing)
        self.assertEqual(parse_layout(data)['boundaries'], parse_layout(data.replace(b'\n', b'\r\n'))['boundaries'])
