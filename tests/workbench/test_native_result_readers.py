"""Format semantics and byte preservation for the catalog readers."""
import hashlib
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/workbench'))
from isimpa_workbench.contracts import ValidationError
from isimpa_workbench.native_advanced_parameters import read
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.native_workspace import result_report
from isimpa_workbench.native_derived_maps import identity,parameters,refresh
from isimpa_workbench.native_core_geometry import read as core_geometry
from isimpa_workbench.wire_contract import validate


def gap_bytes(header=None,duration=.03):
    # Exact SaveRecpAcousticParamsAdvance layout; labels are intentionally blank.
    columns=[(51,header or [1,2,3,4,5,2,3,3]),(50,[.01,duration]),
             (50,[4,8]),(51,[500,1000]),(50,[25,30]),
             (50,[3,2,1]),(50,[1,.5,.25]),(50,[2,1,.5]),
             (50,[6,4,2]),(50,[2,1,.5]),(50,[4,2,1])]
    data=struct.pack('<iiiiB3x',2,20,280,len(columns),0)
    for kind,values in columns:
        raw=struct.pack('<'+str(len(values))+('i' if kind==51 else 'f'),*values)
        data+=struct.pack('<H2xiqq',kind,len(values),len(raw),0)+bytes(256)+raw
    return data


