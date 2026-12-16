"""Native project lifecycle and authoring command bindings."""
from pathlib import Path
import json,hashlib,time
from .contracts import ValidationError
from .wire_contract import ProtocolError
from .authoring import new_project,create_entities,duplicate_entities,delete_entities,install_geometry,box_polygons
from .authoring_import import source_layout,import_sources,attach_balloon,attach_spectrum
from .geometry_intake import preview_geometry,apply_geometry
from .legacy_export import compatibility

READ_ONLY={'project.list','project.recovery_list','project.legacy_check','geometry.preview','source.preview','project.originals'}
MUTATIONS={'project.new','project.activate','project.recover','geometry.import','geometry.box','entity.create','entity.duplicate','entity.delete','source.import','source.balloon_import','project.save','project.discard','source.spectrum_import'}
OPS=READ_ONLY|MUTATIONS

def register(service,doc,origin):
 from .native_service import identity
 did=identity();service.documents[did]=doc;service.revisions[did]=0;service.selection_revision[did]=0;service.origins[did]=origin;service.active_document_id=did
 service.restore_runs(doc);return service.snapshot(did)

def list_projects(service):
 result=[];seen=set()
 ordered=list(reversed(list(service.documents.items())))
 ordered.sort(key=lambda item:item[0]!=service.active_document_id)
 for did,doc in ordered:
  if doc.project_id in seen:continue
  result.append({'documentId':did,'projectId':doc.project_id,'name':doc.title,'dirty':doc.dirty,'asset':service.origins[did]});seen.add(doc.project_id)
 path=service.storage/'projects-index.json'
 try:records=json.loads(path.read_text())
 except (ValueError,OSError):records=[]
 for r in reversed(records):
  if r['projectId'] in seen:continue
  file=service.storage/'exports'/r['filename']
  if file.exists():result.append({'projectId':r['projectId'],'name':r['name'],'dirty':False,'asset':service.asset(file,'saved_copy',r['name']+'.isimpa')});seen.add(r['projectId'])
 return result

def record_saved(service,doc,path):
 index=service.storage/'projects-index.json'
 try:records=json.loads(index.read_text())
 except (ValueError,OSError):records=[]
 records=[r for r in records if r['projectId']!=doc.project_id];records.append({'projectId':doc.project_id,'name':doc.title,'filename':path.name,'savedAt':time.time()})
 from .checkpoints import atomic
 atomic(index,(json.dumps(records[-100:],ensure_ascii=False)+'\n').encode())

