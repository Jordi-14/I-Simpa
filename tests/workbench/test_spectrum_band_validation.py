import tempfile,unittest,math
from pathlib import Path
from test_native_studies import call,create,ROOT
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.authoring_import import attach_spectrum
from isimpa_workbench.native_edit import update_entity
from isimpa_workbench.fresh_preparation import spectrum,export_config
from isimpa_workbench.contracts import ValidationError
class SelectedSpectrumBands(unittest.TestCase):
 def test_quiet_unused_band_does_not_block_normal_power_edit_or_export(self):
  with tempfile.TemporaryDirectory() as temp:
   s=NativeService(Path(temp),ROOT/'build/legacy/src/spps/spps')
   try:
    p=create(s);doc=s.documents[p['context']['documentId']];source=next(e for e in doc.entities() if e.ref.kind.value=='source');attach_spectrum(doc,source.ref.entity_id,b'frequency_hz,lw_db\n50,-300\n500,80\n630,80\n800,80\n1000,80\n','Wide dynamic range');source=doc.entity(source.ref.entity_id);power=source.properties['spectrum.cumul.lw'].value;update_entity(doc,source.ref,{'spectrum.cumul.lw':power-3});source=doc.entity(source.ref.entity_id);levels=spectrum(doc,source);self.assertAlmostEqual(levels[50],-303);self.assertAlmostEqual(levels[1000],77);s.revisions[p['context']['documentId']]+=1;p=s.snapshot(p['context']['documentId']);cap=call(s,'engine.list',{},p['context'])[0];bands=[b['id'] for b in cap['frequencies']['axis']['bands']];self.assertIn('band-1000',bands);self.assertNotIn('band-50',bands)
    method=s.method(doc)
    for key,binding in doc._bindings(method.ref.entity_id).items():
     if key.startswith('bands.'):binding.node.set(binding.attribute,'1' if key=='bands.1000' else '0')
    root,*_=export_config(doc);exported=root.findall('sources/source/bfreq');self.assertEqual([int(b.get('freq')) for b in exported],[50,500,630,800,1000]);self.assertAlmostEqual(float(next(b for b in exported if b.get('freq')=='1000').get('db')),77);self.assertAlmostEqual(float(next(b for b in exported if b.get('freq')=='50').get('db')),-303)
    with self.assertRaises(ValidationError):spectrum(doc,source,{50})
    update_entity(doc,source.ref,{'spectrum.cumul.lw':power});self.assertAlmostEqual(spectrum(doc,doc.entity(source.ref.entity_id))[50],-300)
   finally:s.close()
