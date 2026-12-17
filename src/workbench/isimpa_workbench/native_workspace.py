"""Native specialist workflows sharing the document command/history authority."""
from pathlib import Path
from collections import defaultdict,Counter
import copy,csv,hashlib,io,json,math,os,re,struct,subprocess,sys,tempfile,time,uuid,xml.etree.ElementTree as ET
from .contracts import ValidationError,EditCommand,EntityKind
from .model import NS
from .authoring import allocator,register,unregister,additions,template,label,group_name,set_position,point
from .native_edit import update_entity,clone_material,editable_keys
from .native_geometry_tools import decode,records,flattened,match,replace_geometry,export_geometry,geometry_diagnostics
from .results import read_gabe,read_csbin
WB='{'+NS+'}'

def intake(data,format,args):
 from .geometry_bundle import intake as read
 return read(data,format,args.get('units','m'),member=args.get('name') or None,up=args.get('upAxis','z'),origin=args.get('originM',[0,0,0]),reverse=args.get('reverseWinding',False))

def report(title,columns=(),rows=(),notices=(),asset=None,geometry=None):
 return {'title':title,'columns':list(columns),'rows':[{'id':str(i),'label':str(label),'kind':str(kind),'values':list(values)} for i,label,kind,values in rows],'notices':list(notices),'asset':asset,'geometry':geometry}

def retained(doc,name,default):
 try:data=doc.working_member('workbench/settings/'+name+'.json')
 except KeyError:return default
 return json.loads(data) if data else default

def store(doc,name,value,title='Store study settings'):
 if name not in ('groups','views','selection-sets','preferences','catalog','parameter-studies','tools','space-names','boundary-roles','postprocessing','plots','surface-derivations','standalone-mesh','registered-tools','group-colors','coherent-direct','direct-view','coherent-early','early-view','preferred-result'):raise ValidationError('Unknown settings area')
 if name=='groups':
  from .authoring import group_name
  if not isinstance(value,list):raise ValidationError('Groups must be a list')
  for item in value:
   if isinstance(item,str):group_name(item)
   elif isinstance(item,dict) and set(item)=={'path','kind'} and item['kind'] in ('surface','source','point_receiver','surface_receiver','fitting_zone','volume'):group_name(item['path'])
   else:raise ValidationError('Use a group path and supported object type')
 key=doc.base_prefix+'workbench/settings/'+name+'.json';old=doc._extension_assets.get(key);new=(json.dumps(value,ensure_ascii=False,allow_nan=False)+'\n').encode()
 preferred=doc.base_prefix+'workbench/settings/preferred-result.json';prior_preferred=doc._extension_assets.get(preferred);change_preferred=name in('direct-view','early-view')and isinstance(value,dict)and'datasetId'in value
 def apply():
  doc._extension_assets[key]=new
  if change_preferred:doc._extension_assets[preferred]=json.dumps(value['datasetId']).encode()
 def undo():
  if change_preferred:
   if prior_preferred is None:doc._extension_assets.pop(preferred,None)
   else:doc._extension_assets[preferred]=prior_preferred
  if old is None:doc._extension_assets.pop(key,None)
  else:doc._extension_assets[key]=old
 doc.commands.execute(EditCommand(title,apply,undo))

def catalog(service,doc):
 entries={}
 for name,data in doc.archive_members().items():
  if name.startswith(doc.base_prefix+'report/') and not name.endswith('/'):
   entries[hashlib.sha256(name.encode()).hexdigest()] = (name,data)
 for jid,j in service.jobs.items():
  if j['dto']['capture']['context']['projectId']!=doc.project_id:continue
  for path in j['directory'].rglob('*'):
   if path.is_file() and not path.is_symlink() and path.suffix.lower() in ('.gabe','.recp','.recps','.gap','.csbin','.rpi','.pbin','.cbin','.xml','.log'):
    name='Native runs/'+jid+'/'+path.relative_to(j['directory']).as_posix();entries[hashlib.sha256(name.encode()).hexdigest()]=(name,path.read_bytes())
 return entries

def asset_bytes(service,data,name,role='saved_copy'):
 sha=hashlib.sha256(data).hexdigest();path=service.storage/'workspace-assets'/sha/Path(name).name;path.parent.mkdir(parents=True,exist_ok=True)
 if not path.exists():path.write_bytes(data)
 return service.asset(path,role,name)

def text_report(title,asset,notices=()):
 # Text belongs on the byte-verified asset channel, not the bounded Scalar wire
 # variant. In particular a minified XML line can be much longer than 4096.
 return report(title,['Text'],notices=[*notices,'The complete retained text is loaded from the original asset; line length does not alter its contents.'],asset=asset)

