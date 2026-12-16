from pathlib import Path
import tempfile,unittest,hashlib
from unittest.mock import patch
from test_native_studies import call,create,material,ROOT
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.desktop import DesktopFiles

class DesktopLifecycle(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.folder=Path(self.tmp.name).resolve()
  self.s=NativeService(self.folder/'service',ROOT/'build/legacy/src/spps/spps');self.addCleanup(self.s.close);self.files=DesktopFiles(self.s)
 def test_atomic_external_save_failure_keeps_prior_bytes_and_dirty_history(self):
  p=material(self.s,create(self.s),'20%');dest=self.folder/'Étude Ω.isimpa';r=self.files.save(dest,p['context']);self.assertFalse(r['project']['dirty']);before=dest.read_bytes()
  p=material(self.s,r['project'],'70%');self.assertTrue(p['dirty'])
  with patch('isimpa_workbench.desktop.os.replace',side_effect=OSError('disk error')):
   with self.assertRaises(OSError):self.files.save(dest,p['context'])
  self.assertEqual(dest.read_bytes(),before);self.assertTrue(self.s.snapshot(p['context']['documentId'])['dirty'])
  r=self.files.save(dest,p['context']);self.assertFalse(r['project']['dirty']);self.assertNotEqual(dest.read_bytes(),before)
  reopened=self.files.open(dest);self.assertEqual(reopened['context']['projectId'],p['context']['projectId']);self.assertEqual(Path(self.files.destination()),dest)
 def test_legacy_original_protected_and_native_recent_paths_persist(self):
  original=ROOT/'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj';before=hashlib.sha256(original.read_bytes()).hexdigest();p=self.files.open(original);self.assertIsNone(self.files.destination())
  with self.assertRaises(ValueError):self.files.save(original,p['context'])
  destination=self.folder/'My study.isimpa';self.files.save(destination,p['context']);self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(),before)
  f=DesktopFiles(self.s);self.assertEqual(f.records['recent'][0],str(destination));self.assertEqual(f.destination(),str(destination))
 def test_stale_save_is_refused_before_writing(self):
  p=create(self.s);old=p['context'];p=material(self.s,p,'20%');destination=self.folder/'stale.isimpa'
  with self.assertRaises(ValueError):self.files.save(destination,old)
  self.assertFalse(destination.exists());self.assertTrue(p['dirty'])
 def test_readonly_and_oversized_inputs_do_not_rewrite_files(self):
  p=create(self.s);self.s.documents[p['context']['documentId']].read_only=True
  with self.assertRaisesRegex(ValueError,'read-only'):self.files.save(self.folder/'readonly.isimpa',p['context'])
  self.assertFalse((self.folder/'readonly.isimpa').exists())
  from isimpa_workbench.native_service import asset_upload_limit
  large=self.folder/'oversized.isimpa'
  with large.open('wb') as f:f.truncate(asset_upload_limit(large.name)+1)
  with patch.object(self.s,'upload',side_effect=AssertionError('Must not read oversized input')):
   with self.assertRaisesRegex(ValueError,'import size'):self.files.open(large)

if __name__=='__main__':unittest.main()
