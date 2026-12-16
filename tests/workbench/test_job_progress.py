from dataclasses import replace
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from isimpa_workbench.job_progress import native_progress
from isimpa_workbench.contracts import ArtifactRecord,JobState
from isimpa_workbench.execution import JobSupervisor,process_command_matches
from test_execution import fixture,digest


class JobProgressTests(unittest.TestCase):
    def test_framework_launcher_reconnect_requires_runner_and_native_child_proofs(self):
        from isimpa_workbench.native_recovery import runner_command_matches
        with tempfile.TemporaryDirectory() as tmp:
            snapshot,_=self.runner_fixture(Path(tmp),"Path('result.txt').write_text('actual')")
            logs=snapshot.directory/'logs';logs.mkdir();request=logs/'00-runner.json'
            argv=[str(snapshot.executable),str(snapshot.directory/'config.xml')]
            request.write_text(json.dumps({'nonce':'proof','argv':argv,'directory':str(snapshot.directory)}))
            record={'pid':123,'nonce':'proof','command':'/launcher/python different-path','statusFile':'00-runner.status.json'}
            status={'runnerPid':123,'nativePid':456,'nonce':'proof'}
            observed='/framework/Python '+str(snapshot.directory/'process_runner.py')+' '+str(request)
            processes=[(456,' '.join(argv))]
            self.assertTrue(runner_command_matches(snapshot,record,status,observed,processes))
            self.assertFalse(runner_command_matches(snapshot,record,{**status,'nonce':'wrong'},observed,processes))
            self.assertFalse(runner_command_matches(snapshot,record,status,observed+' different',processes))
            self.assertFalse(runner_command_matches(snapshot,record,status,observed,[]))
    def test_venv_framework_runner_can_reconnect_after_native_child_exits(self):
        from isimpa_workbench.native_recovery import runner_command_matches
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);snapshot,_=self.runner_fixture(root,"Path('result.txt').write_text('actual')")
            logs=snapshot.directory/'logs';logs.mkdir();request=logs/'00-runner.json'
            argv=[str(snapshot.executable),str(snapshot.directory/'config.xml')]
            request.write_text(json.dumps({'nonce':'proof','argv':argv,'directory':str(snapshot.directory)}))
            record={'pid':123,'nonce':'proof','command':'/venv/bin/python different','statusFile':'00-runner.status.json'}
            status={'runnerPid':123,'nativePid':456,'nonce':'proof'}
            base=root/'Python.framework/Versions/3.14';framework=base/'Resources/Python.app/Contents/MacOS/Python'
            framework.parent.mkdir(parents=True);framework.write_bytes(b'framework interpreter control')
            observed=' '.join([str(framework),'-B',str(snapshot.directory/'process_runner.py'),str(request)])
            with patch.object(sys,'platform','darwin'),patch.object(sys,'prefix',str(root/'venv')),patch.object(sys,'base_prefix',str(base)):
                self.assertTrue(runner_command_matches(snapshot,record,status,observed,[]))
                self.assertFalse(runner_command_matches(snapshot,record,{},observed,[]))
                self.assertFalse(runner_command_matches(snapshot,record,{**status,'nonce':'wrong'},observed,[]))
                self.assertFalse(runner_command_matches(snapshot,record,status,observed+' different',[]))
    def test_python_executable_alias_preserves_exact_runner_arguments(self):
        with tempfile.TemporaryDirectory() as tmp:
            alias=Path(tmp)/'python-alias';alias.symlink_to(sys.executable)
            args=' /captured/run/process_runner.py /captured/run/logs/00-runner.json'
            self.assertTrue(process_command_matches(str(alias)+args,str(Path(sys.executable).resolve())+args))
            self.assertFalse(process_command_matches(str(alias)+args+' changed',str(Path(sys.executable).resolve())+args))
            self.assertFalse(process_command_matches('/bin/sh'+args,str(alias)+args))
    def test_reported_percentages_only_and_no_premature_completion(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);(root/'logs').mkdir();p=root/'logs/00-running.stdout.log'
            p.write_text('Version 2.2\n#3.4\n#12.56\n#99.99\n#100\n')
            self.assertEqual(native_progress(root),.9999)
            p.write_text('#-1\n#NaN\n#120\n#20.5')
            self.assertIsNone(native_progress(root))
            p.write_text('#10\n#15.75\n')
            self.assertEqual(native_progress(root,.2),.2)

    def test_bounded_tail_and_partial_first_line(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);(root/'logs').mkdir()
            (root/'logs/00-running.stdout.log').write_text('#90\n'+'old detail\n'*20000+'\n#24.2\n')
            self.assertEqual(native_progress(root),.242)

    def runner_fixture(self,root,script):
        snapshot,stages=fixture(root,[(JobState.RUNNING,script,('result.txt',))])
        runner=snapshot.directory/'process_runner.py'
        shutil.copyfile(Path(__file__).resolve().parents[2]/'src/workbench/isimpa_workbench/process_runner.py',runner)
        snapshot=replace(snapshot,artifacts=snapshot.artifacts+(ArtifactRecord(runner.name,digest(runner),runner.stat().st_size),))
        return snapshot,stages

    def test_durable_runner_preserves_nonzero_native_exit(self):
        with tempfile.TemporaryDirectory() as t:
            snapshot,stages=self.runner_fixture(Path(t),"print('#12.3',flush=True)\nPath('result.txt').write_text('partial')\nsys.exit(9)\n")
            supervisor=JobSupervisor();self.addCleanup(supervisor.close);supervisor.submit(snapshot,stages)
            self.assertEqual(supervisor.wait(snapshot.run_id,10),JobState.FAILED)
            status=json.loads((snapshot.directory/'logs/00-runner.status.json').read_text())
            self.assertEqual(status['returnCode'],9)
            self.assertFalse((snapshot.directory/'outputs.json').exists())

    @unittest.skipUnless(os.name=='posix','Process adoption qualification is POSIX-only')
    def test_existing_runner_is_observed_without_relaunch(self):
        with tempfile.TemporaryDirectory() as t:
            snapshot,stages=self.runner_fixture(Path(t),"print('#21.5',flush=True)\ntime.sleep(1.5)\nPath('result.txt').write_text('actual')\n")
            logs=snapshot.directory/'logs';logs.mkdir();request=logs/'00-runner.json'
            request.write_text(json.dumps({'nonce':'test-nonce','argv':list(stages[0].argv),'directory':str(snapshot.directory),'environment':dict(os.environ),'stdout':str(logs/'00-running.stdout.log'),'stderr':str(logs/'00-running.stderr.log')}))
            process=subprocess.Popen([sys.executable,str(snapshot.directory/'process_runner.py'),str(request)],start_new_session=True)
            self.addCleanup(lambda: process.poll() is None and process.terminate())
            deadline=time.monotonic()+3
            while not request.with_suffix('.status.json').exists() and time.monotonic()<deadline:time.sleep(.02)
            command=subprocess.run(['ps','-p',str(process.pid),'-o','command='],capture_output=True,text=True).stdout.strip()
            supervisor=JobSupervisor();self.addCleanup(supervisor.close)
            supervisor.attach(snapshot,process.pid,command,request.with_suffix('.status.json'),'test-nonce')
            self.assertEqual(supervisor.wait(snapshot.run_id,10),JobState.SUCCEEDED)
            process.wait(timeout=3)
            self.assertEqual((snapshot.directory/'result.txt').read_text(),'actual')

    @unittest.skipUnless(os.name=='posix','Process adoption qualification is POSIX-only')
    def test_unverified_legacy_exit_stays_interrupted(self):
        with tempfile.TemporaryDirectory() as t:
            snapshot,stages=fixture(Path(t),[(JobState.RUNNING,"time.sleep(.5)\nPath('result.txt').write_text('unverified')",('result.txt',))])
            process=subprocess.Popen(stages[0].argv,cwd=snapshot.directory,start_new_session=True)
            if 'started' in (snapshot.directory/'stage-0.py').read_text():
                deadline=time.monotonic()+3
                while not (snapshot.directory/'started').exists() and time.monotonic()<deadline:time.sleep(.01)
            command=subprocess.run(['ps','-p',str(process.pid),'-o','command='],capture_output=True,text=True).stdout.strip()
            supervisor=JobSupervisor();self.addCleanup(supervisor.close)
            supervisor.attach(snapshot,process.pid,command)
            self.assertEqual(supervisor.wait(snapshot.run_id,10),JobState.INTERRUPTED)
            process.wait(timeout=3)
            self.assertFalse((snapshot.directory/'outputs.json').exists())

    @unittest.skipUnless(os.name=='posix','Process adoption qualification is POSIX-only')
    def test_complete_recovered_files_are_not_a_confirmed_success(self):
        with tempfile.TemporaryDirectory() as t:
            snapshot,stages=fixture(Path(t),[(JobState.RUNNING,"Path('started').write_text('yes')\ntime.sleep(.8)\nPath('result.txt').write_text('complete')",('result.txt',))])
            logs=snapshot.directory/'logs';logs.mkdir()
            (logs/'00-running.stdout.log').write_text('#99.99\nEnd of calculation.\nOutput results files.\n')
            process=subprocess.Popen(stages[0].argv,cwd=snapshot.directory,start_new_session=True)
            if 'started' in (snapshot.directory/'stage-0.py').read_text():
                deadline=time.monotonic()+3
                while not (snapshot.directory/'started').exists() and time.monotonic()<deadline:time.sleep(.01)
            command=subprocess.run(['ps','-p',str(process.pid),'-o','command='],capture_output=True,text=True).stdout.strip()
            supervisor=JobSupervisor();self.addCleanup(supervisor.close);supervisor.attach(snapshot,process.pid,command)
            self.assertEqual(supervisor.wait(snapshot.run_id,10),JobState.INTERRUPTED)
            process.wait(timeout=3)
            self.assertTrue((snapshot.directory/'outputs.json').exists(),supervisor.drain_events())
            evidence=json.loads((snapshot.directory/'outputs.json').read_text())
            self.assertEqual(evidence['completion_evidence'],'unverified_native_exit')