def dispatch(service,c,did,doc):
 op,args=c['op'],c['args']
 if op=='project.new':
  if args.get('geometry')=='box' and 'dimensionsM' not in args:raise ValidationError('Enter the three room dimensions')
  d=new_project(service.storage,args['name'],args.get('dimensionsM') if args.get('geometry','empty')=='box' else None);return register(service,d,service.asset(d.source_path,'project_original',d.title+'.isimpa'))
 if op=='project.list':return list_projects(service)
 if op=='project.activate':
  target=args['documentId']
  if target not in service.documents:raise ProtocolError('That session project is no longer available',code='stale_context')
  service.active_document_id=target;return service.snapshot(target)
 if op=='project.recovery_list':
  from .checkpoints import list_checkpoints
  return list_checkpoints(service.storage)
 if op=='project.recover':
  from .checkpoints import load
  d,path,name=load(service,args['checkpointId'],as_recovery=True);return register(service,d,service.asset(path,'project_original',name))
 if op=='project.discard':
  from .model import ProjectDocument
  path=doc.saved_path if doc.saved_path and doc.saved_path.exists() else doc.source_path
  restored=ProjectDocument.open(path)
  if restored.project_id!=doc.project_id:raise ValidationError('The saved project identity changed; inputs were not replaced')
  if not restored._original_imports:restored._original_imports=doc._original_imports
  from .native_study import replace_session
  return replace_session(service,did,restored)
 if op=='project.originals':
  records=[];seen=set()
  def expose(name,data,role):
   digest=hashlib.sha256(data).hexdigest()
   if digest in seen:return
   seen.add(digest);filename=name.replace('\\','/').rsplit('/',1)[-1];filename=''.join(c for c in filename if ord(c)>=32) or 'original'
   path=service.storage/'original-downloads'/digest/filename;path.parent.mkdir(parents=True,exist_ok=True)
   if not path.exists():path.write_bytes(data)
   records.append(service.asset(path,role,filename))
  for original in doc._original_imports:expose(original['name'],original['data'],'project_original')
  for name,data in doc.archive_members().items():
   relative=name[len(doc.base_prefix):]
   if relative.startswith(('workbench/cad-references/','workbench/source-imports/','workbench/geometry-originals/','workbench/library-imports/','loudspeaker/')):expose(relative,data,'geometry' if relative.endswith('.dxf') else 'resource_bundle')
  return records
 if op=='project.legacy_check':return compatibility(doc)
 if op=='project.save':return service.save_copy(did,'project-'+doc.project_id,'isimpa',args.get('name') or doc.title,overwrite=True)
 if op in ('geometry.preview','geometry.import'):
  path=service.assets[args['assetId']]
  if path.suffix.lower()!='.dxf':raise ValidationError('Choose an ASCII DXF')
  data=path.read_bytes()
  if op=='geometry.preview':
   layout,report=preview_geometry(doc,data,args['units'])
   import struct
   from .authoring import write_mesh
   from .legacy_geometry import read_scene_mesh
   from .native_service import digest,canonical
   mesh,_=write_mesh([{**a,'name':a['layer']+' · '+a['handle']} for a in layout['boundaries']]);g=read_scene_mesh(mesh);vertices=g.vertices;triangles=[f.vertices for f in g.faces]
   report['previewGeometry']={'geometryHash':digest(canonical({'vertices':vertices,'triangles':triangles})),'frameId':'native-world','unit':'m','axes':'right_handed_z_up','positions':service.buffer(struct.pack('<'+'d'*len(vertices)*3,*(v for p in vertices for v in p)),'float64',[len(vertices),3]),'triangles':service.buffer(struct.pack('<'+'I'*len(triangles)*3,*(v for t in triangles for v in t)),'uint32',[len(triangles),3]),'surfaces':[]}
   return report
  if hashlib.sha256(data).hexdigest()!=args['sourceSha256']:raise ProtocolError('Geometry reference changed since preview',code='conflict')
  apply_geometry(doc,data,args['units'])
 elif op=='geometry.box':install_geometry(doc,box_polygons(args['dimensionsM']))
 elif op=='entity.create':create_entities(doc,args['kind'],args['objects'])
 elif op=='entity.duplicate':duplicate_entities(doc,[r['entityId'] for r in args['entities']],args['offsetM'])
 elif op=='entity.delete':delete_entities(doc,[r['entityId'] for r in args['entities']])
 elif op in ('source.preview','source.import'):
  path=service.assets[args['assetId']]
  if path.suffix.lower()!='.csv':raise ValidationError('Choose a CSV source layout')
  data=path.read_bytes()
  if op=='source.preview':
   specs=source_layout(data,args['units']);existing={e.label.casefold() for e in doc.entities() if e.ref.kind.value=='source'};names=[r['name'].casefold() for r in specs];warnings=['Duplicate source name: '+r['name'] for r in specs if r['name'].casefold() in existing or names.count(r['name'].casefold())>1]
   return {'sources':specs,'warnings':warnings}
  import_sources(doc,data,args['units'],path.name)
 elif op=='source.spectrum_import':
  path=service.assets[args['assetId']]
  if path.suffix.lower()!='.csv':raise ValidationError('Choose a sound power spectrum CSV')
  attach_spectrum(doc,args['entity']['entityId'],path.read_bytes(),path.stem)
 elif op=='source.balloon_import':
  path=service.assets[args['assetId']]
  if path.suffix.lower() not in ('.txt','.xhn'):raise ValidationError('Choose a native XHN text balloon')
  attach_balloon(doc,args['entity']['entityId'],path.read_bytes(),path.stem)
 else:raise ProtocolError('Unknown authoring command')
 service.revisions[did]+=1;service.selection_revision[did]+=1
 return service.snapshot(did)