class CatalogReaderSemantics(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.service=NativeService(self.root/'service',self.root/'unused-engine');self.addCleanup(self.service.close)

    def report(self,name,data,export=False):
        with patch('isimpa_workbench.native_workspace.catalog',return_value={'entry':(name,data)}):
            value=result_report(self.service,None,'entry',export)
        validate(value,'WorkspaceReport')
        return value

    def test_gap_response_excludes_metadata_and_keeps_native_channels(self):
        raw=gap_bytes();value=self.report('Advanced sound level.gap',raw)
        self.assertEqual(value['columns'][0],'Time · s')
        self.assertEqual(len(value['columns']),7)
        self.assertTrue(all(c.endswith(' · Pa²') for c in value['columns'][1:]))
        self.assertEqual(value['rows'][0]['values'],[0,3,1,2,6,2,4])
        self.assertAlmostEqual(value['rows'][2]['values'][0],.02,places=8)
        self.assertTrue(any('500 Hz metadata: source ρcW = 4 Pa²·m²; background = 25 dB SPL' in n for n in value['notices']))
        self.assertEqual(self.service.assets[value['asset']['assetId']].read_bytes(),raw)
        exported=self.report('Advanced sound level.gap',raw,True)
        csv=self.service.assets[exported['asset']['assetId']].read_text()
        self.assertIn('500 Hz · Total energy · Pa²',csv)
        self.assertEqual(len(csv.splitlines()),4)

    def test_unsupported_gap_is_downloadable_with_a_concrete_reason(self):
        raw=gap_bytes([1,2,3,4,5,2,4,3]);value=self.report('Advanced sound level.gap',raw)
        self.assertFalse(value['rows']);self.assertFalse(value['columns'])
        self.assertIn('column layout or dimensions',value['notices'][0])
        self.assertEqual(self.service.assets[value['asset']['assetId']].read_bytes(),raw)

    def test_gap_rejects_mismatched_response_duration(self):
        path=self.root/'wrong.gap';path.write_bytes(gap_bytes(duration=3))
        with self.assertRaisesRegex(ValidationError,'duration'):read(path)

    def test_long_unicode_text_uses_unchanged_asset_not_wire_scalars(self):
        raw=('<?xml version="1.0"?>\n<configuration>'+('😀<node/>'*10000)+'</configuration>\n').encode()
        value=self.report('report/captured/config.xml',raw)
        self.assertEqual(value['columns'],['Text']);self.assertEqual(value['rows'],[])
        self.assertEqual(value['asset']['sha256'],hashlib.sha256(raw).hexdigest())
        self.assertEqual(self.service.assets[value['asset']['assetId']].read_bytes(),raw)
        self.assertEqual(self.report('run.log',b'\xff\xfe\r\n')['asset']['bytes'],4)

    def test_derivation_identity_keeps_frequency_options_and_deduplicates_group_overlap(self):
        from types import SimpleNamespace
        a={'runId':'run','datasetIds':['surface-a','surface-b'],'metric':'c50','bandHz':500,'options':{}}
        b={**a,'datasetIds':['surface-b']}
        self.assertEqual(identity('surface-b',a),identity('surface-b',b))
        self.assertNotEqual(identity('surface-b',a),identity('surface-b',{**a,'bandHz':1000}))
        self.assertNotEqual(parameters(a),parameters({**a,'bandHz':1000}))
        self.assertNotEqual(identity('surface-b',a),identity('surface-b',{**a,'options':{'stageReference':True}}))
        service=SimpleNamespace(datasets={i:{'descriptor':{'datasetId':i}} for i in a['datasetIds']})
        job={'dto':{'runId':'run','datasetIds':a['datasetIds'].copy()}}
        def result(s,j,base,spec):return identity(base['datasetId'],spec),{'descriptor':{},'derivation':spec}
        with patch('isimpa_workbench.native_derived_maps.definitions',return_value=[a,b]),patch('isimpa_workbench.native_derived_maps.derive',side_effect=result) as derive:
            scoped_ids=refresh(service,None,job)
        self.assertEqual(derive.call_count,2)
        self.assertEqual(len(scoped_ids),4)
        self.assertEqual(len(set(scoped_ids)),4)
        self.assertEqual(job['dto']['datasetIds'],a['datasetIds'])

    def test_native_core_geometry_preserves_real_vertices_winding_and_assignments(self):
        root=Path(__file__).resolve().parents[2]
        for fixture in ['src/lib_interface/tests/cube.cbin','src/python_bindings/tests/mesh.cbin']:
            raw=(root/fixture).read_bytes();decoded=core_geometry(raw)
            value=self.report('captured/mesh.cbin',raw)
            self.assertEqual(value['title'],'Captured mesh')
            self.assertEqual(value['geometry']['unit'],'m')
            self.assertEqual(value['geometry']['positions']['shape'],[len(decoded['vertices']),3])
            self.assertEqual(value['geometry']['triangles']['shape'],[len(decoded['faces']),3])
            positions=value['geometry']['positions'];triangles=value['geometry']['triangles']
            self.assertEqual(struct.unpack('<'+'d'*(len(decoded['vertices'])*3),self.service.buffers[positions['bufferId']]),tuple(v for p in decoded['vertices'] for v in p))
            self.assertEqual(struct.unpack('<'+'I'*(len(decoded['faces'])*3),self.service.buffers[triangles['bufferId']]),tuple(v for f in decoded['faces'] for v in f[:3]))
            self.assertEqual(value['rows'][0]['values'][1:],list(decoded['faces'][0][:6]))
            self.assertEqual(self.service.assets[value['asset']['assetId']].read_bytes(),raw)
            self.assertEqual(hashlib.sha256(raw).hexdigest(),value['geometry']['geometryHash'])

    def test_native_core_geometry_rejects_bad_boundaries_and_retains_original(self):
        fixture=Path(__file__).resolve().parents[2]/'src/lib_interface/tests/cube.cbin'
        raw=fixture.read_bytes()
        for bad in [raw[:-1],struct.pack('<II',2,0)+raw[8:],raw[:16]+struct.pack('<I',50)+raw[20:]]:
            with self.assertRaises(ValidationError):core_geometry(bad)
            value=self.report('captured/mesh.cbin',bad)
            self.assertIsNone(value['geometry']);self.assertIn('unavailable',value['notices'][0])
            self.assertEqual(self.service.assets[value['asset']['assetId']].read_bytes(),bad)


if __name__=='__main__':unittest.main()