def result_report(service,doc,key,export=False,time_s=None,time_mode='cumulative'):
 entries=catalog(service,doc)
 if key not in entries:raise ValidationError('The retained result is no longer available; refresh the catalog')
 name,data=entries[key];suffix=Path(name).suffix.lower();a=asset_bytes(service,data,Path(name).name,'native_result' if False else 'saved_copy');path=service.assets[a['assetId']]
 if suffix=='.json':
  try:candidate=json.loads(data)
  except (ValueError,UnicodeError):candidate=None
  if isinstance(candidate,dict) and candidate.get('format')=='isimpa.user-table/1':
   from .native_user_tables import report as user_table
   return user_table(service,candidate,a,export)
 if export and suffix not in ('.gabe','.recp','.recps','.gap'):
  return report(name,notices=['Original retained bytes. No decoding or recomputation is required for this download.'],asset=a)
 if suffix=='.cbin':
  from .native_core_geometry import read as core_geometry
  try:decoded=core_geometry(data)
  except ValidationError as error:return report(name,notices=['Captured core geometry view unavailable: '+str(error)+'. Original bytes remain downloadable.'],asset=a)
  vertices=decoded['vertices'];faces=decoded['faces'];g={'geometryHash':hashlib.sha256(data).hexdigest(),'frameId':'native-world','unit':'m','axes':'right_handed_z_up','positions':service.buffer(struct.pack('<'+'d'*(len(vertices)*3),*(v for p in vertices for v in p)),'float64',[len(vertices),3]),'triangles':service.buffer(struct.pack('<'+'I'*(len(faces)*3),*(v for f in faces for v in f[:3])),'uint32',[len(faces),3]),'surfaces':[]}
  rows=[(str(i),str(i+1),'geometry',[decoded['groups'][f[6]] or '(unnamed native group)',*f[:6]]) for i,f in enumerate(faces[:200000])]
  return report('Captured mesh',['Native group','Vertex A','Vertex B','Vertex C','Material ID','Surface receiver ID','Fitting ID'],rows,['Retained source: '+name,f"Core BIN 1.0 · {len(vertices)} vertices · {len(faces)} triangles. Original world XYZ in metres; original winding and native assignments are preserved.",'Assignment IDs are from the captured binary. −1 means unassigned; current project objects/materials are not substituted. This is geometry, without an acoustic result quantity.']+(['Assignment preview limited to 200,000 faces; the complete captured geometry is displayed and original bytes remain downloadable.'] if len(faces)>len(rows) else []),a,g)
 if suffix=='.rpi':
  ds=read_gabe(path);meta=ds.columns[0].values;dt=float(ds.columns[1].values[0]);count,steps,stride,start=map(int,meta[:4]);rows=[]
  if count<0 or steps<0 or stride<3 or dt<=0:raise ValidationError('Invalid native vector header')
  for receiver in range(count):
   cols=[ds.columns[start+receiver*stride+j].values for j in range(3)]
   if any(len(col)<steps+1 for col in cols):raise ValidationError('Truncated native receiver vector series')
   pos=[col[0] for col in cols]
   for tick in range(min(steps,max(0,200000-len(rows)))):
    values=[col[tick+1] for col in cols];rows.append((str(len(rows)),str(receiver),'vector',[receiver,tick*dt,*pos,*values]))
  return report(name,['Receiver','Time · s','X · m','Y · m','Z · m','Native X component','Native Y component','Native Z component'],rows,['Recorded native receiver positions and vector components. The display scale is explicit; no unqualified SPL or pressure waveform is inferred.']+(['Preview limited to 200,000 vector samples; download preserves the complete original recording.'] if count*steps>200000 else []),a)
 if suffix=='.gap':
  from .native_advanced_parameters import read as advanced
  try:decoded=advanced(path)
  except ValidationError as error:return report(name,notices=['Advanced SPPS GAP view unavailable: '+str(error)+'. The original bytes remain downloadable; channel semantics are not inferred.'],asset=a)
  channels=decoded['channels'];columns=['Time · s'];series=[]
  for hz,channel in channels.items():
   for key,label in [('energy','Total energy'),('cosSquared','Lateral cos² energy'),('absoluteCos','Lateral |cos| energy')]:
    columns.append(f'{hz:g} Hz · {label} · Pa²');series.append(channel[key])
  rows=[(str(i),str(i+1),'data',[i*decoded['step'],*[values[i] for values in series]]) for i in range(min(decoded['steps'],200000))]
  notices=[f"Native SPPS advanced response: {decoded['steps']} bins · step {decoded['step']:.9g} s · duration {decoded['duration']:.9g} s. Time is the start of each recorded bin.",'Channel order follows SPPS SaveRecpAcousticParamsAdvance: total, cos² lateral, absolute-cosine lateral. Values are native mean-square-pressure energy contributions per bin, before any logarithm or time integration. Background levels and source references below are metadata, excluded from the plotted response.']
  for hz,channel in channels.items():notices.append(f"{hz:g} Hz metadata: source ρcW = {channel['sourceRhoC']:.9g} Pa²·m²; background = {channel['backgroundDb']:.9g} dB SPL (native declared spectrum).")
  if decoded['steps']>len(rows):notices.append('Preview limited to 200,000 time bins. Download the original for the complete recording.')
  if export:
   out=io.StringIO();w=csv.writer(out);w.writerow(columns)
   for i in range(decoded['steps']):w.writerow([i*decoded['step'],*[values[i] for values in series]])
   a=asset_bytes(service,out.getvalue().encode(),Path(name).stem+'.csv')
  return report(name,columns,rows,notices,a)
 if suffix in ('.gabe','.recp','.recps'):

  ds=read_gabe(path);columns=[c.label for c in ds.columns];rows=[]
  count=max((len(c.values) for c in ds.columns),default=0)
  for i in range(count):rows.append((str(i),str(i+1),'data',[c.values[i] if i<len(c.values) and type(c.values[i]) in (str,int,float,bool) else None for c in ds.columns]))
  if export:
   out=io.StringIO();w=csv.writer(out);w.writerow(columns);w.writerows(r[3] for r in rows);a=asset_bytes(service,out.getvalue().encode(),Path(name).stem+'.csv')
  return report(name,columns,rows,['Original retained table. Labels/units are retained; unsupported calibration is not inferred.'],a)
 if suffix=='.pbin':
  from .native_trajectories import particles
  values,dt,count,limited=particles(data)
  rows=[(str(i),str(v[0]),'particle',list(v)) for i,v in enumerate(values)]
  return report(name,['Particle','Time · s','X · m','Y · m','Z · m','Native energy'],rows,[f'{count} recorded particles · time step {dt:g} s. Physical positions and native energy retained.'+(' The preview is limited to 200,000 records; download preserves every original sample.' if limited else '')],a)
 if suffix=='.csbin':
  ds=read_csbin(path);verts=[];tris=[];rows=[]
  if ds.record_type==4 and time_mode=='cumulative' and time_s is not None:raise ValidationError('Signed pressure records support instantaneous display, not cumulative pressure summation')
  for i,face in enumerate(ds.faces):
   vs=[ds.nodes[v] for v in face.vertices];base=len(verts);verts.extend(vs);tris.append([base,base+1,base+2]);values=([dict(face.records).get(min(ds.time_count-1,max(0,int(time_s/ds.time_step_s))),0)] if time_s is not None and time_mode=='instant' else [v for t,v in face.records if time_s is None or t*ds.time_step_s<=time_s]);value=None if any(v is None for v in values) else sum(values) if values else 0
   rows.append((str(i),str(i+1),'surface',[face.receiver_id,value,*[sum(p[k] for p in vs)/3 for k in range(3)]]))
  g={'geometryHash':hashlib.sha256(data).hexdigest(),'frameId':'native-world','unit':'m','axes':'right_handed_z_up','positions':service.buffer(struct.pack('<'+'d'*len(verts)*3,*(v for p in verts for v in p)),'float64',[len(verts),3]),'triangles':service.buffer(struct.pack('<'+'I'*len(tris)*3,*(v for t in tris for v in t)),'uint32',[len(tris),3]),'surfaces':[]}
  value=report(name,['Receiver','Native value','X · m','Y · m','Z · m'],rows,[f'Original native triangles; time step {ds.time_step_s:g} s. '+('Full integration.' if time_s is None else f'{time_mode} display at bin start {time_s:g} s.')],a,g)
  value['timeAxis']={'count':max(1,ds.time_count),'stepS':ds.time_step_s,'energy':ds.record_type==0};value['valueUnit']={1:'dB',2:'s',3:'s',4:'Pa',5:'dB',6:'%',7:'s',8:'dB',9:'STI'}.get(ds.record_type,'native value');return value
 if suffix in ('.xml','.log','.txt','.csv','.py','.json'):
  return text_report(name,a)
 return report(name,(),(),['The original bytes are downloadable. This binary format still needs its versioned visualization adapter.'],a)

