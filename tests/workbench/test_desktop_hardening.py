"""Data-loss regressions for native files and separate open study copies."""
from test_desktop_files import DesktopLifecycle
from test_native_studies import create,material
from isimpa_workbench.desktop import DesktopFiles
from unittest.mock import patch
import shutil,unittest,json,os,subprocess,sys,time

class NativeFileHardening(DesktopLifecycle):
 def test_external_change_is_not_silently_overwritten(self):
  p=material(self.s,create(self.s),'20%');target=self.folder/'Concurrent.isimpa';p=self.files.save(target,p['context'])['project'];p=material(self.s,p,'70%');target.write_bytes(b'External editor changed this file')
  with self.assertRaisesRegex(ValueError,'changed on disk'):self.files.save(target,p['context'])
  self.assertEqual(target.read_bytes(),b'External editor changed this file');self.assertTrue(self.s.snapshot(p['context']['documentId'])['dirty'])
 def test_moved_file_requires_explicit_save_as(self):
  p=create(self.s);target=self.folder/'Moved.isimpa';p=self.files.save(target,p['context'])['project'];moved=self.folder/'Renamed.isimpa';target.rename(moved);p=material(self.s,p,'70%')
  with self.assertRaisesRegex(ValueError,'moved or removed'):self.files.save(target,p['context'])
  self.assertFalse(target.exists());self.assertTrue(moved.exists());self.files.save(self.folder/'Separate.isimpa',p['context'])
 def test_two_live_copies_keep_independent_paths_and_file_versions(self):
  p=create(self.s);a=self.folder/'A.isimpa';self.files.save(a,p['context']);b=self.folder/'B.isimpa';shutil.copy2(a,b);one=self.files.open(a);two=self.files.open(b)
  self.assertEqual(self.files.destination(one['context']),a);self.assertEqual(self.files.destination(two['context']),b)
  other=self.files.open(a);other=material(self.s,other,'70%');self.files.save(a,other['context']);one=material(self.s,one,'20%')
  with self.assertRaisesRegex(ValueError,'changed on disk'):self.files.save(a,one['context'])
 def test_corrupt_open_preserves_current_model(self):
  p=create(self.s);before=self.s.active_document_id;bad=self.folder/'Broken.isimpa';bad.write_bytes(b'not a study')
  with self.assertRaises(Exception):self.files.open(bad)
  self.assertEqual(self.s.active_document_id,before);self.assertEqual(self.s.snapshot(before)['context'],p['context'])
 def test_failure_after_export_keeps_original_and_dirty_state(self):
  p=create(self.s);dest=self.folder/'Failure.isimpa';p=self.files.save(dest,p['context'])['project'];old=dest.read_bytes();p=material(self.s,p,'70%')
  with patch('isimpa_workbench.desktop.atomic_copy',side_effect=OSError('disk disconnected')):
   with self.assertRaises(OSError):self.files.save(dest,p['context'])
  self.assertEqual(dest.read_bytes(),old);self.assertTrue(self.s.snapshot(p['context']['documentId'])['dirty'])
 def test_external_change_during_export_is_preserved(self):
  p=create(self.s);dest=self.folder/'Race.isimpa';p=self.files.save(dest,p['context'])['project'];p=material(self.s,p,'70%');prepare=self.s.save_copy
  def changed(*args,**kwargs):
   result=prepare(*args,**kwargs);dest.write_bytes(b'External change during preparation');return result
  with patch.object(self.s,'save_copy',side_effect=changed):
   with self.assertRaisesRegex(ValueError,'changed on disk'):self.files.save(dest,p['context'])
  self.assertEqual(dest.read_bytes(),b'External change during preparation');self.assertTrue(self.s.snapshot(p['context']['documentId'])['dirty'])
 def test_corrupt_recent_index_does_not_block_open(self):
  for value in ([],{'recent':[None],'associated':{'x':[]},'versions':{'x':[]}},'malformed'):
   self.files.index.write_text(json.dumps(value) if value!='malformed' else '{')
   files=DesktopFiles(self.s);self.assertEqual(files.records,{'recent':[],'associated':{},'versions':{}})
 def test_recent_metadata_failure_does_not_misreport_saved_project(self):
  p=create(self.s);dest=self.folder/'Saved.isimpa'
  with patch('isimpa_workbench.desktop.atomic',side_effect=OSError('index unavailable')):result=self.files.save(dest,p['context'])
  self.assertTrue(dest.exists());self.assertFalse(result['project']['dirty']);self.assertTrue(any('Recent-file metadata' in w for w in self.s.recovery_warnings));self.files.open(dest)
 def test_process_killed_before_atomic_replace_preserves_previous_file(self):
  source=self.folder/'source';source.write_bytes(b'new contents');dest=self.folder/'destination';dest.write_bytes(b'old contents');marker=self.folder/'copy-ready'
  script="""from pathlib import Path
import sys,time
from isimpa_workbench.desktop import atomic_copy
source,destination,marker=map(Path,sys.argv[1:])
def pause():
 marker.write_text('ready')
 time.sleep(120)
atomic_copy(source,destination,validate=True,before_replace=pause)
"""
  child=subprocess.Popen([sys.executable,'-c',script,str(source),str(dest),str(marker)],env={**os.environ,'PYTHONPATH':os.pathsep.join(sys.path)})
  try:
   deadline=time.monotonic()+15
   while not marker.exists() and child.poll() is None and time.monotonic()<deadline:time.sleep(.02)
   self.assertTrue(marker.exists());child.kill();child.wait(timeout=10);self.assertEqual(dest.read_bytes(),b'old contents')
  finally:
   if child.poll() is None:child.kill();child.wait(timeout=10)
del DesktopLifecycle
if __name__=='__main__':unittest.main()
