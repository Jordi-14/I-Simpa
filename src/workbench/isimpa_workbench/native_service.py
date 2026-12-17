"""Bounded native web adapter. Existing project/engine/readers remain authoritative."""
from __future__ import annotations
from dataclasses import asdict
import copy
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import shutil
import struct
import threading
import uuid
import xml.etree.ElementTree as ET
import zipfile
from .contracts import EntityKind, EntityRef, ValidationError, JobState
from .execution import prepare_run, verify_snapshot, JobSupervisor, _write_json
from .model import ProjectDocument,NS
from .frequency_selection import selected_columns, sum_rows
from .results import read_gabe, read_csbin
from .fresh_preparation import export_config, prepare_fresh
from .native_edit import METHOD_KEYS, editable_keys, update_entity, clone_material
from .acoustic_analysis import analyse
from .job_progress import native_progress
from .wire_contract import validate, assert_command_context, resolve_request, ProtocolError, RESULT_READ_OPS
from .calculation_scope import current as current_scope
from .native_study import ensure as ensure_study

def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()

def identity() -> str:
    return str(uuid.uuid4())

def reference(r):
    return {'projectId': r.project_id, 'scenarioId': r.scenario_id, 'entityId': r.entity_id, 'kind': r.kind.value}


def asset_upload_limit(name):
    """Project archives include completed raw runs; CAD references stay smaller."""
    extension=Path(name).suffix.lower()
    if extension not in ('.proj','.isimpa','.dxf','.csv','.txt','.xhn','.ply','.stl','.3ds','.poly','.mesh','.nff','.bin','.asc','.json','.py','.gabe','.recp','.recps','.gap','.csbin','.rpi','.pbin','.mat','.li8','.zip'):raise ProtocolError('Choose a supported project, geometry or acoustic data file')
    return (256 if extension in ('.proj','.isimpa') else 64 if extension=='.dxf' else 8 if extension=='.csv' else 32)*1024*1024

