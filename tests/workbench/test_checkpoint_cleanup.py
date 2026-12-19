"""Cleanup must preserve every retained recovery point and external file."""
import json
from pathlib import Path
import tempfile
import unittest

from test_native_studies import call, ROOT
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.checkpoints import atomic, obj, prune_unreferenced, load


class CheckpointCleanup(unittest.TestCase):
    def test_expired_blobs_collected_and_all_retained_points_recover(self):
        with tempfile.TemporaryDirectory() as folder:
            storage = Path(folder)
            service = NativeService(storage, ROOT/'build/legacy/src/spps/spps', resume=True)
            try:
                p = call(service, 'project.new', {'name':'Cleanup room','geometry':'box','dimensionsM':[10,8,3]})
                orphan = obj(storage, b'expired checkpoint payload')
                for i in range(12):
                    p = call(service, 'entity.create', {'kind':'point_receiver','objects':[{'name':f'R{i}','positionM':[1+i*.1,2,1.2]}]}, p['context'])
                self.assertFalse((storage/'checkpoints/objects'/orphan['sha256']).exists())
                self.assertEqual(len(list((storage/'checkpoints/history').glob('*.json'))),9)
                latest, _, _ = load(service)
                self.assertEqual(latest.project_id,p['context']['projectId'])
                for record in (storage/'checkpoints/history').glob('*.json'):
                    recovered, _, _ = load(service, record.stem)
                    self.assertEqual(recovered.project_id,latest.project_id)
                protected = storage/'runs/protected/raw.bin'
                protected.parent.mkdir(parents=True);protected.write_bytes(b'raw captured evidence')
                stray = storage/'checkpoints/objects/not-a-blob.txt';stray.write_text('leave me')
                result=prune_unreferenced(storage)
                self.assertFalse(result['skipped'])
                self.assertEqual(protected.read_bytes(),b'raw captured evidence')
                self.assertTrue(stray.exists())
                # An inactive recovered session or issued asset can still need
                # an older base after it expires from the recovery dropdown.
                base=storage/'checkpoints/bases'/('a'*64+'.proj')
                base.write_bytes(b'open session original')
                prune_unreferenced(storage,[base])
                self.assertEqual(base.read_bytes(),b'open session original')
                prune_unreferenced(storage)
                self.assertFalse(base.exists())
            finally:service.close()

    def test_bad_retained_record_cancels_collection(self):
        with tempfile.TemporaryDirectory() as folder:
            storage=Path(folder)
            orphan=obj(storage,b'potential recovery bytes')
            atomic(storage/'checkpoints/latest.json',b'{broken')
            self.assertTrue(prune_unreferenced(storage)['skipped'])
            self.assertTrue((storage/'checkpoints/objects'/orphan['sha256']).exists())

    def test_unknown_reference_schema_cancels_collection(self):
        with tempfile.TemporaryDirectory() as folder:
            storage=Path(folder);orphan=obj(storage,b'future recovery bytes')
            atomic(storage/'checkpoints/latest.json',json.dumps({'schema':2}).encode())
            self.assertTrue(prune_unreferenced(storage)['skipped'])
            self.assertTrue((storage/'checkpoints/objects'/orphan['sha256']).exists())

    def test_collection_does_not_follow_linked_cache_directories(self):
        with tempfile.TemporaryDirectory() as folder:
            storage=Path(folder)/'session';cache=storage/'checkpoints';cache.mkdir(parents=True)
            external=Path(folder)/'external';external.mkdir()
            original=external/('a'*64);original.write_bytes(b'outside application cache')
            try:(cache/'objects').symlink_to(external,target_is_directory=True)
            except OSError:self.skipTest('Creating symlinks is not available on this host')
            self.assertTrue(prune_unreferenced(storage)['skipped'])
            self.assertEqual(original.read_bytes(),b'outside application cache')
