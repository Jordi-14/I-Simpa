import unittest
from isimpa_workbench.legacy_geometry import Geometry, GeometryFace
from isimpa_workbench.native_topology import diagnostics


class TopologyDiagnostics(unittest.TestCase):
    def test_duplicates_keep_both_original_owners_and_do_not_repair(self):
        geometry = Geometry(((0.,0.,0.),(1.,0.,0.),(0.,1.,0.),(0.,1.,0.)),
                            (GeometryFace((0,1,2),0,0,'first'), GeometryFace((3,1,0),1,0,'second')), ())
        before = geometry
        self.assertEqual({entity for entity,_ in diagnostics(geometry)}, {'first','second'})
        self.assertEqual(geometry, before)
        self.assertEqual(len(geometry.faces), 2)

    def test_close_parallel_panels_are_distinct(self):
        points = ((0.,0.,0.),(1.,0.,0.),(0.,1.,0.),(0.,0.,1e-8),(1.,0.,1e-8),(0.,1.,1e-8))
        geometry = Geometry(points,(GeometryFace((0,1,2),0,0,'front'),GeometryFace((3,4,5),0,1,'rear')),())
        self.assertEqual(diagnostics(geometry), [])

    def test_zero_area_has_selectable_surface_identity(self):
        geometry = Geometry(((0.,0.,0.),(1.,0.,0.),(2.,0.,0.)),(GeometryFace((0,1,2),0,0,'line'),),())
        self.assertEqual(diagnostics(geometry)[0][0], 'line')
        self.assertIn('zero-area', diagnostics(geometry)[0][1])