def room_report(doc,selected=None):
 from .native_room import calculate
 return calculate(doc,selected)

def query(service,args,did,doc):
 area=args['area'];ids=args.get('ids',[])
 if area=='postprocess':
  from .native_postprocess import retained_report
  return retained_report(service,doc,args)
 if area=='catalog':
  aliases=retained(doc,'catalog',{});rows=[]
  for key,(name,data) in catalog(service,doc).items():
   meta=aliases.get(key,{})
   rows.append((key,meta.get('name',Path(name).name),Path(name).suffix,[meta.get('name',Path(name).name),name,len(data),hashlib.sha256(data).hexdigest(),bool(meta.get('archived'))]))
  return report('Result catalog',['Name','Retained path','Bytes','SHA-256','Archived'],rows)
 if area in ('result','result-export') and args.get('format')=='original':
  name,data=catalog(service,doc)[args['id']];return report(name,notices=['Original retained bytes; decoding is not required.'],asset=asset_bytes(service,data,Path(name).name))
 if area in ('result','result-export'):return result_report(service,doc,args['id'],area=='result-export',args.get('timeS'),args.get('timeMode','cumulative'))
 if area=='room':
  from .native_room_cache import query as room_query
  return room_query(service,did,doc,args.get('id'),args.get('recalculate',False))
 if area=='project-overview':
  from .native_project_overview import overview
  return overview(doc,args.get('id'))
 if area=='model-checks':
  from .native_model_checks import checks
  return checks(doc)
 if area=='boundary-roles':
  from .native_air import classify
  g,shells=classify(doc)
  return report('Closed boundaries',['Role','Override','Shell volume · m³','Parent','Surfaces'],[(s['id'], next((doc.entity(g.faces[i].entity_id).label for i in sorted(s['shellFaces']) if g.faces[i].entity_id),s['id']),'closed_boundary',[s['role'],s['override'],s['shellVolume'],s['parent'],json.dumps(sorted({g.faces[i].entity_id for i in s['shellFaces'] if g.faces[i].entity_id}))]) for s in shells],['Nested closed boundaries default to solid obstacles. Choose enclosed air for a separate room or cavity. This changes air volume and future mesh preparation, not the physical faces or past results.'])
 if area=='spaces':
  from .native_room import spaces
  g,parts=spaces(doc);return report('Detected enclosed spaces',['Name','Air volume · m³','Boundary · m²'],[(s['id'],s['name'],'space',[s['name'],s['volume'],s['area']]) for s in parts],['Spaces are enclosed air regions. Solid obstacles are excluded; their exposed boundaries remain acoustic surfaces. Volume markers do not close openings.'])
 if area=='geometry':
  rs=records(doc);diag=geometry_diagnostics(flattened(rs)) if rs else {};rows=[(r['entityId'],r['name'],'surface',[r['name'],r['layer'],len(r['trianglesM']),r['handle']]) for r in rs]
  return report('Geometry',['Name','Group','Triangles','CAD identity'],rows,[json.dumps(diag)])
 if area=='geometry-preview':
  asset=service.assets[args['assetId']];data=asset.read_bytes();rs=intake(data,args.get('format',asset.suffix),args)
  from .geometry_revision import preview as stage_revision
  staged=stage_revision(service,did,doc,rs,data,asset.name,args);answers=staged['rows'];sha=staged['sourceSha256']
  from .native_geometry_tools import mesh_groups
  from .legacy_geometry import read_scene_mesh
  mesh,_=mesh_groups(rs);g=read_scene_mesh(mesh);vs=g.vertices;ts=[f.vertices for f in g.faces];preview={'geometryHash':hashlib.sha256(mesh).hexdigest(),'frameId':'native-world','unit':'m','axes':'right_handed_z_up','positions':service.buffer(struct.pack('<'+'d'*len(vs)*3,*(x for p in vs for x in p)),'float64',[len(vs),3]),'triangles':service.buffer(struct.pack('<'+'I'*len(ts)*3,*(x for t in ts for x in t)),'uint32',[len(ts),3]),'surfaces':[]}
  cursor=0
  for index,group in enumerate(g.groups):
   count=len(group.faces)
   preview['surfaces'].append({'entity':{'projectId':doc.project_id,'scenarioId':doc.scenario_id,'entityId':staged['previewId']+'-'+str(index),'kind':'surface'},'firstTriangle':cursor,'triangleCount':count})
   cursor+=count
  matched={eid for a in answers for eid in a['previousIds']};removed=[e.label for e in doc.entities(EntityKind.SURFACE) if e.ref.entity_id not in matched]
  value=report('Geometry revision preview',['Status','Layer','Source identity','Previous IDs','Candidates'],[(str(i),r['name'],'surface',[a['status'],r.get('layer',''),r.get('handle',''),json.dumps(a['previousIds']),json.dumps(a['candidates'])]) for i,(r,a) in enumerate(zip(rs,answers))],['Source SHA-256: '+sha,*['Skipped drawing entities · '+str(count)+' '+kind for kind,count in rs[0].get('intakeNotes',{}).items()],'Dimensions: '+' × '.join(f'{max(p[k] for p in vs)-min(p[k] for p in vs):.6g}' for k in range(3))+' m. Bounds: '+str([min(p[k] for p in vs) for k in range(3)])+' to '+str([max(p[k] for p in vs) for k in range(3)])],geometry=preview)
  value['geometryRevision']=staged
  return value
 if area=='geometry-export':
  fmt=args.get('format','ply');return report('Export scene',notices=['Geometry exports are not complete studies. Use .isimpa to preserve acoustic libraries, actors, independent region definitions, scenarios and runs.']+(['STL/NFF/ASC do not preserve project grouping or acoustic material recipes.'] if fmt in ('stl','nff','asc') else []),asset=asset_bytes(service,export_geometry(doc,fmt,ids),'scene.'+fmt))
 if area in ('libraries','library-export'):
  from .native_library_catalog import definitions,find,levels,references,directivity_bytes
  if args.get('id'):
   material=next((e for e in doc.materials() if e.ref.entity_id==args['id']),None)
   if material:
    props=[{'key':k,'value':p.value,'label':p.spec.label} for k,p in material.properties.items() if p.value is not None and (k.startswith(('metadata.','display.')) or __import__('re').fullmatch(r'\d+\.(absorb|diffusion|loi|transmission|affaiblissement)',k))]
    item={'name':material.label,'absorption':{k.split('.')[0]:p.value for k,p in material.properties.items() if k.endswith('.absorb')},'scattering':{k.split('.')[0]:p.value for k,p in material.properties.items() if k.endswith('.diffusion')},'properties':props}
    return report(material.label,['Property','Value'],[(str(i),p['label'],'property',[p['key'],p['value']]) for i,p in enumerate(props)],['Native material fields; the original imported definition remains retained.'],asset_bytes(service,json.dumps({'format':'isimpa.materials/1','materials':[item]},ensure_ascii=False,allow_nan=False).encode(),material.label+'.json'))
   record=find(doc,args['id']);node=record['node']
   if record['kind']=='spectrum':
    rows=[(str(f),str(f)+' Hz','band',[f,v]) for f,v in sorted(levels(node).items())];out=io.StringIO();w=csv.writer(out);w.writerow(['frequency_hz','lw_db']);w.writerows(r[3] for r in rows);data=out.getvalue().encode();filename=record['name']+'.csv';columns=['Frequency · Hz','Level · dB']
   else:
    data=directivity_bytes(doc,record);filename=record['name']+'.txt';columns=['Value'];rows=[('references','Assigned objects','definition',[len(references(doc,record))])]
   return report(record['name'],columns,rows,['Application reference · copy to edit' if record['application'] else 'User definition',str(len(references(doc,record)))+' assigned object(s)'],asset_bytes(service,data,filename))
  material_uses=Counter(str(x.properties['idmat'].value) for x in doc.entities(EntityKind.SURFACE))
  rows=[(e.ref.entity_id,e.label,'material',[e.label,'material','Application' if doc._nodes[e.ref.entity_id][2]!='project' else 'User',material_uses[e.native_key]]) for e in doc.materials()]
  rows.extend((r['id'],r['name'],r['kind'],[r['name'],r['kind'],'Application' if r['application'] else 'User',len(references(doc,r))]) for r in definitions(doc))
  return report('Project libraries',['Name','Kind','Library','Assignments'],rows)
 if area=='records':
  values=retained(doc,args.get('id','views'),[]);return report(args.get('id','Views'),['Definition'],[(str(i),str(i+1),'record',[json.dumps(v,ensure_ascii=False)]) for i,v in enumerate(values if isinstance(values,list) else [values])])
 if area=='extensions':
  logs=retained(doc,'tools',[])+getattr(service,'hook_logs',[]);return report('Console & tools',['Time','Name','Output','Status'],[(str(i),v.get('name','Tool'),'tool',[v.get('time',''),v.get('name',''),v.get('output',''),v.get('status','')]) for i,v in enumerate(logs)],['Python utility execution and model changes use the same validated application commands. Toolkit-dependent legacy plugins require their own migration adapter.'])
 if area=='system':return report('Application information',['Value'],[(str(i),k,'setting',[v]) for i,(k,v) in enumerate([('Python',sys.version),('Data folder',str(service.storage)),('Engine',str(service.engine)),('Mesher',str(service.mesher)),('Protocol','isimpa.workbench/1')])])
 if area=='mesh-log':
  directory=getattr(service,'mesh_diagnostics',{}).get(doc.project_id)
  if directory is not None and (directory/'meshing.log').is_file():
   data=(directory/'meshing.log').read_bytes();return text_report('Latest meshing diagnostic',asset_bytes(service,data,'meshing.log'),['Actual local mesher output.'])
  return report('Meshing diagnostic',notices=['No standalone meshing log exists in this session. Captured calculation logs remain in Calculations.'])
 if area=='mesh':
  jobs=[j for j in service.jobs.values() if j['dto']['capture']['context']['projectId']==doc.project_id and (j['directory']/'preparation.json').is_file()]
  standalone=retained(doc,'standalone-mesh',None)
  if not jobs and not standalone:return report('Mesh inspection',notices=['Generate a real calculation to inspect its captured preparation. No mesh has been fabricated.'])
  if standalone:
   v=standalone['summary'];raw=doc.working_member(standalone['prefix']+'tetramesh.mbin');expected=standalone['sha256'];run_label='Standalone mesh · no acoustic solver launched'
  else:
   j=jobs[-1];v=json.loads((j['directory']/'preparation.json').read_text());raw=(j['directory']/'tetramesh.mbin').read_bytes();expected=next((a['sha256'] for a in j['dto']['capture']['artifacts'] if a['name']=='tetramesh.mbin'),None);run_label='Run '+j['dto']['runId']
  count,nodes=struct.unpack_from('<II',raw)
  if expected!=hashlib.sha256(raw).hexdigest():raise ValidationError('Captured mesh checksum is missing or changed')
  if len(raw)!=8+nodes*12+count*100:raise ValidationError('Unsupported native tetrahedral mesh layout')
  xyz=[struct.unpack_from('<3f',raw,8+i*12) for i in range(nodes)];faces={}
  for i in range(count):
   off=8+nodes*12+i*100
   for face in range(4):
    tri=struct.unpack_from('<3i',raw,off+20+face*20);faces[tuple(sorted(tri))]=tri
  ts=list(faces.values());geometry={'geometryHash':hashlib.sha256(raw).hexdigest(),'frameId':'native-world','unit':'m','axes':'right_handed_z_up','positions':service.buffer(struct.pack('<'+'d'*nodes*3,*(x for point in xyz for x in point)),'float64',[nodes,3]),'triangles':service.buffer(struct.pack('<'+'I'*len(ts)*3,*(x for tri in ts for x in tri)),'uint32',[len(ts),3]),'surfaces':[]}
  def summary_value(value):
   if not isinstance(value,(list,dict)):return value
   text=json.dumps(value)
   return text if len(text)<=2048 else str(len(value))+' entries · full values in exported mesh details'
  notices=[run_label+'; actual tetrahedral cells, including internal faces. The live room geometry is not replaced.']
  from .native_surface_state import validate_physical_enclosure
  try:validate_physical_enclosure(doc)
  except ValidationError as error:
   notices.append('Retained mesh for read-only inspection; it is not a complete mesh of the current open physical enclosure. '+str(error))
  return report('Captured mesh',['Value'],[(str(i),k,'mesh',[summary_value(x)]) for i,(k,x) in enumerate(v.items())],notices,asset=asset_bytes(service,json.dumps(v,indent=2).encode(),'mesh-preparation.json'),geometry=geometry)
 raise ValidationError('Unknown workspace query')

