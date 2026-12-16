import json,tempfile,unittest
from pathlib import Path
from isimpa_workbench.native_recovery import recovery_run_order
class RecoveredRunOrder(unittest.TestCase):
 def test_native_history_uses_capture_time_not_uuid(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);rows=[('4-newer',{}),('b-older',{})]
   for name,stamp in [('b-older','2026-12-05T22:00:00+00:00'),('4-newer','2026-12-05T23:00:00+00:00')]:
    p=root/'runs'/name;p.mkdir(parents=True);(p/'snapshot.json').write_text(json.dumps({'created_at':stamp}))
   self.assertEqual([k for k,_ in sorted(rows,key=lambda row:recovery_run_order(root,row))],['b-older','4-newer'])
 def test_unknown_capture_time_is_retained_with_stable_fallback(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);rows=[('z-unknown',{}),('a-unknown',{})]
   self.assertEqual([k for k,_ in sorted(rows,key=lambda row:recovery_run_order(root,row))],['a-unknown','z-unknown'])
