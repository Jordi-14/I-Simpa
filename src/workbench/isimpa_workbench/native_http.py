from __future__ import annotations
import argparse
from importlib.resources import files
import json
import os
from pathlib import Path
import secrets
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, unquote, parse_qs
from .native_service import NativeService, canonical, asset_upload_limit

# Fetch/WebKit URL::portAllowed, including Safari's ManageSieve restriction.
# https://github.com/WebKit/WebKit/blob/main/Source/WTF/wtf/URL.cpp
_BROWSER_BLOCKED_PORTS=frozenset({0,1,7,9,11,13,15,17,19,20,21,22,23,25,37,42,43,53,69,77,79,87,95,101,102,103,104,109,110,111,113,115,117,119,123,135,137,139,143,161,179,389,427,465,512,513,514,515,526,530,531,532,540,548,554,556,563,587,601,636,989,990,993,995,1719,1720,1723,2049,3659,4045,4190,5060,5061,6000,6566,6665,6666,6667,6668,6669,6679,6697,10080})
def browser_port(value):
    try: port=int(value)
    except ValueError as exc: raise argparse.ArgumentTypeError('Use an integer preview port') from exc
    if not 0<=port<=65535: raise argparse.ArgumentTypeError('Preview port must be between 1 and 65535')
    if port and port in _BROWSER_BLOCKED_PORTS: raise argparse.ArgumentTypeError(f'Port {port} is blocked by browsers including Safari; use 4188 or 4191')
    return port