def create_region(doc,args):
 kind=EntityKind.FITTING_ZONE if args['action']=='create-fitting' else EntityKind.VOLUME;fresh=allocator(doc);parent=doc.root.find('Scene/donnees/'+('encombrements' if kind==EntityKind.FITTING_ZONE else 'volumes'));name=label(args.get('name','Fitting zone' if kind==EntityKind.FITTING_ZONE else 'Volume'))
 if any(e.label==name for e in doc.entities(kind)):raise ValidationError('Choose a unique name')
 n=copy.deepcopy(template('fitting-scene' if kind==EntityKind.FITTING_ZONE else 'volume'));n.set('name',name)
 for gr in list(n.iter('gr')):
  owner=next(p for p in n.iter() if gr in list(p));owner.remove(gr)
 pts=args.get('pointsM',[])
 if args.get('kind')=='box' and kind==EntityKind.FITTING_ZONE:
  if len(pts)!=2 or any(pts[0][i]>=pts[1][i] for i in range(3)):raise ValidationError('Use minimum and maximum corners with positive dimensions')
  for pos in list(n.findall('position')):n.remove(pos)
  n.set('eid','56')
  for key,p in zip(('ba','hc'),pts):
   pos=ET.SubElement(n,'position',name=key,eid='22',label=key,ex='1')
   for axis,value in zip('xyz',point(p)):ET.SubElement(pos,'p',name=axis,eid='25',label=axis,value=repr(value),ex='1')
 else:
  if not args.get('ids') or len(pts)!=1:raise ValidationError('Select the region boundary surfaces and provide one inside point')
  set_position(n,'volpos',pts[0]);pairs=[];g=doc.geometry()
  for f in g.faces:
   if f.entity_id in args['ids']:pairs.append((f.group_index,f.face_index))
  if not pairs:raise ValidationError('No selected boundary faces')
  gr=ET.SubElement(n,'gr',name='Boundary',eid='5',pointer='1',facesFile='workbench/regions/'+str(uuid.uuid4())+'.finfo')
  data=struct.pack('<I',len(pairs))+b''.join(struct.pack('<ii',*p) for p in pairs)
  assets={doc.base_prefix+gr.get('facesFile'):data};fresh(n);return additions(doc,[(parent,n)],assets,'Create '+name)
 fresh(n);return additions(doc,[(parent,n)],label_text='Create '+name)

