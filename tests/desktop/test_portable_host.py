"""Actual shared-frontend desktop smoke, suitable for Xvfb or an interactive host."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
import uuid
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src/workbench'), str(ROOT / 'tests/workbench')]
from isimpa_workbench.native_service import NativeService
from test_native_studies import call, create


class PortableDesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        from isimpa_workbench.portable_desktop import create_host
        cls.temp = tempfile.TemporaryDirectory()
        cls.directory = Path(cls.temp.name)
        cls.token = uuid.uuid4().hex
        service = NativeService(cls.directory / 'fixture', cls.directory / 'unavailable-engine')
        try:
            project = create(service)
            saved = call(service, 'project.save', {}, project['context'])
            cls.project_file = cls.directory / 'Portable acceptance.isimpa'
            cls.project_file.write_bytes(service.assets[saved['asset']['assetId']].read_bytes())
        finally:
            service.close()
        cls.application = QApplication.instance() or QApplication(['portable-host-review'])
        ready = cls.directory / 'ready.json'
        cls.log = (cls.directory / 'service.log').open('w')
        launcher = "import faulthandler,runpy,sys; faulthandler.dump_traceback_later(20,repeat=True); script=sys.argv.pop(1); sys.argv[0]=script; runpy.run_path(script,run_name='__main__')"
        cls.server = subprocess.Popen([sys.executable, '-c', launcher, str(ROOT / 'scripts/run_native_web.py'), '--port', '0',
            '--storage', str(cls.directory / 'session'), '--engine', str(cls.directory / 'unavailable-engine'),
            '--ready-file', str(ready), '--host-pipe'], stdin=subprocess.PIPE, stdout=cls.log,
            stderr=subprocess.STDOUT, env={**os.environ, 'ISIMPA_DESKTOP_TOKEN': cls.token})
        deadline = time.monotonic() + 40
        while not ready.exists() and time.monotonic() < deadline:
            if cls.server.poll() is not None:
                raise RuntimeError((cls.directory / 'service.log').read_text())
            time.sleep(.05)
        cls.base = 'http://127.0.0.1:' + str(json.loads(ready.read_text())['port'])
        cls.host = create_host(cls.application, cls.base, cls.token, cls.directory)
        original_request = cls.host.request
        def traced(bridge, identifier, operation, args):
            if operation not in ('menus', 'state', 'editing-context'):
                print('Native request', operation, flush=True)
            return original_request(bridge, identifier, operation, args)
        cls.host.request = traced
        cls.host.window.bridge.reply.connect(lambda identifier,ok,value: print('Bridge reply',identifier,ok,len(value),flush=True))
        cls.host.network.finished.connect(lambda reply: print('Native network finished',reply.url().path(),reply.errorString(),flush=True))
        cls.host.window.show()
        print('Portable page', cls.host.window.view.url().toString(), flush=True)
        cls.host.window.view.loadFinished.connect(lambda ok: print('Page loaded', ok, cls.host.window.view.url().toString(), flush=True))
        cls.wait("!!window.__isimpaDesktopState && !!document.querySelector('[aria-label=\"Application menu\"]') === false && document.readyState==='complete'")
        cls.wait("!window.__isimpaDesktopState().busy && Array.from(document.querySelectorAll('button')).some(button=>button.textContent.trim().startsWith('Open project')&&!button.disabled)")

    @classmethod
    def js(cls, expression):
        replies = []
        cls.host.window.view.page().runJavaScript(expression, replies.append)
        deadline = time.monotonic() + 60
        while not replies and time.monotonic() < deadline:
            cls.application.processEvents()
            time.sleep(.01)
        if not replies:
            raise TimeoutError(expression + '\nURL ' + cls.host.window.view.url().toString() + '\n' + str(cls.host.console_errors))
        return replies[0]

    @classmethod
    def wait(cls, expression, timeout=60):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if cls.js(expression):
                return
            time.sleep(.05)
        print((cls.directory / 'service.log').read_text(errors='replace')[-16000:],flush=True)
        body = cls.js('document.body.innerText.slice(0,4000)')
        raise TimeoutError(expression + '\n' + str(cls.host.console_errors) + '\n' + str(body))

    def test_01_native_menus_open_actual_project(self):
        from PySide6.QtWidgets import QFileDialog
        deadline = time.monotonic() + 30
        action = None
        while time.monotonic() < deadline:
            self.application.processEvents()
            action = next((item for menu in self.host.window.menuBar().actions() if menu.menu()
                           for item in menu.menu().actions() if item.text().startswith('Open project')), None)
            if action is not None and action.isEnabled():
                break
            time.sleep(.05)
        self.assertIsNotNone(action)
        self.assertTrue(action.isEnabled())
        def choose_project(*args, **kwargs):
            print('Native project chooser returned its selected path', flush=True)
            return str(self.project_file), ''
        with patch.object(QFileDialog, 'getOpenFileName', side_effect=choose_project):
            action.trigger()
            self.wait("document.querySelector('[data-native-ready]')?.getAttribute('data-native-ready') === 'true'")
        self.assertEqual(len(self.host.window.menuBar().actions()), 6)
        self.assertTrue(self.js("['Model','Calculate','Results'].every(label=>Array.from(document.querySelectorAll('button')).some(button=>button.textContent.trim()===label))"))

    def test_02_shared_model_is_rendered(self):
        self.wait("document.querySelectorAll('canvas[data-isimpa-navigation=true]').length>0")
        self.assertTrue(self.js("document.querySelector('[data-native-category=Surfaces]')?.getAttribute('aria-disabled') === 'false'"))
        output = ROOT / 'build/portable-host-review'
        output.mkdir(parents=True, exist_ok=True)
        self.host.window.grab().save(str(output / 'native-shared-model.png'))

    def test_03_clipboard_bridge_roundtrip(self):
        self.js("window.__bridgeReply=null;window.isimpaDesktop.request('clipboard-text',{text:'Portable native clipboard'}).then(()=>window.__bridgeReply=true)")
        self.wait('window.__bridgeReply===true')
        self.assertEqual(self.application.clipboard().text(), 'Portable native clipboard')

    def test_04_native_save_and_exact_reopen(self):
        from PySide6.QtWidgets import QFileDialog
        destination = self.directory / 'Saved acceptance.isimpa'
        with patch.object(QFileDialog, 'getSaveFileName', return_value=(str(destination), '')):
            self.host.action('save-as')
            self.wait("window.__isimpaDesktopState().dirty===false && !document.querySelector('[role=alert]')")
            deadline = time.monotonic() + 20
            while not destination.exists() and time.monotonic() < deadline:
                self.application.processEvents()
                time.sleep(.05)
        self.assertTrue(destination.is_file())
        from isimpa_workbench.model import ProjectDocument
        before, after = ProjectDocument.open(self.project_file), ProjectDocument.open(destination)
        self.assertEqual(set(before._nodes), set(after._nodes))
        self.assertEqual(before.geometry(), after.geometry())

    def test_05_detached_panel_has_shared_origin_and_native_registration(self):
        self.js("window.__reviewPanel=window.open('', 'isimpa-panel-properties', 'popup,width=600,height=500')")
        self.wait('!!window.__reviewPanel')
        self.js("window.__reviewPanel.name='isimpa-panel-properties';window.__panelRegistered=false;window.isimpaDesktop.request('panel-window',{id:'properties',title:'Properties'}).then(()=>window.__panelRegistered=true)")
        self.wait('window.__panelRegistered===true')
        self.assertEqual(len(self.host.windows), 2)
        self.assertEqual(self.host.windows[-1].panel_id, 'properties')
        self.host.windows[-1].close()
        self.wait('window.__reviewPanel.closed')

    def test_06_offscreen_window_recovery(self):
        self.host.window.move(-30000, -30000)
        self.host.recover_windows()
        self.application.processEvents()
        self.assertGreaterEqual(self.host.window.x(), 0)

    def test_07_no_javascript_errors(self):
        self.assertEqual(self.host.console_errors, [])

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, 'host'):
            cls.host.window.approved_close = True
            cls.host.window.close()
            cls.application.processEvents()
        if hasattr(cls, 'server'):
            cls.server.stdin.close()
            try:
                cls.server.wait(timeout=15)
            except subprocess.TimeoutExpired:
                cls.server.terminate()
                cls.server.wait(timeout=10)
        cls.log.close()
        evidence = ROOT / 'build/portable-host-review'
        evidence.mkdir(parents=True, exist_ok=True)
        (evidence / 'service.log').write_text((cls.directory / 'service.log').read_text(errors='replace'))
        from PySide6.QtCore import QCoreApplication, QEvent
        cls.host.profile.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        for attempt in range(50):
            cls.application.processEvents()
            try:
                cls.temp.cleanup()
                break
            except PermissionError:
                if attempt == 49:
                    raise
                time.sleep(.1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