class NativeService:

    def __init__(self, storage: Path, engine: Path, mesher: Path | None = None, *, resume=False):
        self.storage = storage.resolve()
        self.storage.mkdir(parents=True, exist_ok=True)
        self.engine = engine.resolve()
        self.mesher = (mesher or self.engine.parent.parent / "tetgen" / ("tetgen.exe" if self.engine.suffix.lower() == ".exe" else "tetgen")).resolve()
        self.session_id = identity()
        self.lock = threading.RLock()
        self.assets = {}
        self.buffers = {}
        self.documents = {}
        self.document_studies = {}
        self.active_document_id = None
        self.storage_state = {}
        self.jobs = {}
        from .native_dataset_store import DatasetStore
        self.datasets = DatasetStore(self)
        self.receipts = {}
        self.events = []
        self.sequence = 0
        self.resume=resume
        self.supervisor = JobSupervisor(self.storage / 'runs',recover=not resume)
        self.receipt_file = self.storage / 'command-receipts.json'
        self.selection_revision = {}
        self.revisions = {}
        self.origins = {}
        self.probes = {}
        self.frozen = {}
        self.recovery_warnings=[]
        if resume:
            from .native_recovery import recover
            recover(self)

    def close(self):
        self.supervisor.close()

    def asset(self, path: Path, role='engine_output', name=None):
        data = path.read_bytes()
        sha = digest(data)
        aid = 'asset-' + sha
        original_name=path.name
        if role=='saved_copy':
            snapshot=self.storage/'exports/.assets'/(sha+path.suffix.lower());snapshot.parent.mkdir(parents=True,exist_ok=True)
            if not snapshot.exists():
                temporary=snapshot.with_suffix(snapshot.suffix+'.tmp');temporary.write_bytes(data);temporary.replace(snapshot)
            path=snapshot
        self.assets[aid] = path
        return {'assetId': aid, 'name': name or original_name, 'sha256': sha, 'bytes': len(data), 'role': role}

    def upload(self, name: str, data: bytes):
        limit=asset_upload_limit(name)
        if len(data)>limit:raise ProtocolError(f'Upload exceeds the {limit//(1024*1024)} MiB limit for {Path(name).suffix.lower()} files')
        path = self.storage / 'uploads' / digest(data) / (Path(name).name or 'project.proj')
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_bytes(data)
            path.chmod(292)
        return self.asset(path, 'geometry' if name.lower().endswith('.dxf') else 'resource_bundle' if path.suffix.lower() in ('.csv','.txt','.xhn') else 'project_original')

    def provenance(self, origin='native', notes=(), hashes=()):
        return {'origin': origin, 'producer': 'I-Simpa native web adapter', 'producerVersion': '1', 'artifactHashes': list(hashes), 'notes': list(notes)}

    def context(self, did):
        doc = self.documents[did]
        return {'documentId': did, 'projectId': doc.project_id, 'scenarioId': doc.scenario_id, 'revision': self.revisions[did]}

    def document_for_capture(self, capture, did=None, *, captured=False):
        """Resolve the capture's scenario inside one open study copy.

        Explicit context owns both result reads and definition edits. A request
        from another scenario still uses the capture's scenario in that same
        Study, never the first project/scenario match in another reopened copy.
        Captured bytes and context are not rewritten to a live document context.
        """
        origin=capture['context']
        def matches(key):
            doc=self.documents.get(key)
            return doc is not None and doc.project_id==origin['projectId']
        def scenario(key):
            if not matches(key):return None
            if self.documents[key].scenario_id==origin['scenarioId']:return key
            study=self.document_studies.get(key)
            return next((member for member,row in study.scenarios.items() if row['id']==origin['scenarioId']),None) if study else None
        if did is not None:
            if not matches(did):raise ProtocolError('Captured run does not belong to this document project',code='stale_context')
            return scenario(did)
        preferred=(origin['documentId'],self.active_document_id) if captured else (self.active_document_id,origin['documentId'])
        for key in preferred:
            if matches(key):return scenario(key)
        candidates=[key for key,doc in self.documents.items() if matches(key) and doc.scenario_id==origin['scenarioId']]
        if len(candidates)>1:raise ProtocolError('Choose an open document context for this captured run',code='stale_context')
        return candidates[0] if candidates else None

    def result_datasets(self, run_id, did=None):
        """Return captured datasets plus only this document's derived overlays."""
        for jid,job in list(self.jobs.items()):
            if job['dto']['runId']!=run_id:continue
            self.job(jid)
            self.ensure_results(job)
            owner=self.document_for_capture(job['dto']['capture'],did)
            from .native_derived_maps import refresh
            ids=refresh(self,self.documents[owner],job) if owner else job['dto']['datasetIds']
            return [self.datasets[i]['descriptor'] for i in ids]
        return []

    def emit(self, event, payload):
        self.sequence += 1
        packet = {'protocol': 'isimpa.workbench/1', 'kind': 'event', 'sessionId': self.session_id, 'sequence': self.sequence, 'event': event, 'payload': payload}
        validate(packet, 'Event')
        self.events.append(packet)
        if len(self.events) > 1000:
            self.events = self.events[-1000:]

    def buffer(self, data: bytes, dtype: str, shape: list[int]):
        sha = digest(data)
        bid = 'buffer-' + sha
        self.buffers[bid] = data
        return {'bufferId': bid, 'sha256': sha, 'bytes': len(data), 'dtype': dtype, 'byteOrder': 'little', 'shape': shape}

    def geometry(self, doc):
        g = doc.geometry()
        owners = {}
        unowned = []
        for face in g.faces:
            if face.entity_id:
                owners.setdefault(face.entity_id, []).append(face.vertices)
            else:
                unowned.append(face.vertices)
        triangles = []
        spans = []
        for eid, faces in owners.items():
            spans.append({'entity': reference(doc.entity(eid).ref), 'firstTriangle': len(triangles), 'triangleCount': len(faces)})
            triangles.extend(faces)
        appearance=[]
        for span in spans:
            node=doc.node_for(span['entity']['entityId']);raw=node.get('{'+NS+'}appearance')
            if not raw:continue
            info=json.loads(raw);appearance.append(info)
            if len(info.get('color',[]))==3:span['originalColor']=info['color']
            uvs=info.get('uvTriangles',[])
            if len(uvs)==span['triangleCount']:
                flat=[v for tri in uvs for point in tri for v in point]
                if len(flat)==span['triangleCount']*6:span['uvs']=self.buffer(struct.pack('<'+'f'*len(flat),*flat),'float32',[span['triangleCount']*3,2])
            if info.get('textureMember') and span.get('uvs'):
                from .native_workspace import asset_bytes
                span['texture']=asset_bytes(self,doc.working_member(info['textureMember']),Path(info['textureMember']).name)
        triangles.extend(unowned)
        if not g.vertices or not triangles:
            raise ProtocolError('No decoded native geometry')
        positions = self.buffer(struct.pack('<' + 'd' * len(g.vertices) * 3, *(v for p in g.vertices for v in p)), 'float64', [len(g.vertices), 3])
        indices = self.buffer(struct.pack('<' + 'I' * len(triangles) * 3, *(v for t in triangles for v in t)), 'uint32', [len(triangles), 3])
        return {**({'appearanceHash':digest(canonical(appearance))} if appearance else {}),'geometryHash': digest(canonical({'vertices': g.vertices, 'faces': [f.vertices for f in g.faces]})), 'frameId': 'native-world', 'unit': 'm', 'axes': 'right_handed_z_up', 'positions': positions, 'triangles': indices, 'surfaces': spans}

    def snapshot(self, did):
        doc = self.documents[did]
        from .native_study import ensure
        study=ensure(self,did)
        materials = {m.native_key: m.ref.entity_id for m in doc.materials()}
        entities = []
        surface_areas={}
        try:
            from .native_room import area as triangle_area
            g=doc.geometry()
            for face in g.faces:surface_areas[face.entity_id]=surface_areas.get(face.entity_id,0.)+triangle_area([g.vertices[i] for i in face.vertices])
        except (ValidationError,ProtocolError):pass
        for e in doc.entities():
            props = []
            editable = editable_keys(doc,e)
            for key, p in e.properties.items():
                if not re.fullmatch('[A-Za-z0-9][A-Za-z0-9._:-]*', key):
                    continue
                typ = {'float': 'number', 'int': 'number', 'bool': 'boolean'}.get(p.spec.value_type, 'string')
                value = p.value
                if e.ref.kind==EntityKind.SURFACE and key=='aire' and e.ref.entity_id in surface_areas:value=surface_areas[e.ref.entity_id]
                if key == 'idmat':
                    value = materials.get(str(value))
                valid = value is not None and (typ == 'number' and type(value) in (float, int) and math.isfinite(value) or (typ == 'boolean' and type(value) is bool) or (typ == 'string' and type(value) is str))
                spec = {'key': key, 'label': p.spec.label, 'valueType': typ, 'unit': p.spec.unit or None, 'minimum': p.spec.minimum, 'maximum': p.spec.maximum, 'readOnly': p.spec.read_only, 'required': False, 'choices': [c[0] for c in p.spec.choices]}
                if e.ref.kind!=EntityKind.SURFACE: spec['readOnly'] = key not in editable
                props.append({'spec': spec, 'value': value if valid else None, 'state': 'known' if valid else 'missing', 'provenance': self.provenance('derived' if e.ref.kind==EntityKind.SURFACE and key=='aire' and e.ref.entity_id in surface_areas else 'imported', ['Surface area from retained geometry'] if e.ref.kind==EntityKind.SURFACE and key=='aire' and e.ref.entity_id in surface_areas else [p.provenance])})
            node=doc.node_for(e.ref.entity_id)
            if e.ref.kind==EntityKind.SURFACE:
                props.append({'spec':{'key':'geometry.editable','label':'Geometry editing enabled','valueType':'boolean','unit':None,'minimum':None,'maximum':None,'readOnly':True,'required':False,'choices':[]},'value':node.get('{'+NS+'}geometry_editable')=='1','state':'known','provenance':self.provenance(notes=['Explicit surface-protection state; physical edits use validated geometry commands.'])})
                props.append({'spec':{'key':'geometry.enabled','label':'Acoustic surface enabled','valueType':'boolean','unit':None,'minimum':None,'maximum':None,'readOnly':True,'required':False,'choices':[]},'value':node.get('{'+NS+'}surface_enabled')!='0','state':'known','provenance':self.provenance(notes=['Independent of viewport visibility; inactive faces are omitted only from calculation preparation.'])})
            extra={}
            if node.get('{'+NS+'}geometry_reference_unresolved'):extra['geometryBindingUnresolved']=True
            if e.ref.kind==EntityKind.POINT_RECEIVER:extra['orientationTargetId']=node.get('{'+NS+'}orientation_target') or None
            if e.ref.kind==EntityKind.SOURCE:
                from .source_processing import processing
                extra['sourceProcessing']=processing(doc,e.ref.entity_id)
            if node.get('{'+NS+'}group_path'):extra['groupPath']=node.get('{'+NS+'}group_path')
            if node.get('{'+NS+'}mapping_polygon'):extra['mappingPolygonM']=json.loads(node.get('{'+NS+'}mapping_polygon'));extra['mappingHolesM']=json.loads(node.get('{'+NS+'}mapping_holes','[]'));extra['samplingEstimator']=node.get('{'+NS+'}sampling_estimator','legacy-cover-grid-clipped-v2')
            if node.get('{'+NS+'}region_triangles'):extra['regionTrianglesM']=json.loads(node.get('{'+NS+'}region_triangles'))
            if e.ref.kind in (EntityKind.FITTING_ZONE,EntityKind.VOLUME,EntityKind.SURFACE_RECEIVER):
                from .legacy_geometry import read_face_group
                pairs=set()
                for gr in node.iter('gr'):
                    if gr.get('pointer') and gr.get('facesFile'):pairs.update(read_face_group(doc.working_member(gr.get('facesFile'))))
                if pairs:extra['boundSurfaceIds']=list(dict.fromkeys(f.entity_id for f in doc.geometry().faces if (f.group_index,f.face_index) in pairs and f.entity_id))
            entities.append({'ref': reference(e.ref), 'label': e.label, 'nativeScope': 'face_group' if e.ref.kind == EntityKind.SURFACE else 'object', 'parentId': None, 'properties': props,**extra})
        try:
            geometry = self.geometry(doc)
            reason = None
        except (ValidationError, ProtocolError) as e:
            geometry = None
            reason = str(e)
        from .native_workspace import retained
        group_records=retained(doc,'groups',[])
        tree_groups=[{'path':r,'kind':'surface'} if isinstance(r,str) else r for r in group_records]
        group_colours=[{'path':k,'color':v} for k,v in sorted(retained(doc,'group-colors',{}).items())]
        from .native_extensions import definitions,token,trust_set
        tools=[{k:t[k] for k in ('id','name','hook')}|{'trusted':token(doc,t) in trust_set(self)} for t in definitions(doc)]
        from .source_processing import direct_settings
        from .early_geometry import settings as early_settings
        return {'airRegionRoleHash':digest(canonical(retained(doc,'boundary-roles',{}))),'earlySettings':early_settings(doc),'earlyView':retained(doc,'early-view',None),'preferredResultDatasetId':retained(doc,'preferred-result',None),'directView':retained(doc,'direct-view',None),'directSettings':direct_settings(doc),'userTools':tools,'groupColors':group_colours,'treeGroups':tree_groups,'context': self.context(did), 'name': doc.title, 'study': study.dto(), 'calculationScope': current_scope(doc), 'projectFormat':doc.container_format, 'storageState':self.storage_state.get(did,'checkpointed' if self.resume else 'session_only'), 'readOnly': doc.read_only, 'dirty': doc.dirty, 'canUndo': bool(doc.commands.undo_label), 'canRedo': bool(doc.commands.redo_label), 'original': self.origins[did], 'entities': entities, 'geometry': geometry, 'geometryUnavailableReason': reason, 'selectionRevision': self.selection_revision[did], 'selection': [reference(e) for e in doc.selection.items], 'supportedCommands': [] if doc.read_only else ['project.save','entity.create','entity.duplicate','entity.delete','geometry.import','source.import','source.balloon_import','project.cad_import', 'material.assign', 'property.set', 'entity.update', 'material.clone', 'method.configure', 'project.undo', 'project.redo', 'project.save_copy'], 'warnings': list(doc.warnings) + self.recovery_warnings + ['Each new run exports current inputs and generates a fresh TetGen mesh. Original geometry is preserved; failed topology needs CAD correction.']}

    def method(self, doc):
        from .execution import _method
        node=_method(doc.root,'spps');return doc.entity(doc._node_ids[node])

    def axis(self, bands):
        return {'kind': 'bands', 'bandwidth': 'third_octave', 'convention': {'standard': None, 'edition': None, 'basis': 'native_nominal', 'evidence': 'decoded'}, 'bands': [{'id': 'band-' + str(f), 'nominalHz': float(f), 'centreHz': None, 'lowerHz': None, 'upperHz': None} for f in bands]}

    def capabilities(self, did, scope=None):
        exe_hash = digest(self.engine.read_bytes()) if self.engine.is_file() else None
        from .calculation_scope import current as current_scope, validate as validate_scope
        doc = self.documents[did]
        scope=validate_scope(doc,scope) if scope is not None else current_scope(doc)
        scope_hash=digest(canonical(scope))[:12]
        cache_key = (did, self.revisions[did], exe_hash,scope_hash)
        if cache_key in self.probes:
            return copy.deepcopy(self.probes[cache_key])
        doc = self.documents[did]
        reason = None
        runtime = None
        mappings = {}
        try:
            if not self.engine.is_file() or not self.mesher.is_file(): raise ValidationError('SPPS or TetGen executable is unavailable')
            config, mappings, _, _ = export_config(doc,source_ids=scope['sourceIds'],receiver_ids=scope['receiverIds'])
            from .polygon_sampling import require_engine
            require_engine(config,self.engine)
            from .polygon_sampling import engine_capabilities
            receiver_estimators=engine_capabilities(str(self.engine),exe_hash).get('receiverEstimators',['legacy-cover-grid-clipped-v2'])
            runtime = 'fresh-tetgen-' + digest(self.mesher.read_bytes())
        except (ValidationError,OSError) as e: reason=str(e)
        try:
            m = self.method(doc)
        except (StopIteration,ValidationError) as error:
            candidates=[e for e in doc.entities(EntityKind.METHOD) if doc.node_for(e.ref.entity_id).tag=='spps']
            if not candidates:return []
            m=candidates[0];reason=str(error)
        bands = sorted((int(k.split('.')[1]) for k in m.properties if k.startswith('bands.')))
        try:
            from .fresh_preparation import spectrum
            from .referenced_directivity import referenced_balloon,balloon_bands
            supported=set(bands)
            for source in doc.entities(EntityKind.SOURCE):
                if source.ref.entity_id not in scope['sourceIds']:continue
                if source.properties.get('enable') and source.properties['enable'].value is False:continue
                supported &= {f for f,level in spectrum(doc,source).items() if -300<=level<=300}
                node=doc.node_for(source.ref.entity_id)
                directivity=node.find("prop/p[@name='directivite']")
                if directivity is not None and directivity.get('choice')=='5':
                    _,data=referenced_balloon(doc,node,[]);supported &= set(balloon_bands(data))
            bands=sorted(supported)
            if not bands:reason=reason or 'Selected sources have no shared bands with usable effective levels.'
        except (ValidationError,KeyError,ValueError) as error:
            reason=reason or str(error)

        settings = []
        for key in METHOD_KEYS:
            if key not in m.properties:
                continue
            p = m.properties[key]
            settings.append({'key': key, 'label': p.spec.label, 'valueType': 'string' if p.spec.value_type in ('choice','str') else 'boolean' if p.spec.value_type=='bool' else 'number', 'unit': p.spec.unit or None, 'minimum': p.spec.minimum, 'maximum': p.spec.maximum, 'readOnly': False, 'required': True, 'choices': [c[0] for c in p.spec.choices]})
        cap = {'capabilityId': 'spps-' + did, 'capabilityVersion': 'revision-' + str(self.revisions[did]) + '-' + (exe_hash or 'missing')[:12]+'-'+scope_hash, 'methodId': 'spps', 'methodEntity': reference(m.ref), 'label': 'SPPS · native receiver energy', 'availability': 'unavailable' if reason else 'available', 'reason': reason, 'executableHash': digest(self.engine.read_bytes()) if self.engine.is_file() else None, 'runtimeIdentity': runtime, 'requiresClosedRoom': True, 'requiresMesh': True, 'frequencies': {'kind': 'bands', 'axis': self.axis(bands)} if bands else {'kind': 'unavailable', 'reason': 'No native band definition'}, 'outputs': [{'outputId': 'receiver_echograms', 'label': 'Point receiver energy echogram', 'representation': 'energy_time', 'receiverDomain': 'point', 'availability': 'unavailable' if reason else 'available', 'reason': reason}], 'settings': settings, 'provenance': self.provenance(notes=['Fresh current-project export and TetGen meshing. Native fitting-region spectra and transparent tetrahedral partitions are exported.'])}
        if reason is None:cap['receiverEstimators']=receiver_estimators
        from .calculation_scope import actors
        available=set(actors(doc)['receiverIds'])
        # An empty study still advertises engine capabilities. Missing actors are
        # prerequisites, not a disappearance of the engine's output definitions.
        has_point=any(e.ref.entity_id in available for e in doc.entities(EntityKind.POINT_RECEIVER))
        has_surface=any(e.ref.entity_id in available for e in doc.entities(EntityKind.SURFACE_RECEIVER))
        if not has_point:cap['outputs'][0].update(availability='unavailable',reason='Add an active point receiver in Model.')
        cap['outputs'].append({'outputId':'surface_levels','label':'Surface sound mapping','representation':'scalar_band','receiverDomain':'surface_samples','availability':cap['availability'] if has_surface else 'unavailable','reason':reason if has_surface else 'Add an active mapping surface in Model.'})
        validate(cap, 'MethodCapability')
        from .native_direct import capability
        prepared={}
        direct=capability(self,did,scope,prepared)
        from .native_early import capability as early_capability
        early=early_capability(self,did,scope,direct,prepared.get('data'))
        result=[cap]+([direct]if direct else[])+([early]if early else[])
        if reason is None:
            # Old revisions cannot be queried with the current command context.
            # Keep current-scope probes bounded without discarding model history.
            for key in list(self.probes):
                if key[0]==did and key[1]!=self.revisions[did]:self.probes.pop(key)
            self.probes[cache_key]=copy.deepcopy(result)
            while len(self.probes)>64:self.probes.pop(next(iter(self.probes)))
        return result

    def _record_receipts(self):
        temporary = self.receipt_file.with_suffix('.tmp')
        temporary.write_bytes(canonical(self.receipts))
        temporary.replace(self.receipt_file)

    def _persist_document(self,did):
        if not self.resume or not did:return
        doc=self.documents[did]
        if doc.read_only:return
        try:
            from .checkpoints import persist
            persist(self,did);self.storage_state[did]='checkpointed'
        except (OSError,ValueError,ValidationError) as error:
            self.storage_state[did]='session_only'
            message='Working checkpoint could not be stored: '+str(error)+'. Inputs remain in this session; save a project file.'
            if message not in self.recovery_warnings:self.recovery_warnings.append(message)

    def _persist_job(self,j):
        if not self.resume or j['directory'].parent!=self.storage/'runs':return
        _write_json(j['directory']/'native-job.json',{k:j[k] for k in ('dto','method','receiverMap','receivers')})

    def command(self, c):
        with self.lock:
            validate(c, 'Command')
            if c['sessionId'] != self.session_id:
                raise ProtocolError('Session changed', code='conflict')
            from .native_lifecycle import READ_ONLY,MUTATIONS
            from .native_study import READ_ONLY as STUDY_READ,MUTATIONS as STUDY_MUTATE
            READ_ONLY=READ_ONLY|STUDY_READ|{'workspace.query'}|{'comparison.query','report.export','result.context','result.inspect'}
            MUTATIONS=MUTATIONS|STUDY_MUTATE|{'workspace.apply','workspace.run'}
            if c['op'] in READ_ONLY or c['op'] in ('project.get', 'project.cad_preview', 'engine.list', 'job.get', 'result.list', 'result.query', 'result.details'):
                try:
                    result = self.dispatch(c)
                    reply = {k: c[k] for k in ['protocol', 'requestId', 'sessionId', 'op']} | {'kind': 'reply', 'status': 'ok', 'result': result}
                    validate(reply, 'Reply')
                    return reply
                except (ProtocolError, ValidationError, OSError, ValueError, KeyError) as error:
                    return {k: c[k] for k in ['protocol', 'requestId', 'sessionId', 'op']} | {'kind': 'reply', 'status': 'error', 'error': {'code': getattr(error, 'code', 'invalid'), 'message': str(error), 'issues': [], 'retryable': False}}
            key = c['requestId']
            fingerprint = digest(canonical(c))
            if key in self.receipts:
                rec = self.receipts[key]
                if rec['hash'] != fingerprint:
                    raise ProtocolError('Request ID reused with a different payload', code='conflict')
                if 'reply' not in rec:
                    raise ProtocolError('Command outcome requires reconciliation; it will not be executed twice', code='conflict')
                return copy.deepcopy(rec['reply'])
            self.receipts[key] = {'hash': fingerprint}
            self._record_receipts()
            try:
                result = self.dispatch(c)
                from .native_study import after_command
                result=after_command(self,c['op'],result)
                if c['op'] in MUTATIONS or c['op'] in ('project.open','project.cad_import','material.assign','property.set','entity.update','material.clone','method.configure','project.undo','project.redo','project.save_copy'):
                    current=result['context']['documentId'] if 'context' in result else c.get('context',{}).get('documentId')
                    self._persist_document(current)
                    if isinstance(result,dict) and 'entities' in result and current:
                        if c['op']=='project.open':
                            result['storageState']=self.storage_state.get(current,'session_only')
                            result['warnings'] += [w for w in self.recovery_warnings if w not in result['warnings']]
                        else:
                            result=self.snapshot(current)
                reply = {k: c[k] for k in ['protocol', 'requestId', 'sessionId', 'op']} | {'kind': 'reply', 'status': 'ok', 'result': result}
                validate(reply, 'Reply')
            except Exception as error:
                code = error.code if isinstance(error, ProtocolError) else 'not_found' if isinstance(error, (KeyError, StopIteration)) else 'io' if isinstance(error, OSError) else 'invalid' if isinstance(error, (ValidationError, ValueError)) else 'internal'
                reply = {k: c[k] for k in ['protocol', 'requestId', 'sessionId', 'op']} | {'kind': 'reply', 'status': 'error', 'error': {'code': code, 'message': str(error), 'issues': [], 'retryable': code in ['stale_context', 'conflict', 'io']}}
            self.receipts[key]['reply'] = copy.deepcopy(reply)
            self._record_receipts()
            return reply

    def dispatch(self, c):
        op, args = (c['op'], c['args'])
        did = c.get('context', {}).get('documentId')
        doc = self.documents.get(did)
        if 'context' in c:
            if doc is None:
                raise ProtocolError('Document is no longer open', code='stale_context')
            assert_command_context(c, self.context(did), self.selection_revision[did])
            def check_refs(value):
                if isinstance(value,dict):
                    if 'entityId' in value and reference(doc.entity(value['entityId']).ref)!=value:
                        raise ProtocolError('Entity reference does not match the native object kind/context')
                    for child in value.values():check_refs(child)
                elif isinstance(value,list):
                    for child in value:check_refs(child)
            check_refs(args)
        if op in RESULT_READ_OPS and did:
            run_id=args.get('runId') or self.datasets[args['datasetId']]['descriptor']['runId']
            run=next((j for j in self.jobs.values() if j['dto']['runId']==run_id),None)
            if run is None:raise ProtocolError('Captured run is no longer available',code='not_found')
            self.document_for_capture(run['dto']['capture'],did)
        from .native_study import OPS as STUDY_OPS,dispatch as study_dispatch
        if op in STUDY_OPS:return study_dispatch(self,c,did,doc)
        if op=='workspace.run':
            if args.get('method')in('coherent_direct','coherent_early'):
                from .native_direct import submit
                return submit(self,did,method_id=args['method'])
            from .native_classical import submit as submit_classical
            return submit_classical(self,did)
        if op in ('workspace.query','workspace.apply'):
            from .native_workspace import dispatch as workspace_dispatch
            return workspace_dispatch(self,c,did,doc)
        if op in ('result.context','result.inspect','comparison.query','report.export'):
            from .native_analysis import dispatch as analysis_dispatch
            return analysis_dispatch(self,c,did,doc)
        from .native_lifecycle import OPS,dispatch as authoring_dispatch
        if op in OPS:return authoring_dispatch(self,c,did,doc)
        if op == 'project.open':
            names=('documents','document_studies','revisions','selection_revision','origins','jobs','datasets')
            previous={k:getattr(self,k).copy() for k in names};active=self.active_document_id
            try:
                source = self.assets[args['assetId']]
                if source.suffix.lower() not in ('.proj','.isimpa'):raise ProtocolError('Choose a .isimpa or legacy .proj project')
                doc = ProjectDocument.open(source)
                did = identity()
                if doc.container_format=='legacy_proj':doc._original_imports=[{'name':source.name,'role':'legacy_input','data':source.read_bytes()}]
                self.documents[did] = doc
                self.active_document_id=did
                self.revisions[did] = 0
                self.selection_revision[did] = 0
                self.origins[did] = self.asset(source, 'project_original')
                self.restore_runs(doc)
                return self.snapshot(did)
            except BaseException:
                for key,value in previous.items():setattr(self,key,value)
                self.active_document_id=active
                raise
        if op == 'project.get':
            return self.snapshot(did)
        if op in ('project.cad_preview','project.cad_import'):
            from .cad_layout import preview_layout,apply_layout
            asset=self.assets[args['assetId']]
            if asset.suffix.lower()!='.dxf':raise ProtocolError('Choose an ASCII DXF reference')
            data=asset.read_bytes()
            if op=='project.cad_preview':return preview_layout(doc,data)[2]
            if digest(data)!=args['sourceSha256']:raise ProtocolError('CAD reference changed since preview',code='conflict')
            previous_selection=doc.selection.items
            apply_layout(doc,data,args['gridSpacingM'])
            if op in ('project.undo','project.redo') and self.active_document_id in self.documents:
                did=self.active_document_id;doc=self.documents[did]
            if doc.selection.items!=previous_selection:self.selection_revision[did]+=1
            self.revisions[did]+=1
            return self.snapshot(did)
        if op in ('entity.update','material.clone'):
            if op=='entity.update':
                entries=args['changes']
                if len({v['key'] for v in entries})!=len(entries): raise ProtocolError('Duplicate acoustic property')
                update_entity(doc,args['entity']['entityId'],{v['key']:v['value'] for v in entries})
            else:
                eid=clone_material(doc,args['material']['entityId'],args['name'])
                doc.selection.set([doc.entity(eid).ref]);self.selection_revision[did]+=1
            self.revisions[did]+=1
            return self.snapshot(did)
        if op == 'result.details':
            record=self.datasets[args['datasetId']];d=record['descriptor']
            if d['runId']!=args['runId'] or d['kind']!='energy_time': raise ProtocolError('Select a captured point response')
            columns=selected_columns(d,args.get('frequencySelection'),args['bandId'])
            details=analyse(sum_rows(record['rows'],columns),record['step'],record['mode'],'direct' in d['quantity']['quantityId'],options=args.get('options'))
            if record.get('advanced') and 'direct' not in d['quantity']['quantityId']:
                from .native_advanced_parameters import metrics
                extra=metrics(record['advanced'],[d['bandAxis']['bands'][i] for i in columns]);details['metrics']=[m for m in details['metrics'] if m['id'] not in {x['id'] for x in extra}]+extra
                details['warnings'].append('LF/LFC use the recorded squared/absolute lateral projection channels respectively. G/LG use the captured source reference; no free-field source default is invented.')
            if 'direct' in d['quantity']['quantityId']:
                for metric in details['metrics']:
                    if metric['id']=='total_spl':metric['label']='Direct SPL'
                    else:metric.update(value=None,status='unavailable',reason='Direct-field-only capture: reverberant room parameters are unavailable.')
            if d['quantity']['sourceBasis']=='incoherent_sum':details['warnings'].append('Combined response from multiple active sources. These parameters describe that combined excitation; run one source at a time for source-specific room parameters.')
            return {k:args[k] for k in ('datasetId','runId','bandId','generation','frequencySelection') if k in args}|details
        if op == 'method.configure':
            method = self.method(doc)
            if args['method']['entityId'] != method.ref.entity_id or args['method']['kind'] != 'method':
                raise ProtocolError('Only the native SPPS method is bound')
            cap = self.capabilities(did,args.get('scope'))[0]
            specs = {s['key']: s for s in cap['settings']}
            settings = args['settings']
            if len({s['key'] for s in settings}) != len(settings) or {s['key'] for s in settings} != set(specs):
                raise ProtocolError('Unknown or missing native method settings')
            available = {b['id'] for b in cap['frequencies']['axis']['bands']} if cap['frequencies']['kind'] == 'bands' else set()
            if len(set(args['requestedBandIds'])) != len(args['requestedBandIds']) or not set(args['requestedBandIds']) <= available:
                raise ProtocolError('Unsupported native band selection')
            changes = {s['key']: s['value'] for s in settings}
            changes.update({k: 'band-' + k.split('.')[1] in args['requestedBandIds'] for k in method.properties if k.startswith('bands.')})
            with doc.commands.transaction('Configure native calculation'):
                doc.configure_method(method.ref, changes)
                if 'scope' in args:
                    from .calculation_scope import configure as configure_scope
                    configure_scope(doc,args['scope'])
            self.revisions[did] += 1
            s = self.snapshot(did)
            self.emit('project.changed', {'context': s['context'], 'changedEntityIds': [method.ref.entity_id], 'dirty': s['dirty'], 'canUndo': s['canUndo'], 'canRedo': s['canRedo']})
            return s
        if op in ['material.assign', 'property.set', 'project.undo', 'project.redo']:
            previous_selection=doc.selection.items
            if op == 'material.assign':
                if args['side'] != 'front':
                    raise ProtocolError('Rear-side editing is not bound by this slice', code='unavailable')
                doc.assign_material([e['entityId'] for e in args['surfaces']], args['material']['entityId'])
            elif op == 'property.set':
                for target in args['entities']:
                    e=doc.entity(target['entityId'])
                    if e.ref.kind in (EntityKind.MATERIAL,EntityKind.SOURCE,EntityKind.POINT_RECEIVER,EntityKind.SURFACE_RECEIVER) and args['propertyKey'] not in editable_keys(doc,e):
                        raise ProtocolError('This property is not an advertised editable acoustic input')
                doc.set_property([e['entityId'] for e in args['entities']], args['propertyKey'], args['value'])
            elif op == 'project.undo':
                doc.commands.undo()
            else:
                doc.commands.redo()
            if op in ('project.undo','project.redo') and self.active_document_id in self.documents:
                did=self.active_document_id;doc=self.documents[did]
            if doc.selection.items!=previous_selection:self.selection_revision[did]+=1
            self.revisions[did] += 1
            s = self.snapshot(did)
            self.emit('project.changed', {'context': s['context'], 'changedEntityIds': [], 'dirty': s['dirty'], 'canUndo': s['canUndo'], 'canRedo': s['canRedo']})
            return s
        if op == 'selection.set':
            doc.selection.set([EntityRef(e['projectId'], e['scenarioId'], e['entityId'], EntityKind(e['kind'])) for e in args['entities']])
            self.selection_revision[did] += 1
            result = {'context': self.context(did), 'selectionRevision': self.selection_revision[did], 'entities': [reference(e) for e in doc.selection.items]}
            self.emit('selection.changed', result)
            return result
        if op == 'engine.list':
            return self.capabilities(did or self.active_document_id or next(reversed(self.documents)),args.get('scope')) if self.documents else []
        if op == 'job.submit':
            return self.submit(did, args['request'])
        if op in ['job.get', 'job.cancel']:
            if op == 'job.cancel' and (not self.jobs[args['jobId']].get('imported')):
                self.supervisor.cancel(args['jobId'])
            return self.job(args['jobId'])
        if op == 'job.retry':
            if args['mode']=='captured':
                from .native_jobs import captured_retry
                return captured_retry(self,did,args['jobId'])
            parent=self.jobs[args['jobId']]
            if parent['dto']['capture']['context']['projectId']!=doc.project_id:raise ProtocolError('The run does not belong to this study')
            if self.job(args['jobId'])['state'] not in ('succeeded','failed','cancelled','interrupted'):raise ProtocolError('Finish or cancel the parent run before retrying')
            if parent['method'].get('methodId')=='ctr':
                from .native_classical import submit
                new=submit(self,did)
            elif parent['method'].get('methodId')in('coherent_direct','coherent_early'):
                from .native_direct import submit
                new=submit(self,did,method_id=parent['method']['methodId'])
            else:new = self.submit(did, args['request'])
            self.jobs[new['jobId']]['dto']['parentJobId'] = args['jobId']
            self._persist_job(self.jobs[new['jobId']])
            return self.job(new['jobId'])
        if op == 'result.list':
            return self.result_datasets(args['runId'],did)
        if op == 'result.query':
            record = self.datasets[args['datasetId']]
            d = record['descriptor']
            validate(d, 'Dataset')
            if d['runId'] != args['runId']:
                raise ProtocolError('Wrong captured run')
            columns = selected_columns(d,args.get('frequencySelection'),args['bandId'])
            data = record['rows']
            start = args['offset']
            rows = data[start:start + args['limit']]
            from .native_scalar_results import selected_values
            values = selected_values(rows,columns,d['quantity'])
            page = {k: args[k] for k in ['datasetId', 'runId', 'queryId', 'generation', 'bandId', 'offset','frequencySelection'] if k in args} | {'total': len(data), 'values': values, 'validity': ['valid' if v is not None else 'missing' for v in values]}
            validate(page, 'ResultPage')
            return page
        if op == 'project.save_copy':
            return self.save_copy(did,args['destinationToken'],args['format'],args.get('name'))
        raise ProtocolError('This command is not bound yet', code='unavailable')

    def submit(self, did, request):
        validate(request, 'CalculationRequest')
        from .native_extensions import hook
        hook(self,did,'before_run')
        doc = self.documents[did]
        from .calculation_scope import validate as validate_scope
        if len(request['methods'])!=1:raise ProtocolError('Select one SPPS configuration')
        selected=request['methods'][0]
        scope=validate_scope(doc,{k:selected[k] for k in ('sourceIds','receiverIds')})
        if not scope['sourceIds']:raise ProtocolError('Select at least one source')
        caps = self.capabilities(did,scope)
        domains = {e.ref.entity_id: ('point' if e.ref.kind==EntityKind.POINT_RECEIVER else 'surface_samples') for e in doc.entities() if e.ref.kind in (EntityKind.POINT_RECEIVER,EntityKind.SURFACE_RECEIVER)}
        effective = resolve_request(request, caps, domains)
        if len(effective) != 1:
            raise ProtocolError('First native slice runs one SPPS configuration')
        m = effective[0]
        from .native_study import inputs as scenario_inputs
        # Freeze the active inputs, without recompressing unrelated archived runs.
        frozen = ProjectDocument(doc.source_path,scenario_inputs(doc),doc._infos,doc.project_xml_member)
        method = self.method(frozen)
        changes={s['key']:s['value'] for s in m['settings']}
        changes.update({k:'band-'+k.split('.')[1] in request['requestedBandIds'] for k in method.properties if k.startswith('bands.')})
        frozen.configure_method(method.ref,changes)
        selected_receivers={r for output in m['outputScopes'] for r in output['receiverIds']}
        snapshot, stages = prepare_fresh(frozen, self.engine, self.storage / 'runs', self.mesher,source_ids=set(scope['sourceIds']),receiver_ids=selected_receivers)
        native_map = json.loads((snapshot.directory / 'entity-map.json').read_text())
        if set(m['sourceIds']) != set(native_map['sources'].values()) or selected_receivers != set(native_map['point_receivers'].values())|set(native_map['surface_receivers'].values()):
            raise ProtocolError('Prepared sources/receivers do not match the captured calculation scope')
        native = ET.parse(snapshot.directory / 'config.xml').getroot()
        normalized = copy.deepcopy(native)
        normalized.attrib.pop('workingdirectory', None)
        geo = self.geometry(doc)['geometryHash']
        absorption = native.find('surface_absorption_enum')
        assignments = sorted((e.ref.entity_id, e.properties['idmat'].value)
                             for e in frozen.entities(EntityKind.SURFACE) if 'idmat' in e.properties)
        mat = digest(canonical({'assignments': assignments,
                                'coefficients': digest(ET.tostring(absorption) if absorption is not None else b'')}))
        src = digest(ET.tostring(native.find('sources')))
        artifact_hashes = {a.relative_path: a.sha256 for a in snapshot.artifacts}
        simulation = native.find('simulation')
        mesh_hashes = {key: artifact_hashes[simulation.attrib[key]]
                       for key in ('modelName', 'tetrameshFileName')}
        inputhash = digest(canonical({'config': digest(ET.tostring(normalized)), 'geometry': geo, 'materials': mat, 'sources': src, 'mesh': mesh_hashes, 'executable': snapshot.executable_sha256, 'runtime': snapshot.runtime_identity}))
        artifacts = [self.asset(snapshot.directory / a.relative_path, 'engine_input') for a in snapshot.artifacts]
        capture = {'scenarioName': ensure_study(self,did).scenarios[did]['name'], 'runId': snapshot.run_id, 'context': self.context(did), 'inputHash': inputhash, 'geometryHash': geo, 'materialsHash': mat, 'sourcesHash': src, 'request': copy.deepcopy(request), 'bandAxis': self.axis([int(x.removeprefix('band-')) for x in request['requestedBandIds']]), 'effectiveMethods': effective, 'executableHash': snapshot.executable_sha256, 'runtimeIdentity': snapshot.runtime_identity, 'artifacts': artifacts, 'provenance': self.provenance(hashes=[snapshot.executable_sha256], notes=['Actual local SPPS run; fresh TetGen mesh; native Pa² bin contributions with 20 µPa reference. No pressure waveform inferred.'])}
        dto = {'jobId': snapshot.run_id, 'runId': snapshot.run_id, 'state': 'queued', 'sequence': 0, 'capture': capture, 'progress': None, 'message': 'Queued for native SPPS', 'datasetIds': [], 'failureCode': None, 'parentJobId': None}
        validate(dto, 'Job')
        meta = {'dto': dto, 'directory': snapshot.directory, 'snapshot': snapshot, 'method': m, 'receiverMap': native_map['point_receivers'], 'receivers': {e.ref.entity_id: tuple((e.properties['position.' + a].value for a in ['x', 'y', 'z'])) for e in frozen.entities(EntityKind.POINT_RECEIVER) if e.ref.entity_id in selected_receivers}}
        self.jobs[snapshot.run_id] = meta
        self._persist_job(meta)
        self.supervisor.submit(snapshot, stages)
        ensure_study(self,did).run_version+=1
        self.emit('job.changed', dto)
        return copy.deepcopy(dto)

    def job(self, jid):
        j = self.jobs[jid]
        dto = j['dto']
        if j.get('imported'):
            return copy.deepcopy(dto)
        state = self.supervisor.state(jid).value
        old_progress=dto['progress']
        dto['progress']=1. if state=='succeeded' else native_progress(j['directory'],old_progress)
        if j['method'].get('methodId')in('coherent_direct','coherent_early')and state!='succeeded':
            try:dto['progress']=min(.9999,max(old_progress or 0,float(json.loads((j['directory']/'direct-progress.json').read_text())['fraction'])))
            except (OSError,ValueError,KeyError):pass
        events = self.supervisor.drain_events()
        for event in events:
            if event.run_id in self.jobs:
                self.jobs[event.run_id]['dto']['message'] = event.message
        if j.get('reader_failed'):
            state = 'failed'
        if state == 'succeeded' and (not dto['datasetIds']):
            try:
                verify_snapshot(j['snapshot'])
                self.read_results(j)
                dto['datasetIds'] = j['readyIds']
                if any(self.datasets[i]['descriptor']['kind']=='unavailable' for i in dto['datasetIds']):
                    dto['message']='Classical theory complete. Open Result catalog for original tables and direct/Sabine/Eyring maps.' if j['method'].get('methodId')=='ctr' else 'Native process complete; some captured datasets are unavailable. Inspect result diagnostics.'
            except (ValidationError, ProtocolError, OSError, ValueError) as error:
                dto['progress']=native_progress(j['directory'],old_progress)
                state = 'failed'
                j['reader_failed'] = True
                dto['message'] = 'Result adoption failed: ' + str(error)
                dto['failureCode'] = 'reader_invalid'
        if state=='interrupted' and not dto['datasetIds'] and (j['directory']/'outputs.json').is_file():
            evidence=json.loads((j['directory']/'outputs.json').read_text())
            if evidence.get('completion_evidence')=='unverified_native_exit':
                try:
                    verify_snapshot(j['snapshot']);j['restoring']=True;self.read_results(j)
                    dto['datasetIds']=j['readyIds'];dto['failureCode']='exit_status_unverified'
                    dto['capture']['provenance']['origin']='imported'
                    dto['capture']['provenance']['notes'].append('All requested output files validated after controller loss; native exit status unavailable. Recovered data, not a confirmed successful execution.')
                    dto['message']='Recovered output files are available. Original process exit status could not be verified.'
                except (ValidationError,ProtocolError,OSError,ValueError) as error:
                    dto['message']='Recovered outputs could not be validated: '+str(error)
        if state=='succeeded' and dto['state']!='succeeded' and not j.get('imported') and not j.get('restoring'):
            did=self.document_for_capture(dto['capture'],captured=True)
            if did:
                from .native_extensions import hook
                hook(self,did,'after_run',j)
        if state != dto['state'] or old_progress!=dto['progress']:
            if state!=dto['state'] and state in ('succeeded','failed','cancelled','interrupted'):
                for study in set(self.document_studies.values()):
                    if self.documents[study.active].project_id==dto['capture']['context']['projectId']:study.run_version+=1
            dto['state'] = state
            dto['sequence'] += 1
            if state in ['failed', 'interrupted']:
                dto['failureCode'] = dto['failureCode'] or 'native_process_failed'
            if state!='succeeded' and dto['progress'] is not None:dto['progress']=min(dto['progress'],.9999)
            self.emit('job.changed', copy.deepcopy(dto))
            self._persist_job(j)
        return copy.deepcopy(dto)

    def ensure_results(self, job):
        """Decode one archived run atomically when its data is requested."""
        with self.lock:
            if not job.get('results_pending'):
                return
            if job.get('results_loading'):
                raise ProtocolError('Captured results are already loading', code='conflict')
            job['results_loading'] = True
            try:
                self.read_results(job)
                job['dto']['datasetIds'] = job['readyIds']
                job['results_pending'] = False
            finally:
                job.pop('results_loading', None)

    def read_results(self, j):
        # Multi-component readers publish atomically. A later corrupt path or
        # map must not leave earlier components queryable as a partial success.
        try:
            self._read_results(j)
        except Exception:
            for identity, entry in list(self.datasets.items()):
                if entry['descriptor']['runId']==j['dto']['runId']:
                    self.datasets.pop(identity,None)
            j.pop('readyIds',None)
            raise

    def _read_results(self, j):
        directory = j['directory']
        if j['method'].get('methodId')in('coherent_direct','coherent_early'):
            from .native_direct import read_results
            read_results(self,j);return
        if j['method'].get('methodId')=='ctr':
            from .native_classical import read_results
            read_results(self,j);return
        config = ET.parse(directory / 'config.xml').getroot()
        sim = config.find('simulation')
        dt = float(sim.attrib['pasdetemps'])
        ids = []
        records = []
        output = json.loads((directory / 'outputs.json').read_text())
        checks = {r['relative_path']: r['sha256'] for r in output['artifacts']}
        for receiver in (config.findall('recepteursp/recepteur_ponctuel') if 'receiver_echograms' in j['method']['outputIds'] else []):
            path = directory / sim.attrib.get('receiversp_directory', 'Punctual receivers') / receiver.attrib['name'] / sim.attrib.get('receiversp_filename', 'Sound level.recp')
            relative = path.relative_to(directory).as_posix()
            if digest(path.read_bytes()) != checks.get(relative):
                raise ProtocolError('Native output integrity mismatch')
            rid = j['receiverMap'][receiver.attrib['id']]
            raw = read_gabe(path, j['dto']['runId'], receiver_id=rid, position=j['receivers'][rid])
            bands = []
            columns = []
            for col in raw.columns[1:]:
                match = re.fullmatch('(\\d+) Hz', col.label)
                if match:
                    bands.append(int(match[1]))
                    columns.append(list(col.values))
            if not columns or len({len(c) for c in columns}) != 1:
                raise ProtocolError('Native energy columns are missing or inconsistent')
            rows = [list(r) for r in zip(*columns)]
            n = len(rows)
            flat = [0.0 if v is None else v for row in rows for v in row]
            valid = [0 if v is None else 1 for row in rows for v in row]
            if any((v < 0 or not math.isfinite(v) for v in flat)):
                raise ProtocolError('Native receiver energy is invalid')
            did = 'dataset-' + digest((j['dto']['runId'] + relative + checks[relative]).encode())
            capture = j['dto']['capture']
            t = self.buffer(struct.pack('<' + 'd' * n, *(i * dt for i in range(n))), 'float64', [n])
            values = self.buffer(struct.pack('<' + 'd' * len(flat), *flat), 'float64', [n, len(bands)])
            mask = self.buffer(bytes(valid), 'uint8', [n, len(bands)])
            q = {'spectralAggregation':'energy_sum', 'quantityId': 'native.spps.receiver_direct_energy' if sim.get('direct_calc')=='1' else 'native.spps.receiver_energy', 'unit': 'Pa²', 'referenceValue': (20e-6)**2, 'referenceUnit': 'Pa²', 'weighting': 'Z', 'normalization': 'none', 'calibration': 'declared', 'sourceBasis': 'single' if len(j['method']['sourceIds']) == 1 else 'incoherent_sum', 'channelBasis': 'monaural'}
            descriptor = {'datasetId': did, 'runId': capture['runId'], 'inputHash': capture['inputHash'], 'geometryHash': capture['geometryHash'], 'receiverId': rid, 'receiverLabel':receiver.attrib['name'], 'receiverDomain': 'point', 'frameId': 'native-world', 'positionM': list(j['receivers'][rid]), 'quantity': q, 'bandAxis': self.axis(bands), 'provenance': self.provenance('imported' if j.get('restoring') else 'native', hashes=[checks[relative]], notes=['Native .recp values, unchanged. Time labels are bin starts i × captured pasdetemps; not individual reflection arrivals. SPPS native energy_sum × rho*c/receiverVolume; Pa² bin contributions, not a pressure waveform.']), 'status': 'ready', 'kind': 'energy_time', 'timeAxis': {'kind': 'time', 'unit': 's', 'origin': 'emission', 'values': t}, 'values': values, 'validity': mask}
            validate(descriptor, 'Dataset')
            record={'descriptor': descriptor, 'rows': rows, 'times': [i * dt for i in range(n)], 'source': path, 'step':dt, 'mode':'Energetic' if sim.get('computation_method')=='1' else 'Random'}
            advanced=path.parent/sim.get('receiversp_filename_adv','Advanced sound level.gap')
            if advanced.is_file():
                relative_advanced=advanced.relative_to(directory).as_posix()
                if digest(advanced.read_bytes())!=checks.get(relative_advanced):raise ProtocolError('Advanced response checksum mismatch')
                from .native_advanced_parameters import read
                record['advanced']=read(advanced)
            records.append((did,record))
        if 'surface_levels' in j['method']['outputIds']:records.extend(self.read_surface_results(j,config,checks))
        for did, record in records:
            self.datasets[did] = record
            ids.append(did)
        j['readyIds'] = ids

    def read_surface_results(self,j,config,checks):
        directory=j['directory'];maps=json.loads((directory/'entity-map.json').read_text()).get('surface_receivers',{})
        if not maps:return []
        sim=config.find('simulation');groups={};context=None
        # Captured native mesh, never live document geometry, supplies the 3D context.
        from .execution import _read_core_mesh
        g=_read_core_mesh((directory/sim.attrib['modelName']).read_bytes())
        context={'geometryHash':j['dto']['capture']['geometryHash'],'frameId':'native-world','unit':'m','axes':'right_handed_z_up','positions':self.buffer(struct.pack('<'+'d'*len(g.vertices)*3,*(x for p in g.vertices for x in p)),'float64',[len(g.vertices),3]),'triangles':self.buffer(struct.pack('<'+'I'*len(g.triangles)*3,*(x for t in g.triangles for x in t)),'uint32',[len(g.triangles),3]),'surfaces':[]}
        active={int(b['nominalHz']) for b in j['dto']['capture']['bandAxis']['bands']}
        for relative,sha in checks.items():
            path=directory/relative
            if path.suffix!='.csbin':continue
            match=next((int(x[:-3]) for x in path.parts if re.fullmatch(r'\d+ Hz',x)),None)
            if match not in active:continue
            if digest(path.read_bytes())!=sha:raise ProtocolError('Native surface output integrity mismatch')
            data=read_csbin(path,j['dto']['runId'])
            for f in data.faces:
                if f.receiver_id not in maps:raise ProtocolError('Unresolved captured surface receiver')
                key=f.receiver_id
                record=groups.setdefault(key,{'bands':{},'geometry':{},'hashes':[]})
                record['hashes'].append(sha)
                band=record['bands'].setdefault(match,[])
                # Native cut receivers use two triangles per calculated grid cell.
                points=tuple(data.nodes[i] for i in f.vertices)
                samples=dict(f.records)
                invalid=any(v is None or v<0 for v in samples.values())
                scale=(20e-6)**2/1e-12 if sim.get('surf_receiv_method')=='1' else 1
                band.append((points,None if invalid else sum(samples.values())*scale))
        records=[]
        from .mapping_polygon import clip_native_triangles
        areas={a.get('id'):a for a in config.findall('workbench_mapping/area')}
        polygons={key:json.loads(a.get('polygon')) for key,a in areas.items()}
        for native_id,record in groups.items():
            bands=sorted(record['bands']);first=record['bands'][bands[0]]
            if not first:continue
            def area(triangle):
                a,b,c=triangle;u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
                return sum(x*x for x in (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]))
            from .native_surface_validation import cut_grid_error
            captured_receiver=next((n for n in config.findall('recepteurss/*') if n.get('id')==native_id),None)
            polygon_aware=captured_receiver is not None and captured_receiver.get('estimator')=='spps-polygon-area-v1'
            grid_error=None if polygon_aware else cut_grid_error(captured_receiver,[tri for tri,value in first])
            if not polygon_aware and (any(area(tri)<1e-20 for tri,value in first) or grid_error):
                did='dataset-'+digest((j['dto']['runId']+'invalid-surface'+native_id).encode())
                descriptor={'kind':'unavailable','datasetId':did,'runId':j['dto']['runId'],'reason':grid_error or 'Captured surface geometry contains degenerate triangles (legacy LP64 export). Original output is preserved; rerun with the corrected engine.','provenance':self.provenance('imported' if j.get('restoring') else 'native',hashes=sorted(set(record['hashes'])))}
                records.append((did,{'descriptor':descriptor,'rows':[]}));continue
            if any([p for p,v in record['bands'][b]]!=[p for p,v in first] for b in bands):raise ProtocolError('Surface sampling changed between captured bands')
            if native_id in polygons and not polygon_aware:
                pieces=clip_native_triangles([tri for tri,v in first],polygons[native_id],json.loads(areas[native_id].get('holes','[]')))
                if not pieces:raise ProtocolError('Captured receiving polygon has no native grid coverage')
                for band in bands:record['bands'][band]=[(tri,record['bands'][band][source][1]) for source,tri in pieces]
                first=record['bands'][bands[0]]
            positions=[p for tri,v in first for p in tri];triangles=[(3*i,3*i+1,3*i+2) for i in range(len(first))]
            measurement=None;owners=None;samples=None
            if polygon_aware:
                from .polygon_sampling import decode_result
                samples,owners,source_faces,measurement,drawing=decode_result(captured_receiver,areas.get(native_id),[tri for tri,v in first],[[v for tri,v in record['bands'][b]]for b in bands])
                positions=[p for tri in drawing for p in tri];triangles=[(3*i,3*i+1,3*i+2)for i in range(len(drawing))]
            geometry={'positions':self.buffer(struct.pack('<'+'d'*len(positions)*3,*(v for p in positions for v in p)),'float64',[len(positions),3]),'triangles':self.buffer(struct.pack('<'+'I'*len(triangles)*3,*(v for t in triangles for v in t)),'uint32',[len(triangles),3])}
            if polygon_aware:geometry['sampleIndices']=self.buffer(struct.pack('<'+'I'*len(owners),*owners),'uint32',[len(owners)])
            indices=source_faces if polygon_aware else range(len(first))
            rows=[[record['bands'][b][i][1] for b in bands] for i in indices];flat=[0. if v is None else v for row in rows for v in row];validity=[0 if v is None else 1 for row in rows for v in row];cap=j['dto']['capture'];did='dataset-'+digest((cap['runId']+'surface'+native_id+(':receiving-polygon-v2' if native_id in polygons else '')).encode());pressure=sim.get('surf_receiv_method')=='1'
            q={'spectralAggregation':'energy_sum','quantityId':('native.spps.direct_pressure' if pressure else 'native.spps.direct_intensity') if sim.get('direct_calc')=='1' else ('native.spps.surface_pressure' if pressure else 'native.spps.surface_intensity'),'unit':'Pa²' if pressure else 'W/m²','referenceValue':(20e-6)**2 if pressure else 1e-12,'referenceUnit':'Pa²' if pressure else 'W/m²','weighting':'Z','normalization':'none','calibration':'declared','sourceBasis':'single' if len(j['method']['sourceIds'])==1 else 'incoherent_sum','channelBasis':'monaural'}
            descriptor={'datasetId':did,'runId':cap['runId'],'inputHash':cap['inputHash'],'geometryHash':cap['geometryHash'],'receiverId':maps[native_id],'receiverDomain':'surface_samples','frameId':'native-world','positionM':None,'quantity':q,'bandAxis':self.axis(bands),'provenance':self.provenance('imported' if j.get('restoring') else 'native',hashes=sorted(set(record['hashes'])),notes=[('Frozen retained-cell geometry and area-normalized native values; no spatial interpolation or invented measurements.' if polygon_aware else 'Actual captured native receiver triangles. Window-summed native surface values; no spatial interpolation or invented edge cells.')]+(['Clipping policy planar-native-cell-v2. Native cover-grid triangles clipped to the frozen receiving polygon. Each clipped piece retains its parent cell level; subcell energy uniformity is a sampling approximation.'] if native_id in polygons and not polygon_aware else [])),'status':'ready','kind':'scalar_band','sampleIds':['native-face-'+str(source)+':piece-'+str(i) for i,(source,tri) in enumerate(pieces)] if native_id in polygons and not polygon_aware else ['cell-'+str(i) for i in range(len(first))],'sampleGeometry':geometry,'contextGeometry':context,'values':self.buffer(struct.pack('<'+'d'*len(flat),*flat),'float64',[len(rows),len(bands)]),'validity':self.buffer(bytes(validity),'uint8',[len(rows),len(bands)])}
            if polygon_aware:
                descriptor['sampleIds']=samples;descriptor['sampling']=measurement
                descriptor['provenance']['notes'].append('Estimator spps-polygon-area-v1; actual retained-cell area normalization. One measurement per cell, including disconnected fragments; sampleIndices maps display triangles to measurements. Segment ownership (0,1]; no receiver-induced propagation or random draws.')
                descriptor['provenance']['notes'].append('Drawing geometry is reconstructed at float64 precision from the frozen cell definition after validating native CSBIN coordinates. Float32 drawing slivers do not erase physical measurements. Values are retained without spatial interpolation.')
            receiver=next((a for a in config.findall('recepteurss/*') if a.get('id')==native_id),None)
            if receiver is not None:descriptor['receiverLabel']=receiver.get('name','Mapping surface')
            if native_id in areas:descriptor['receiverGroupPath']=areas[native_id].get('group','')
            validate(descriptor,'Dataset');records.append((did,{'descriptor':descriptor,'rows':rows,'source':None}))
        return records

    def save_copy(self, did, token, format="legacy_proj", name=None, *, overwrite=False, commit=True):
        from .authoring import label
        display_name=label(name) if name else None
        if not re.fullmatch('[A-Za-z0-9_-]{1,80}', token):
            raise ProtocolError('Invalid managed destination token')
        doc = self.documents[did]
        if format not in ('isimpa','legacy_proj'):raise ProtocolError('Unsupported project format')
        if format=='legacy_proj':
            from .legacy_export import compatibility
            report=compatibility(doc)
            if not report['compatible']:raise ProtocolError('Legacy export is incompatible: '+'; '.join(report['blockers']),code='unavailable')
        extension='.isimpa' if format=='isimpa' else '.proj'
        destination = self.storage / 'exports' / (token + extension)
        destination.parent.mkdir(exist_ok=True)
        if destination.exists() and not overwrite:
            raise ProtocolError('Save destination already exists; choose a fresh token', code='conflict')
        from .native_study import bundle,ensure
        study=ensure(self,did)
        members={n:(doc._infos.get(n),data) for n,data in (bundle(self,did) if format=='isimpa' else doc.archive_members()).items() if n!=doc.base_prefix+'workbench/recovery.json'}
        index = []
        for jid, j in list(self.jobs.items()):
            dto = self.job(jid)
            if dto['capture']['context']['projectId'] != doc.project_id:
                continue
            if dto['state'] not in ('succeeded','failed','cancelled','interrupted'):
                dto.update(state='interrupted',failureCode='saved_incomplete_run',datasetIds=[],message='Saved during calculation. Frozen inputs and captured logs retained; opening this file does not start a process.')
            prefix = doc.base_prefix + 'report/spps/native-web/' + jid + '/'
            for path in j['directory'].rglob('*'):
                if path.is_file() and (not path.is_symlink()):
                    name = prefix + path.relative_to(j['directory']).as_posix()
                    if name in members:
                        if members[name][1] != path.read_bytes():
                            raise ProtocolError('Native run archive collision')
                        continue
                    members[name] = (None, path.read_bytes())
            index.append({'prefix': prefix, 'dto': dto, 'method': j['method'], 'receiverMap': j['receiverMap'], 'receivers': j['receivers']})
        name = doc.base_prefix + 'workbench/native-web-runs.json'
        members[name] = (None, canonical(index))
        final = destination.with_suffix('.tmp')
        if format=='isimpa':
            from .project_format import write
            write(final,{n:v[1] for n,v in members.items()},doc.project_xml_member,doc.project_id,doc.scenario_id,doc.title,doc._original_imports,doc._container_opaque,doc._container_manifest_extra,doc._container_member_extra)
        else:
            with zipfile.ZipFile(final,'w',zipfile.ZIP_DEFLATED) as z:
                for member,(info,data) in members.items():z.writestr(info or member,data)
        with zipfile.ZipFile(final) as z:
            if z.testzip():
                raise ProtocolError('Saved archive failed CRC validation')
        reopened = ProjectDocument.open(final)
        if {e.ref for e in reopened.entities()} != {e.ref for e in doc.entities()}:
            raise ProtocolError('Saved entity identities changed')
        final.replace(destination)
        if format=='isimpa' and commit:
            # A legacy export is a compatibility copy, never the study's save
            # point. It must not clear edits or become the Discard target.
            study.saved_path=destination
            study.retained={n:v[1] for n,v in members.items() if n==doc.base_prefix+'workbench/native-web-runs.json' or n.startswith(doc.base_prefix+'report/spps/native-web/')}
            for case_did in study.scenarios:
                self.documents[case_did].saved_path=destination
                self.documents[case_did].container_format='isimpa'
            doc.saved_path = destination
            doc.container_format = 'isimpa'
            doc._recovered=False
            doc.commands.mark_clean()
            from .native_lifecycle import record_saved
            record_saved(self,doc,destination)
        display=display_name or doc.title
        if not display.lower().endswith(extension):display+=extension
        result={'asset': self.asset(destination, 'saved_copy', display), 'capturedContext': self.context(did), 'dirty': doc.dirty}
        if not commit:
            # Native transactional saves retain these already-validated bytes;
            # never parse a large just-written study again to obtain them.
            result['_retained']={n:v[1] for n,v in members.items() if n==doc.base_prefix+'workbench/native-web-runs.json' or n.startswith(doc.base_prefix+'report/spps/native-web/')}
        return result

    def restore_runs(self, doc):
        name = doc.base_prefix + 'workbench/native-web-runs.json'
        members = doc.archive_members()
        if name not in members:
            return
        index = json.loads(members[name])
        if not isinstance(index, list) or len(index) > 100:
            raise ProtocolError('Invalid saved run index')
        for item in index:
            dto = item['dto']
            validate(dto, 'Job')
            dto['capture']['provenance'] = self.provenance('imported', hashes=dto['capture']['provenance']['artifactHashes'], notes=['Imported archived native evidence; not executed in this service session.'])
            jid = dto['jobId']
            prefix = item['prefix']
            parts = PurePosixPath(prefix)
            if dto['state'] not in ('succeeded','failed','cancelled','interrupted') or dto['capture']['context']['projectId'] != doc.project_id or jid != dto['runId']:
                raise ProtocolError('Saved run does not belong to this native project')
            if parts.is_absolute() or '..' in parts.parts or (not prefix.startswith(doc.base_prefix + 'report/spps/native-web/')):
                raise ProtocolError('Unsafe saved run prefix')
            if jid in self.jobs:
                existing=self.jobs[jid]['dto']['capture']
                if any(existing[k]!=dto['capture'][k] for k in ('inputHash','geometryHash','materialsHash','sourcesHash','executableHash')):raise ProtocolError('Archived run identity collides with different captured inputs')
                continue
            directory = self.storage / 'restored' / identity() / jid
            directory.mkdir(parents=True)
            for name, data in members.items():
                if name.startswith(prefix):
                    rel = PurePosixPath(name[len(prefix):])
                    if rel.is_absolute() or '..' in rel.parts:
                        raise ProtocolError('Unsafe saved run member')
                    target = directory.joinpath(*rel.parts)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
            j = {'dto': dto, 'directory': directory, 'method': item['method'], 'receiverMap': item['receiverMap'], 'receivers': item['receivers'], 'imported': True, 'restoring': True}
            if dto['state']=='succeeded' or dto.get('failureCode')=='exit_status_unverified' and dto.get('datasetIds'):
                from .native_dataset_store import verify_retained_outputs
                verify_retained_outputs(directory)
                if dto['datasetIds']:
                    j['results_pending'] = True
                else:
                    self.read_results(j)
                    dto['datasetIds'] = j['readyIds']
            else:j['readyIds']=[];dto['datasetIds']=[]
            self.jobs[jid] = j