def create_scene_receiver(doc,args):
 ids=args.get('ids',[]);pairs=[(f.group_index,f.face_index) for f in doc.geometry().faces if f.entity_id in ids]
 if not pairs:raise ValidationError('Select acoustic surfaces first')
 n=ET.Element('recepteurs',name=label(args.get('name','Scene receiver')),eid='12');gr=ET.SubElement(n,'gr',name='Surface',eid='5',pointer='1',facesFile='workbench/receivers/'+str(uuid.uuid4())+'.finfo');allocator(doc)(n)
 return additions(doc,[(doc.root.find('Scene/donnees/recepteurss'),n)],{doc.base_prefix+gr.get('facesFile'):struct.pack('<I',len(pairs))+b''.join(struct.pack('<ii',*p) for p in pairs)},'Create scene-bound receiver')

def apply(service,args,did,doc):
 if doc.read_only:raise ValidationError('This document is read-only')
 action=args['action'];ids=args.get('ids',[])
 if action in ('create-fitting','create-volume'):create_region(doc,args)
 elif action=='create-scene-receiver':create_scene_receiver(doc,args)
 elif action=='register-tool':
  from .native_extensions import register as register_application_tool
  register_application_tool(service,doc,args)
 elif action=='trust-tool':
  from .native_extensions import authorize
  authorize(service,doc,args)
 elif action=='execute-tool':
  from .native_extensions import execute
  tool=execute(service,doc,args);return apply(service,{'action':'run-tool','text':tool['code'],'name':tool['name']},did,doc)
 elif action=='prepare-mesh':
  from .native_mesh_only import prepare
  prepare(service,doc)
 elif action=='copy-table':
  from .native_user_tables import create
  create(service,doc,args)
 elif action=='edit-table':
  from .native_user_tables import edit
  edit(service,doc,args)
 elif action=='activate-method':
  e=doc.entity(ids[0]);n=doc.node_for(ids[0]);tag=n.tag
  if e.ref.kind!=EntityKind.METHOD or tag not in ('spps','tc'):raise ValidationError('Select a native SPPS or classical configuration')
  key=WB+'active_'+tag;doc._execute_deltas('Select calculation configuration',[(doc.root,key,doc.root.get(key),e.ref.entity_id)])
 elif action=='duplicate-method':
  n=doc.node_for(ids[0])
  if doc.entity(ids[0]).ref.kind!=EntityKind.METHOD or n.tag not in ('spps','tc'):raise ValidationError('Select a native calculation configuration')
  new=copy.deepcopy(n);new.set('name',label(args['name']));allocator(doc)(new);additions(doc,[(doc.parent_for(n),new)],label_text='Duplicate calculation configuration')
 elif action=='ensure-classical':
  from .native_classical import ensure_configuration
  ensure_configuration(service,did)
 elif action=='run-visibility':
  from .native_jobs import visibility
  if len(ids)!=1:raise ValidationError('Select one run')
  visibility(service,did,ids[0],args.get('format','archived'))
 elif action=='copy-material':clone_material(doc,ids[0],args['name'])
 elif action=='material-property':
  from .native_libraries import metadata_property
  metadata_property(doc,ids[0],args['name'],args['values'][0],{'density':'Density (kg/m³)','resistivity':'Flow resistivity (Pa·s/m²)'}.get(args['name'],args['name']))
 elif action=='new-material':
  base=next(iter(doc.materials()),None)
  if not base:raise ValidationError('The native reference material library is missing')
  clone_material(doc,base.ref.entity_id,args.get('name','New material'))
 elif action in ('rename-group','remove-group'):
  from .native_groups import change
  change(doc,args)
 elif action=='group-color':
  path=group_name(args.get('name',''));colour=args.get('format','')
  if not re.fullmatch(r'#[0-9a-fA-F]{6}',colour):raise ValidationError('Use a six-digit RGB colour')
  colours=retained(doc,'group-colors',{});colours[path]=colour.lower();store(doc,'group-colors',colours,'Change group colour')
 elif action=='bulk-properties':
  changes=json.loads(args.get('text','{}'))
  if not ids or not isinstance(changes,dict) or not changes or len(changes)>128:raise ValidationError('Select objects and supply bounded shared property changes')
  if any(not isinstance(k,str) or isinstance(v,(dict,list)) for k,v in changes.items()):raise ValidationError('Shared properties require scalar values')
  with doc.commands.transaction('Edit shared properties'):
   for eid in dict.fromkeys(ids):update_entity(doc,eid,dict(changes))
 elif action in ('rename','set-group'):
  with doc.commands.transaction('Edit names/groups'):
   for eid in ids:update_entity(doc,eid,{'name' if action=='rename' else 'group':args.get('name','')})
 elif action=='replace-material':
  target=args['name'];old=set(ids);surfaces=[e.ref.entity_id for e in doc.entities(EntityKind.SURFACE) if any(str(e.properties['idmat'].value)==doc.entity(x).native_key for x in old)];doc.assign_material(surfaces,target)
 elif action=='remove':
  from .authoring import delete_entities
  if all(doc.entity(i).ref.kind in (EntityKind.SOURCE,EntityKind.POINT_RECEIVER,EntityKind.SURFACE_RECEIVER) for i in ids):delete_entities(doc,ids)
  else:
   removals=[];selection=doc.selection.items
   for eid in ids:
    e=doc.entity(eid)
    if e.ref.kind not in (EntityKind.FITTING_ZONE,EntityKind.VOLUME,EntityKind.MATERIAL):raise ValidationError('Protected room surfaces require a reviewed geometry update')
    if e.ref.kind==EntityKind.MATERIAL and any(str(x.properties['idmat'].value)==e.native_key for x in doc.entities(EntityKind.SURFACE)):raise ValidationError('Replace the material uses before removing it')
    n=doc.node_for(eid);n=doc.parent_for(n) if e.ref.kind==EntityKind.MATERIAL else n;p=doc.parent_for(n);removals.append((p,n,list(p).index(n)))
   def run():
    doc.selection.set([])
    for p,n,i in removals:p.remove(n);unregister(doc,n)
   def undo():
    for p,n,i in removals:p.insert(i,n);register(doc,n,p)
    doc.selection.set(selection)
   doc.commands.execute(EditCommand('Remove selected objects',run,undo))
 elif action in ('geometry-import','geometry-update'):
  path=service.assets[args['assetId']];data=path.read_bytes()
  if hashlib.sha256(data).hexdigest()!=args.get('sourceSha256'):raise ValidationError('Preview the same source file before applying')
  if action=='geometry-import' and records(doc):raise ValidationError('Use Update geometry to replace an existing scene')
  from .geometry_revision import apply as apply_revision
  apply_revision(service,did,doc,args)
 elif action in ('translate','rotate'):
  from .native_transforms import transform
  transform(doc,action,ids,args.get('vectorM',[0,0,0]),args.get('angleDeg',0),args.get('axis',[0,0,1]))
 elif action in ('reverse-normals','remove-duplicates'):
  if not ids or any(doc.entity(i).ref.kind!=EntityKind.SURFACE for i in ids):raise ValidationError('Select acoustic surfaces')
  rs=records(doc);selected=set(ids)
  for r in rs:
   if r['entityId'] not in selected:continue
   if action=='reverse-normals':
    r['trianglesM']=[list(reversed(t)) for t in r['trianglesM']]
    if r.get('appearance',{}).get('uvTriangles'):r['appearance']['uvTriangles']=[list(reversed(t)) for t in r['appearance']['uvTriangles']]
   else:
    seen=set();r['trianglesM']=[t for t in r['trianglesM'] if (key:=tuple(sorted(tuple(p) for p in t))) not in seen and not seen.add(key)]
  replace_geometry(doc,rs,[{'index':i,'previousIds':[r['entityId']]} for i,r in enumerate(rs)])
 elif action in ('region-to-fitting','region-to-volume','detach-region'):
  from .native_region_tools import convert
  convert(doc,ids[0],action)
 elif action=='derive-maps':
  from .native_derived_maps import apply as derive
  derive(service,doc,args,did)
 elif action=='disable-surfaces':
  from .native_surface_state import set_enabled
  set_enabled(doc,ids,args.get('enabled',False),args.get('confirmOpen',False))
 elif action=='unlock-surfaces':
  deltas=[]
  for eid in ids:
   n=doc.node_for(eid)
   if doc.entity(eid).ref.kind!=EntityKind.SURFACE:raise ValidationError('Choose surfaces')
   deltas.append((n,WB+'geometry_editable',n.get(WB+'geometry_editable'),'1' if args.get('enabled',True) else '0'))
  doc._execute_deltas('Change surface protection',deltas)
 elif action=='source-processing':
  from .source_processing import apply as edit_processing
  edit_processing(doc,ids,args['text'])
 elif action=='calculation-scope':
  from .calculation_scope import configure
  configure(doc,json.loads(args['text']))
 elif action=='early-settings':
  from .early_geometry import save_settings
  save_settings(doc,args['text'])
 elif action=='early-view':
  from .native_early import save_view
  save_view(service,doc,args['text'])
 elif action=='direct-settings':
  from .source_processing import save_direct_settings
  save_direct_settings(doc,args['text'])
 elif action=='direct-view':
  from .native_direct import validate_view
  value=validate_view(service,doc,json.loads(args['text']));store(doc,'direct-view',value,'Save transfer inspection')
 elif action=='set-receiver-estimator':
  from .polygon_sampling import upgrade,ESTIMATOR
  upgrade(doc,ids,args.get('name',ESTIMATOR))
 elif action=='set-mapping-polygon':
  n=doc.node_for(ids[0]);from .mapping_polygon import cover_rectangle
  if doc.entity(ids[0]).ref.kind!=EntityKind.SURFACE_RECEIVER or not n.get(WB+'mapping_polygon'):raise ValidationError('Choose an authored receiving polygon')
  pts=args['pointsM'];holes=args.get('holesM',json.loads(n.get(WB+'mapping_holes','[]')))
  from .native_planar import polygon
  polygon(pts,holes);cover=cover_rectangle(pts);old=n.get(WB+'mapping_polygon');deltas=[(n,WB+'mapping_polygon',old,json.dumps(pts)),(n,WB+'mapping_holes',n.get(WB+'mapping_holes'),json.dumps(holes))]
  for name,p in zip(('verta','vertb','vertc'),cover):
   for axis,v in zip('xyz',p):node=n.find(f"position[@name='{name}']/p[@name='{axis}']");deltas.append((node,'value',node.get('value'),repr(v)))
  doc._execute_deltas('Edit receiving polygon and exclusions',deltas)
 elif action=='run-tool':
  code=args.get('text','')
  if not code.strip() or len(code)>100000:raise ValidationError('Use a Python utility below 100 KB')
  driver='''import json,sys,io,contextlib,traceback
p=json.load(sys.stdin);commands=[];output=io.StringIO();status='ok'
def set_property(entity_id,key,value):commands.append({'id':entity_id,'key':key,'value':value})
try:
 with contextlib.redirect_stdout(output),contextlib.redirect_stderr(output):exec(compile(p['code'],'<I-Simpa tool>','exec'),{'project':p['project'],'set_property':set_property,'__name__':'__main__'})
except BaseException:
 status='error';output.write(traceback.format_exc());commands=[]
print(json.dumps({'status':status,'output':output.getvalue()[-48000:],'commands':commands},allow_nan=False))
'''
  payload={'code':code,'project':service.snapshot(did)}
  root=Path(__file__).resolve().parents[3];paths=[str(root/'src/workbench'),str(root/'build/legacy/src/python_bindings')]
  process=subprocess.run([sys.executable,'-c',driver],input=json.dumps(payload),capture_output=True,text=True,timeout=30,env={**os.environ,'PYTHONPATH':os.pathsep.join(paths+[os.environ.get('PYTHONPATH','')])})
  if process.returncode:raise ValidationError('Python tool failed: '+process.stderr[-2000:])
  result=json.loads(process.stdout);commands=result['commands']
  with doc.commands.transaction('Run Python model utility'):
   for item in commands:update_entity(doc,item['id'],{item['key']:item['value']})
   store(doc,'tools',retained(doc,'tools',[])+[{'name':args.get('name','Python utility'),'time':time.strftime('%Y-%m-%d %H:%M:%S'),'output':result['output'],'status':result['status']}])
 elif action=='store-record':store(doc,args['name'],json.loads(args['text']))
 elif action in ('library-create','library-copy','library-update','library-remove','spectrum-assign','directivity-assign'):
  from .native_library_catalog import create,update,remove,find,spectrum_assignment,assign_directivity
  if action=='library-create':create(doc,args.get('format','spectrum'),args.get('name','New spectrum'),args.get('text',''),service.assets[args['assetId']].read_bytes() if args.get('assetId') else None)
  elif action=='library-copy':
   record=find(doc,ids[0]);create(doc,record['kind'],args['name'],source=record['id'])
  elif action=='library-update':update(doc,ids[0],args.get('name',''),args.get('text',''))
  elif action=='library-remove':remove(doc,ids[0])
  elif action=='spectrum-assign':spectrum_assignment(doc,args['name'],ids,args.get('enabled',True))
  else:assign_directivity(doc,args['name'],ids)
 elif action in ('material-import','library-import'):
  path=service.assets[args['assetId']];fmt=args.get('format',path.suffix.lstrip('.'))
  with doc.commands.transaction('Import library and source definitions'):
   if action=='library-import' and fmt in ('spectrum','directivity'):
    from .native_library_catalog import create
    data=path.read_bytes();create(doc,fmt,args.get('name',path.stem),data.decode('utf-8-sig') if fmt=='spectrum' else '',data if fmt=='directivity' else None)
   else:
    from .native_libraries import import_materials
    import_materials(doc,path.read_bytes(),fmt,path.name)
 elif action=='boundary-role':
  from .native_air import set_role
  set_role(doc,ids[0],args['name'])
 elif action=='rename-space':
  from .native_room import spaces
  if ids[0] not in {p['id'] for p in spaces(doc)[1]}:raise ValidationError('The enclosed space no longer exists; recalculate geometry first')
  names=retained(doc,'space-names',{});names[ids[0]]=label(args['name']);store(doc,'space-names',names,'Rename enclosed space')
 elif action=='catalog-update':
  key=ids[0]
  if key not in catalog(service,doc):raise ValidationError('Refresh the retained result catalog')
  settings=retained(doc,'catalog',{});current=settings.get(key,{})
  if args.get('name'):current['name']=label(args['name'])
  if 'enabled' in args:current['archived']=not args['enabled']
  settings[key]=current;store(doc,'catalog',settings,'Edit retained result catalog')
 elif action=='parameter-variants':
  from .native_study import duplicate,ensure
  eid=ids[0];study=ensure(service,did);original=doc.scenario_id
  if not args.get('values') or len(args['values'])>32 or len(set(args['values']))!=len(args['values']):raise ValidationError('Choose 1–32 distinct values')
  created=[]
  with doc.commands.transaction('Create parameter variants'):
   for value in args['values']:
    p=duplicate(service,did,args.get('name','Variation')+' '+str(value));case=service.documents[p['context']['documentId']];created.append(case.scenario_id);update_entity(case,eid,{'delay' if args.get('text')=='delay' else 'spectrum.cumul.lw':value})
   study.activate(did)
   store(doc,'parameter-studies',retained(doc,'parameter-studies',[])+[{'name':args.get('name','Variation'),'scenarioIds':created,'sourceId':eid,'values':args['values'],'parameter':args.get('text','power')}])
 elif action=='bind-receiver':
  target=doc.entity(ids[0]);n=doc.node_for(ids[0])
  if target.ref.kind not in (EntityKind.SURFACE_RECEIVER,EntityKind.FITTING_ZONE,EntityKind.VOLUME) or n.tag=='recepteurscoupe' or 'ba.x' in target.properties:raise ValidationError('Select a scene receiver or independent scene region; authored planes retain their polygon definition')
  faces=[f for f in doc.geometry().faces if f.entity_id in ids[1:]]
  if not faces:raise ValidationError('Select at least one target surface')
  if target.ref.kind in (EntityKind.FITTING_ZONE,EntityKind.VOLUME):
   from .native_regions import contains
   geometry=doc.geometry();triangles=[[geometry.vertices[i] for i in f.vertices] for f in faces];edges=Counter(tuple(sorted((a,b))) for tri in triangles for a,b in zip(tri,tri[1:]+tri[:1]))
   if any(count!=2 for count in edges.values()):raise ValidationError('A region binding must form a closed manifold boundary')
   point=[target.properties['position.'+a].value for a in 'xyz']
   if not contains(point,triangles):raise ValidationError('Set the region inside point within the chosen boundary before rebinding')
  unresolved=n.get(WB+'geometry_reference_unresolved')
  independent=n.get(WB+'region_triangles')
  path='workbench/bindings/'+str(uuid.uuid4())+'.finfo';data=struct.pack('<I',len(faces))+b''.join(struct.pack('<ii',f.group_index,f.face_index) for f in faces);gr=ET.Element('gr',name='Bound surfaces',eid='5',pointer='1',facesFile=path);allocator(doc)(gr,False);old=list(n);key=doc.base_prefix+path
  def apply_binding():
   # Keep both the XML and entity indexes intact if an unexpected adapter error
   # happens after removal of the old references.
   attrs=dict(n.attrib);nodes=doc._nodes.copy();node_ids=doc._node_ids.copy();parents=doc._parents.copy();previous_asset=doc._extension_assets.get(key)
   try:
    n.attrib.pop(WB+'region_triangles',None)
    n.attrib.pop(WB+'geometry_reference_unresolved',None)
    for child in list(n):
     if child.tag=='gr':n.remove(child);unregister(doc,child)
    n.append(gr);register(doc,gr,n);doc._extension_assets[key]=data
   except BaseException:
    n[:]=old;n.attrib.clear();n.attrib.update(attrs)
    doc._nodes.clear();doc._nodes.update(nodes);doc._node_ids.clear();doc._node_ids.update(node_ids);doc._parents.clear();doc._parents.update(parents)
    if previous_asset is None:doc._extension_assets.pop(key,None)
    else:doc._extension_assets[key]=previous_asset
    raise
  def undo_binding():
   if unresolved is not None:n.set(WB+'geometry_reference_unresolved',unresolved)
   if independent is not None:n.set(WB+'region_triangles',independent)
   n.remove(gr);unregister(doc,gr)
   for i,child in enumerate(old):
    if child.tag=='gr':n.insert(i,child);register(doc,child,n)
   doc._extension_assets.pop(key,None)
  doc.commands.execute(EditCommand('Rebind scene receiver',apply_binding,undo_binding))
 elif action=='repair-target':
  n=doc.node_for(ids[0]);key=WB+'orientation_target'
  if not args.get('name'):
   doc._execute_deltas('Detach linked orientation',[(n,key,n.get(key),None),(n,WB+'orientation_mode',n.get(WB+'orientation_mode'),'point')]);service.revisions[did]+=1;return service.snapshot(did)
  source=doc.entity(args['name']);receiver=doc.entity(ids[0])
  if receiver.ref.kind!=EntityKind.POINT_RECEIVER or source.ref.kind!=EntityKind.SOURCE:raise ValidationError('Link a point receiver to a source')
  p=[source.properties['position.'+a].value-receiver.properties['position.'+a].value for a in 'xyz'];length=math.sqrt(sum(v*v for v in p))
  if length<=1e-10:raise ValidationError('Receiver and target coincide')
  with doc.commands.transaction('Link receiver orientation'):
   update_entity(doc,ids[0],dict(zip('uvw',[v/length for v in p])))
   bindings=doc._bindings(ids[0]);deltas=[(n,key,n.get(key),source.ref.entity_id),(n,WB+'orientation_mode',n.get(WB+'orientation_mode'),'source')]
   for axis in 'xyz':
    b=bindings['direction_dot.'+axis];deltas.append((b.node,b.attribute,b.node.get(b.attribute),str(source.properties['position.'+axis].value)))
   doc._execute_deltas('Store source target',deltas)
 else:raise ValidationError('This requested operation still needs its native adapter: '+action)
 service.revisions[did]+=1;service.selection_revision[did]+=1;return service.snapshot(did)

def dispatch(service,c,did,doc):
 result=query(service,c['args'],did,doc) if c['op']=='workspace.query' else apply(service,c['args'],did,doc)
 from .wire_contract import validate
 validate(result,'WorkspaceReport' if c['op']=='workspace.query' else 'ProjectSnapshot');return result