def main(root: Path):
    executable_suffix = '.exe' if os.name == 'nt' else ''
    p = argparse.ArgumentParser()
    p.add_argument('--port', type=browser_port, default=4188)
    p.add_argument('--storage', type=Path, default=root / 'build/native-web/session')
    p.add_argument('--engine', type=Path, default=root / ('build/legacy/src/spps/spps' + executable_suffix))
    p.add_argument('--mesher', type=Path, default=root / ('build/legacy/src/tetgen/tetgen' + executable_suffix))
    p.add_argument('--frontend', type=Path, default=root / 'src/workbench-web/dist/index.html')
    p.add_argument('--ready-file',type=Path)
    p.add_argument('--host-pipe',action='store_true')
    a = p.parse_args()
    # Initialize numerical DLLs on the owning thread before HTTP workers start.
    # Windows can otherwise block during a first NumPy import in a request thread.
    import numpy
    from .native_planar import geometry_library
    geometry_library()
    desktop_key=os.environ.get('ISIMPA_DESKTOP_TOKEN')
    from .desktop import DesktopFiles

    owner_lock=None
    if a.ready_file:
        if not desktop_key:raise ValueError('A desktop bootstrap requires host authorization')
        from .desktop_lock import acquire
        owner_lock = acquire(a.storage)
    service = NativeService(a.storage, a.engine, a.mesher,resume=True)
    desktop=DesktopFiles(service)
    token = secrets.token_urlsafe(32)
    backend_files=[*sorted(Path(__file__).parent.glob('*.py')),Path(__file__).parent/'schemas/workbench-wire-v1.schema.json',a.engine,a.mesher,a.engine.parent.parent/('ctr/classicalTheory.exe' if os.name=='nt' else 'ctr/classicalTheory')]
    backend_sha=__import__('hashlib').sha256(b''.join(p.read_bytes() for p in backend_files if p.is_file())).hexdigest()
    frontend_sha=__import__('hashlib').sha256(a.frontend.read_bytes()).hexdigest()
    from .wire_contract import schema_fingerprint
    schema_sha=schema_fingerprint(files('isimpa_workbench').joinpath('schemas/workbench-wire-v1.schema.json').read_bytes())

    class Handler(BaseHTTPRequestHandler):

        def log_message(self, *args):
            pass

        def allowed(self):
            host = self.headers.get('Host', '')
            origin = self.headers.get('Origin')
            return host == f'127.0.0.1:{a.port}' and (not origin or origin == f'http://{host}')

        def _send(self, value, status=200, content_type='application/json'):
            data = canonical(value) if content_type == 'application/json' else value
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            try:self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError):pass

        def send(self,value,status=200,content_type='application/json'):
            self._response=(value,status,content_type)

        def do_GET(self):
            self._response=None
            self.route_GET()
            if self._response is not None:self._send(*self._response)

        def route_GET(self):
            if desktop_key and self.headers.get('X-Isimpa-App-Token')!=desktop_key and self.headers.get('X-Isimpa-Desktop-Token')!=desktop_key:
                self.send({'error':'Native app authorization required'},403);return
            if not self.allowed():
                self.send({'error': 'Origin/host rejected'}, 403)
                return
            url = urlparse(self.path)
            parts = url.path.split('/')
            if url.path == '/':
                if 'native' not in parse_qs(url.query) and 'design' not in parse_qs(url.query):
                    self.send_response(302);self.send_header('Location','/?native=1');self.send_header('Content-Length','0');self.end_headers();return
                self.send(a.frontend.read_bytes(), content_type='text/html; charset=utf-8')
                return
            if url.path == '/api/v1/session':
                self.send({'sessionId': service.session_id, 'token': token, 'protocol': 'isimpa.workbench/1', 'schemaSha256': schema_sha,'frontendSha256':frontend_sha,'backendSha256':backend_sha})
                return
            if self.headers.get('Authorization') != 'Bearer ' + token:
                self.send({'error': 'Session authorization required'}, 403)
                return
            try:
                with service.lock:
                    if url.path == '/api/v1/examples':
                        entries = []
                        for filename, name, urlref in [('teaching-room.proj', 'Teaching room', 'https://i-simpa-wiki.readthedocs.io/fr/latest/tutorial_teaching_room.html'), ('elmia-hall.proj', 'Elmia Hall · Round Robin reference', 'https://i-simpa-wiki.readthedocs.io/fr/latest/tutorial_Elmia_hall.html'), ('clarity-1000m3.proj', 'Clarity validation · 1,000 m³', 'https://i-simpa.univ-gustave-eiffel.fr/support/resources/code-verification')]:
                            path = root / 'build/native-web/public-projects' / filename
                            if path.is_file():
                                entries.append({'name': name, 'assetId': service.asset(path, 'project_original')['assetId'], 'url': urlref})
                        self.send(entries)
                        return
                    if url.path == '/api/v1/state':
                        did = service.active_document_id or next(reversed(service.documents), None)
                        self.send({'project': service.snapshot(did) if did else None, 'jobs': [service.job(k) for k in service.jobs if not did or service.jobs[k]['dto']['capture']['context']['projectId'] == service.documents[did].project_id]})
                        return
                    if parts[:4] == ['', 'api', 'v1', 'buffers']:
                        self.send(service.buffers[parts[4]], content_type='application/octet-stream')
                        return
                    if parts[:4] == ['', 'api', 'v1', 'assets']:
                        path = service.assets[parts[4]]
                        self.send(path.read_bytes(), content_type='application/octet-stream')
                        return
                    if parts[:4] == ['', 'api', 'v1', 'job-logs']:
                        job = service.jobs[parts[4]]
                        text = '\n'.join((f'--- {p.name} ---\n' + p.read_text(errors='replace')[-16000:] for p in sorted((job['directory'] / 'logs').glob('*.log'))))
                        self.send({'text': text[-48000:]})
                        return
                    if url.path == '/api/v1/events':
                        after = int(parse_qs(url.query).get('after', ['0'])[0])
                        events = [e for e in service.events if e['sequence'] > after]
                        text = ''.join(('id: ' + str(e['sequence']) + '\ndata: ' + json.dumps(e) + '\n\n' for e in events)) or ': heartbeat\n\n'
                        self.send(text.encode(), content_type='text/event-stream')
                        return
                self.send({'error': 'Not found'}, 404)
            except Exception as e:
                self.send({'error': str(e)}, 400)

        def do_POST(self):
            self._response=None
            self.route_POST()
            if self._response is not None:self._send(*self._response)

        def route_POST(self):
            if self.path.startswith('/api/v1/desktop/'):
                if not desktop_key or not self.allowed() or self.headers.get('X-Isimpa-Desktop-Token')!=desktop_key:
                    self.send({'error':'Native host authorization required'},403);return
                try:
                    size=int(self.headers.get('Content-Length','0'))
                    if not 0<size<1048576:raise ValueError('Invalid native request size')
                    args=json.loads(self.rfile.read(size))
                    if self.path.rsplit('/',1)[1] in ('shutdown','cancel'):self.send(desktop.dispatch(self.path.rsplit('/',1)[1],args))
                    else:
                        with service.lock:self.send(desktop.dispatch(self.path.rsplit('/',1)[1],args))
                except Exception as e:self.send({'error':str(e)},400)
                return
            if not self.allowed() or self.headers.get('Authorization') != 'Bearer ' + token:
                self.send({'error': 'Session/origin rejected'}, 403)
                return
            try:
                size=int(self.headers.get('Content-Length','0'))
                filename=unquote(self.headers.get('X-File-Name','project.proj'))
                limit=asset_upload_limit(filename) if self.path=='/api/v1/assets' else 2*1024*1024
            except Exception as error:
                self.send({'error':str(error)},400);return
            if size < 1 or size > limit:
                self.send({'error': 'Body size outside limit'}, 413)
                return
            data = self.rfile.read(size)
            try:
                if self.path == '/api/v1/assets':
                    with service.lock:
                        self.send(service.upload(filename, data))
                elif self.path == '/api/v1/commands':
                    self.send(service.command(json.loads(data)))
                else:
                    self.send({'error': 'Not found'}, 404)
            except Exception as e:
                self.send({'error': str(e)}, 400)
    server = ThreadingHTTPServer(('127.0.0.1', a.port), Handler)
    a.port=server.server_address[1]
    if a.ready_file:
        from .checkpoints import atomic
        atomic(a.ready_file,canonical({'port':a.port,'sessionId':service.session_id,'token':token,'frontendSha256':frontend_sha,'backendSha256':backend_sha,'schemaSha256':schema_sha}))
        a.ready_file.chmod(0o600)
    if a.host_pipe:
        import threading,sys
        def watch_host():
            while sys.stdin.buffer.read(1):pass
            server.shutdown()
        threading.Thread(target=watch_host,daemon=True,name='desktop-owner').start()
    print(f'Native workbench: http://127.0.0.1:{a.port}/?native=1 (storage: {service.storage})', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        service.close()
        server.server_close()
