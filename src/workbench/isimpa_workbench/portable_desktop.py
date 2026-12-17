"""Shared web workbench in native Qt windows for Windows and Linux."""
import argparse
import base64
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import urllib.request


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    packaged = getattr(sys, 'frozen', False)
    default_root = Path(sys.executable).parent / 'resources' if packaged else Path(__file__).resolve().parents[3]
    parser.add_argument('--root', type=Path, default=default_root)
    parser.add_argument('--storage', type=Path)
    parser.add_argument('--frontend', type=Path)
    parser.add_argument('--engine', type=Path)
    parser.add_argument('--mesher', type=Path)
    parser.add_argument('project', nargs='?', type=Path)
    args = parser.parse_args(argv)
    from PySide6.QtWidgets import QApplication
    application = QApplication.instance() or QApplication(sys.argv[:1])
    application.setOrganizationName('I-Simpa')
    application.setApplicationName('I-Simpa Workbench')
    from PySide6.QtCore import QStandardPaths
    storage = args.storage or Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))
    storage.mkdir(parents=True, exist_ok=True)
    ready = storage / 'desktop-ready.json'
    ready.unlink(missing_ok=True)
    token = secrets.token_urlsafe(32)
    suffix = '.exe' if os.name == 'nt' else ''
    engine = args.engine or args.root / (('engines/spps/spps' if packaged else 'build/legacy/src/spps/spps') + suffix)
    mesher = args.mesher or engine.parent.parent / 'tetgen' / ('tetgen' + suffix)
    frontend = args.frontend or args.root / ('frontend/index.html' if packaged else 'src/workbench-web/dist/index.html')
    if packaged:
        python = args.root / ('runtime/python.exe' if os.name == 'nt' else 'runtime/bin/python3.14')
        command = [str(python), str(args.root / 'run_server.py')]
        runtime_environment = {'PYTHONHOME': str(args.root / 'runtime'),
                               'PYTHONPATH': os.pathsep.join(str(args.root / path) for path in ('service', 'python-deps')),
                               'PYTHONNOUSERSITE': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
        if os.name != 'nt':
            runtime_environment['LD_LIBRARY_PATH'] = os.pathsep.join(str(args.root / path) for path in ('runtime/lib', 'engines/lib'))
        runtime_environment['PATH'] = str(args.root / 'engines/lib') + os.pathsep + os.environ.get('PATH', '')
    else:
        command = [sys.executable, str(args.root / 'scripts/run_native_web.py')]
        runtime_environment = {}
    command.extend(['--port', '0', '--storage', str(storage), '--engine', str(engine),
                    '--mesher', str(mesher), '--frontend', str(frontend),
                    '--ready-file', str(ready), '--host-pipe'])
    log = (storage / 'desktop-service.log').open('ab')
    process = subprocess.Popen(command, env={**os.environ, **runtime_environment, 'ISIMPA_DESKTOP_TOKEN': token},
                               stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT,
                               creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    try:
        deadline = time.monotonic() + 60
        while not ready.exists():
            if process.poll() is not None or time.monotonic() >= deadline:
                raise RuntimeError('The local service could not start. See ' + str(log.name))
            application.processEvents()
            time.sleep(.05)
        details = json.loads(ready.read_text())
        host = create_host(application, 'http://127.0.0.1:' + str(details['port']), token, storage)
        host.window.show()
        if args.project:
            host.launch_file = args.project.resolve()
        return application.exec()
    finally:
        if process.stdin:
            process.stdin.close()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(timeout=10)
        log.close()


def create_host(application, base, token, storage):
    """Imports stay optional for backend and native AppKit installations."""
    from PySide6.QtCore import QObject, Signal, Slot, QUrl, QFile, QIODevice, QSettings, QByteArray, Qt, QEvent
    from PySide6.QtGui import QAction, QDesktopServices, QImage, QKeySequence, QWheelEvent, QInputDevice
    from PySide6.QtWidgets import QMainWindow, QFileDialog, QMessageBox, QInputDialog, QWidget
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWebEngineCore import (QWebEnginePage, QWebEngineProfile, QWebEngineScript,
                                        QWebEngineSettings, QWebEngineUrlRequestInterceptor)
    from PySide6.QtWebChannel import QWebChannel
    from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply

    class Interceptor(QWebEngineUrlRequestInterceptor):
        def interceptRequest(self, info):
            if info.requestUrl().toString().startswith(base + '/'):
                info.setHttpHeader(b'X-Isimpa-App-Token', token.encode())

    class Bridge(QObject):
        reply = Signal(str, bool, str)

        @Slot(str)
        def request(self, text):
            try:
                message = json.loads(text)
                if len(text) > 90 * 1024 * 1024:
                    raise ValueError('Native request is too large')
                host.request(self, message['id'], message['op'], message.get('args', {}))
            except (ValueError, KeyError) as error:
                self.reply.emit(str(message.get('id', '')) if 'message' in locals() else '', False, json.dumps(str(error)))

    class Page(QWebEnginePage):
        def javaScriptConsoleMessage(self, level, message, line, source):
            if level == QWebEnginePage.ErrorMessageLevel:
                host.console_errors.append(message)

        def createWindow(self, kind):
            return host.new_window().view.page()

        def acceptNavigationRequest(self, url, kind, main_frame):
            if url.toString() in ('about:blank', '') or url.toString().startswith(base + '/'):
                return True
            if kind == QWebEnginePage.NavigationTypeLinkClicked and url.scheme() in ('https', 'http'):
                QDesktopServices.openUrl(url)
            return False

    class Window(QMainWindow):
        def __init__(self, main=False):
            super().__init__()
            self.main = main
            self.panel_id = ''
            self.approved_close = False
            self.checking_close = False
            self.setWindowTitle('I-Simpa Workbench')
            self.setAttribute(Qt.WA_DeleteOnClose)
            self.resize(1440 if main else 760, 920 if main else 660)
            self.view = QWebEngineView(self)
            self.view.installEventFilter(host)
            self.setCentralWidget(self.view)
            page = Page(host.profile, self.view)
            self.bridge = Bridge(page)
            channel = QWebChannel(page)
            channel.registerObject('desktop', self.bridge)
            page.setWebChannel(channel)
            self.view.setPage(page)
            page.loadFinished.connect(lambda ok: self.view.focusProxy().installEventFilter(host) if self.view.focusProxy() else None)
            page.settings().setAttribute(QWebEngineSettings.JavascriptCanOpenWindows, True)
            page.settings().setAttribute(QWebEngineSettings.WebGLEnabled, True)
            page.windowCloseRequested.connect(self.requested_close)
            page.printRequested.connect(lambda: host.print_pdf(page))
            self.settings_key = 'main' if main else ''
            if main:
                self.restore_frame()

        def restore_frame(self):
            value = host.settings.value('windows/' + self.settings_key)
            if value:
                self.restoreGeometry(value)
            host.recover_windows()

        def closeEvent(self, event):
            if self.main and not self.approved_close:
                event.ignore()
                if not self.checking_close:
                    self.checking_close = True
                    self.view.page().runJavaScript('window.__isimpaDesktopState?.() || {}', host.review_close)
                return
            if not self.main and not self.approved_close:
                event.ignore()
                if not self.checking_close:
                    self.checking_close = True
                    self.view.page().triggerAction(QWebEnginePage.RequestClose)
                return
            if self.settings_key:
                host.settings.setValue('windows/' + self.settings_key, self.saveGeometry())
            if self.main:
                for window in list(host.windows):
                    if not window.main:
                        window.close()
            event.accept()

        def requested_close(self):
            if not self.main:
                self.approved_close = True
            self.close()

    class Host(QObject):
        def __init__(self):
            super().__init__()
            self.settings = QSettings(str(storage / 'window-settings.ini'), QSettings.IniFormat)
            self.profile = QWebEngineProfile('isimpa-workbench', self)
            self.profile.setPersistentStoragePath(str(storage / 'web-profile'))
            self.interceptor = Interceptor(self.profile)
            self.profile.setUrlRequestInterceptor(self.interceptor)
            self.network = QNetworkAccessManager(self)
            self.windows = []
            self.launch_file = None
            self.tickets = {}
            self.console_errors = []
            self.forwarding_wheel = False
            self.window = None
            self.add_script()

        def add_script(self):
            channel_source = QFile(':/qtwebchannel/qwebchannel.js')
            if not channel_source.open(QIODevice.ReadOnly):
                raise RuntimeError('Qt WebChannel runtime is unavailable')
            source = bytes(channel_source.readAll()).decode()
            script = QWebEngineScript()
            script.setName('I-Simpa native bridge')
            script.setInjectionPoint(QWebEngineScript.DocumentCreation)
            script.setWorldId(QWebEngineScript.MainWorld)
            script.setRunsOnSubFrames(False)
            script.setSourceCode(source + '''
                (() => {
                    const pending = new Map(), queue = [];
                    let sequence = 0, transport;
                    window.isimpaDesktop = {panelWindows: 1, request: (op, args = {}) => new Promise((resolve, reject) => {
                        const id = String(++sequence), packet = JSON.stringify({id, op, args});
                        pending.set(id, {resolve, reject});
                        transport ? transport.request(packet) : queue.push(packet);
                    })};
                    new QWebChannel(qt.webChannelTransport, channel => {
                        transport = channel.objects.desktop;
                        transport.reply.connect((id, ok, text) => {
                            const item = pending.get(id);
                            if (!item) return;
                            pending.delete(id);
                            const value = JSON.parse(text);
                            ok ? item.resolve(value) : item.reject(Error(value));
                        });
                        for (const packet of queue) transport.request(packet);
                        queue.length = 0;
                    });
                    try {Object.defineProperty(navigator, 'clipboard', {value: {writeText: text => window.isimpaDesktop.request('clipboard-text', {text})}});} catch {}
                    window.__isimpaNativeScroll = detail => {
                        const canvas = document.elementFromPoint(detail.clientX, detail.clientY);
                        if (canvas?.tagName !== 'CANVAS' || canvas.dataset.isimpaNavigation !== 'true') return false;
                        canvas.dispatchEvent(new CustomEvent('isimpa-native-wheel', {detail}));
                        return true;
                    };
                })();
            ''')
            self.profile.scripts().insert(script)

        def eventFilter(self, watched, event):
            if self.forwarding_wheel or event.type() != QEvent.Wheel:
                return False
            if not isinstance(watched, QWidget):
                return False
            window = next((window for window in self.windows if watched == window.view or window.view.isAncestorOf(watched)), None)
            if window is None:
                return False
            copied = QWheelEvent(event)
            position = window.view.mapFromGlobal(event.globalPosition().toPoint())
            precise = not event.pixelDelta().isNull() or event.device().type() == QInputDevice.DeviceType.TouchPad
            device = self.settings.value('navigationDevice', 'automatic')
            modifiers = event.modifiers()
            mode = 'pan' if modifiers & Qt.ShiftModifier or device == 'trackpad' or device == 'automatic' and precise else 'zoom'
            if modifiers & Qt.ControlModifier:
                mode = 'zoom'
            delta = event.pixelDelta() if not event.pixelDelta().isNull() else event.angleDelta() / 8
            detail = {'clientX': position.x(), 'clientY': position.y(), 'deltaX': delta.x(), 'deltaY': delta.y(), 'mode': mode}
            def handled(accepted):
                if accepted:
                    return
                self.forwarding_wheel = True
                try:
                    application.sendEvent(watched, copied)
                except RuntimeError:
                    pass  # The receiving window may have closed while JavaScript replied.
                finally:
                    self.forwarding_wheel = False
            window.view.page().runJavaScript('window.__isimpaNativeScroll?.(' + json.dumps(detail) + ')', handled)
            return True

        def new_window(self, main=False):
            window = Window(main)
            self.windows.append(window)
            window.destroyed.connect(lambda: self.windows.remove(window) if window in self.windows else None)
            window.show()
            self.recover_windows()
            return window

        def recover_windows(self, *args):
            screens = application.screens()
            for window in self.windows:
                title = window.frameGeometry()
                title.setHeight(30)
                if any(screen.availableGeometry().intersected(title).width() >= 120 for screen in screens):
                    continue
                if screens:
                    available = screens[0].availableGeometry()
                    window.resize(min(window.width(), available.width()), min(window.height(), available.height()))
                    window.move(available.topLeft())

        def api(self, action, args):
            request = urllib.request.Request(base + '/api/v1/desktop/' + action, data=json.dumps(args).encode(),
                                            headers={'X-Isimpa-Desktop-Token': token, 'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(request, timeout=120) as response:
                    return json.load(response)
            except urllib.error.HTTPError as error:
                raise ValueError(json.load(error).get('error', str(error))) from error

        def async_api(self, bridge, identifier, action, args, wrap=None):
            request = QNetworkRequest(QUrl(base + '/api/v1/desktop/' + action))
            request.setRawHeader(b'X-Isimpa-Desktop-Token', token.encode())
            request.setRawHeader(b'Content-Type', b'application/json')
            request.setTransferTimeout(120000)
            response = self.network.post(request, QByteArray(json.dumps(args).encode()))
            def complete():
                try:
                    payload = bytes(response.readAll())
                    if response.error() != QNetworkReply.NoError:
                        message = json.loads(payload).get('error') if payload else response.errorString()
                        raise ValueError(message)
                    value = json.loads(payload)
                    bridge.reply.emit(identifier, True, json.dumps(wrap(value) if wrap else value))
                except (ValueError, RuntimeError) as error:
                    try:
                        bridge.reply.emit(identifier, False, json.dumps(str(error)))
                    except RuntimeError:
                        pass  # The requesting page may have closed.
                finally:
                    response.deleteLater()
            response.finished.connect(complete)

        def action(self, command):
            active = application.activeWindow()
            panel = active.panel_id if isinstance(active, Window) else ''
            if command == 'reset-panels':
                self.recover_windows()
            if command in ('undo', 'redo', 'copy', 'cut', 'paste') and isinstance(active, Window):
                # Native text editing keeps its own history in the focused view.
                native = {'undo': QWebEnginePage.Undo, 'redo': QWebEnginePage.Redo, 'copy': QWebEnginePage.Copy,
                          'cut': QWebEnginePage.Cut, 'paste': QWebEnginePage.Paste}[command]
                active.view.page().runJavaScript("!!document.activeElement?.closest('input,textarea,[contenteditable=true]') || !!window.getSelection()?.toString()",
                    lambda editing: active.view.page().triggerAction(native) if editing else self.dispatch(command, panel))
            else:
                self.dispatch(command, panel)

        def dispatch(self, command, panel=''):
            self.window.view.page().runJavaScript('window.dispatchEvent(new CustomEvent("isimpa-desktop-action",{detail:' +
                                                  json.dumps({'action': command, 'panelId': panel}) + '}))')

        def menus(self, definitions):
            menu_bar = self.window.menuBar()
            for action in menu_bar.actions():
                if action.menu():
                    action.menu().deleteLater()
            menu_bar.clear()
            for definition in definitions:
                menu = menu_bar.addMenu(definition['label'])
                for item in definition['items']:
                    action = QAction(item['label'], menu)
                    action.setEnabled(bool(item['enabled']))
                    if 'checked' in item:
                        action.setCheckable(True)
                        action.setChecked(item['checked'])
                    shortcuts = {'open': 'Ctrl+O', 'save': 'Ctrl+S', 'save-as': 'Ctrl+Shift+S',
                                 'new-project': 'Ctrl+N', 'undo': 'Ctrl+Z', 'redo': 'Ctrl+Shift+Z'}
                    if item['id'] in shortcuts:
                        action.setShortcut(QKeySequence(shortcuts[item['id']]))
                    action.setToolTip(item.get('reason', ''))
                    action.triggered.connect(lambda checked=False, command=item['id']: self.action(command))
                    menu.addAction(action)
                if definition['id'] == 'View':
                    navigation = menu.addMenu('Navigation device')
                    for label, device in [('Automatic', 'automatic'), ('Trackpad / precise scrolling', 'trackpad'), ('Mouse wheel', 'mouse')]:
                        action = navigation.addAction(label)
                        action.setCheckable(True)
                        action.setChecked(self.settings.value('navigationDevice', 'automatic') == device)
                        action.triggered.connect(lambda checked=False, device=device: self.settings.setValue('navigationDevice', device))

        def request(self, bridge, identifier, operation, args):
            reply = lambda value=None: bridge.reply.emit(identifier, True, json.dumps(value or {}))
            dialog_parent = application.activeWindow() or self.window
            if operation == 'menus':
                if args.get('version') != 1:
                    raise ValueError('Unsupported menu protocol')
                self.menus(args['menus'])
                reply({'version': 1})
            elif operation == 'state':
                title = args.get('title', 'I-Simpa')
                self.window.setWindowTitle(title + (' *' if args.get('dirty') else ''))
                for window in self.windows:
                    if not window.main and window.panel_id:
                        window.setWindowTitle(window.panel_id + ' — ' + title)
                reply()
            elif operation in ('editing-context', 'panel-editing-context', 'preferences'):
                reply()
            elif operation == 'ready':
                reply()
                if self.launch_file:
                    ticket = secrets.token_urlsafe(16)
                    self.tickets[ticket] = self.launch_file
                    self.launch_file = None
                    self.window.view.page().runJavaScript('window.dispatchEvent(new CustomEvent("isimpa-desktop-action",{detail:' + json.dumps({'action': 'open', 'ticket': ticket}) + '}))')
            elif operation == 'open':
                path = self.tickets.pop(args.get('ticket'), None)
                if path is None:
                    path, _ = QFileDialog.getOpenFileName(dialog_parent, 'Open I-Simpa project', '', 'I-Simpa projects (*.isimpa *.proj)')
                if path:
                    self.async_api(bridge, identifier, 'open', {'path': str(path)})
                else:
                    reply({'cancelled': True})
            elif operation == 'save':
                destination = self.api('recent', {'context': args['context']}).get('destination')
                if not destination or args.get('force'):
                    destination, _ = QFileDialog.getSaveFileName(dialog_parent, 'Save I-Simpa study', args.get('name', 'Study') + '.isimpa', 'I-Simpa study (*.isimpa)')
                if destination:
                    if not destination.lower().endswith('.isimpa'):
                        destination += '.isimpa'
                    self.async_api(bridge, identifier, 'save', {'path': destination, 'context': args['context']})
                else:
                    reply({'cancelled': True})
            elif operation == 'recent':
                paths = self.api('recent', {})['paths']
                path, ok = QInputDialog.getItem(dialog_parent, 'Recent projects', 'Project', paths, 0, False) if paths else ('', False)
                if ok:
                    self.async_api(bridge, identifier, 'open', {'path': path})
                else:
                    reply({'cancelled': True})
            elif operation == 'download':
                destination, _ = QFileDialog.getSaveFileName(dialog_parent, 'Export', Path(args['name']).name)
                if destination:
                    self.async_api(bridge, identifier, 'export', {'assetId': args['assetId'], 'path': destination})
                else:
                    reply({'cancelled': True})
            elif operation == 'clipboard-text':
                if not isinstance(args.get('text'), str) or len(args['text']) > 16 * 1024 * 1024:
                    raise ValueError('Clipboard content is too large')
                application.clipboard().setText(args['text'])
                reply()
            elif operation == 'clipboard-png':
                image = QImage.fromData(QByteArray(base64.b64decode(args['base64'], validate=True)), 'PNG')
                if image.isNull() or image.sizeInBytes() > 64 * 1024 * 1024:
                    raise ValueError('Invalid clipboard image')
                application.clipboard().setImage(image)
                reply()
            elif operation == 'panel-window':
                def register(window, name):
                    if name != 'isimpa-panel-' + args['id']:
                        return
                    window.panel_id = args['id']
                    window.settings_key = args['id']
                    window.setWindowTitle(args['title'] + ' — I-Simpa')
                    window.restore_frame()
                    reply()
                for window in self.windows:
                    if not window.main:
                        window.view.page().runJavaScript('window.name', lambda name, window=window: register(window, name))
            elif operation == 'close-save-result':
                if args.get('ok'):
                    self.finish_close()
                else:
                    self.window.checking_close = False
                reply()
            else:
                raise ValueError('Unsupported native action')

        def print_pdf(self, page):
            dialog_parent = application.activeWindow() or self.window
            path, _ = QFileDialog.getSaveFileName(dialog_parent, 'Save report as PDF', 'Report.pdf', 'PDF (*.pdf)')
            if path:
                page.printToPdf(path)

        def review_close(self, state):
            state = state or {}
            if state.get('busy') or state.get('drafts'):
                QMessageBox.information(self.window, 'Finish editing', 'Apply or discard the current edits before closing.')
                self.window.checking_close = False
                return
            if self.api('status', {})['activeJobs']:
                answer = QMessageBox.question(self.window, 'Calculation running', 'Cancel the calculation and close?', QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                if answer != QMessageBox.Yes:
                    self.window.checking_close = False
                    return
                self.api('cancel', {})
            if state.get('dirty'):
                answer = QMessageBox.question(self.window, 'Save changes', 'Save the study before closing?', QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel, QMessageBox.Cancel)
                if answer == QMessageBox.Cancel:
                    self.window.checking_close = False
                    return
                if answer == QMessageBox.Save:
                    self.window.view.page().runJavaScript("Promise.resolve(window.__isimpaDesktopSaveForClose?.()).then(ok=>window.isimpaDesktop.request('close-save-result',{ok:!!ok})).catch(()=>window.isimpaDesktop.request('close-save-result',{ok:false}))")
                    return
            self.finish_close()

        def finish_close(self):
            self.window.approved_close = True
            self.window.close()

    host = Host()
    host.window = host.new_window(main=True)
    host.window.view.setUrl(QUrl(base + '/?native=1'))
    application.screenAdded.connect(host.recover_windows)
    application.screenRemoved.connect(host.recover_windows)
    return host
