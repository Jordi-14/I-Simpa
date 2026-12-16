"""Validated native study authoring commands; XML remains the sole authority."""
from pathlib import Path
from functools import lru_cache
import copy,csv,hashlib,io,json,math,struct,uuid,xml.etree.ElementTree as ET,zipfile
from .contracts import ValidationError,EditCommand,EntityKind
from .model import ProjectDocument,NS,_ENTITY
from .mapping_polygon import basis,local,triangulate,cover_rectangle
WB='{'+NS+'}'
TEMPLATES=Path(__file__).parent/'templates'
@lru_cache(maxsize=3)
def template(name):return ET.parse(TEMPLATES/(name+'-v1.xml')).getroot()
def label(value):
 if not isinstance(value,str) or not value.strip() or len(value)>200 or any(ord(c)<32 for c in value) or any(c in value for c in '/\\:'):raise ValidationError('Use a name of 1–200 characters without path separators')
 return value.strip()
def group_name(value):
 if not isinstance(value,str) or len(value)>512:raise ValidationError('Invalid group name')
 return ' / '.join(label(p) for p in value.split(' / '))
def point(value):
 if not isinstance(value,(list,tuple)) or len(value)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>100000 for v in value):raise ValidationError('Use three finite coordinates in metres')
 return [float(v) for v in value]
def number(value,lo,hi,name):
 if type(value) not in (int,float) or not math.isfinite(value) or not lo<=value<=hi:raise ValidationError(name+' is outside the supported range')
 return float(value)
def allocator(doc):
 nextid=max((int(n.get('wxid','0')) for n in doc.root.iter() if n.get('wxid','0').isdigit()),default=0)+1
 def fresh(n,entity=True):
  nonlocal nextid
  for e in n.iter():
   if 'eid' in e.attrib:e.set('wxid',str(nextid));nextid+=1
   e.attrib.pop(_ENTITY,None)
  if entity:n.set(_ENTITY,str(uuid.uuid4()))
  return n
 return fresh

def register(doc,node,parent):
 doc._parents[node]=parent
 for n in node.iter():
  for child in n:doc._parents[child]=n
  kind=doc._kind(n)
  if kind:
   eid=n.get(_ENTITY) or str(uuid.uuid4());n.set(_ENTITY,eid);doc._nodes[eid]=(n,kind,'project');doc._node_ids[n]=eid

def unregister(doc,node):
 for n in node.iter():
  eid=doc._node_ids.pop(n,None)
  if eid:doc._nodes.pop(eid,None)
  doc._parents.pop(n,None)

def additions(doc,items,assets=None,label_text='Create objects'):
 if doc.read_only:raise ValidationError('Read-only projects cannot create objects')
 old_selection=doc.selection.items;assets=assets or {};before={k:doc._extension_assets.get(k) for k in assets};ids=[n.get(_ENTITY) for parent,n in items if n.get(_ENTITY)]
 def apply():
  doc._extension_assets.update(assets)
  for parent,n in items:parent.append(n);register(doc,n,parent)
  doc.selection.set([doc.entity(eid).ref for eid in ids])
 def undo():
  for parent,n in reversed(items):parent.remove(n);unregister(doc,n)
  for k,v in before.items():
   if v is None:doc._extension_assets.pop(k,None)
   else:doc._extension_assets[k]=v
  doc.selection.set(old_selection)
 doc.commands.execute(EditCommand(label_text,apply,undo));return ids

def set_position(node,name,xyz):
 pos=node.find(f"position[@name='{name}']")
 if pos is None:raise ValidationError('Missing native position block')
 for axis,value in zip('xyz',point(xyz)):pos.find(f"p[@name='{axis}']").set('value',repr(value))

def source_node(doc,fresh,spec,definitions):
 name=label(spec['name']);xyz=point(spec['positionM']);power=number(spec.get('powerDb',90),-200,200,'Sound power');delay=number(spec.get('delayS',0),0,1000,'Delay');yaw=math.radians(number(spec.get('azimuthDeg',0),-36000,36000,'Azimuth'));elev=math.radians(number(spec.get('elevationDeg',0),-90,90,'Elevation'))
 kind=str(spec.get('directivity','0'))
 if kind not in ('0','1','2','3','4'):raise ValidationError('Select a supported directivity or import a native balloon afterward')
 n=fresh(copy.deepcopy(template('source')));n.set('name',name);set_position(n,'pos_source',xyz)
 if spec.get('group'):n.set(WB+'group_path',group_name(spec['group']))
 props=n.find('prop');props.find("p[@name='directivite']").set('choice',kind);props.find("p[@name='delay']").set('value',repr(delay));props.find("p[@name='enable']").set('value','1')
 for axis,v in zip('uvw',[-math.sin(yaw)*math.cos(elev),math.cos(yaw)*math.cos(elev),math.sin(elev)]):props.find(f"p[@name='{axis}']").set('value',repr(v))
 spectrum=n.find('spectre');sid=str(spec.get('spectrumId','0'))
 if sid not in ('0','1'):raise ValidationError('Use the native white or pink noise reference spectrum')
 spectrum.set('idspectre',sid);spectrum.set('typespectre','45');spectrum.find("p[@name='idspectre']").set('choice','3' if sid=='0' else '2');spectrum.find("p[@name='cumul']/p[@name='lw']").set('value',repr(power))
 definition=next((x for x in definitions.iter('frequences') if x.get('idspectre')==sid and x.get('eid')=='45'),None)
 if definition is None:raise ValidationError('The selected application spectrum is unavailable')
 levels={int(x.get('name')):float(x.find("p[@name='db']").get('value')) for x in definition.findall('p') if x.get('name','').isdigit()};peak=max(levels.values());total=peak+10*math.log10(sum(10**((v-peak)/10) for v in levels.values()));weighted=[];effective=[]
 for f,v in levels.items():
  row=spectrum.find(f"p[@name='{f}']");db=row.find("p[@name='db']");dba=row.find("p[@name='dba']");correction=float(dba.get('value'))-float(db.get('value'));value=v+power-total;db.set('value',repr(value));dba.set('value',repr(value+correction));row.find("p[@name='lw']").set('value',repr(value));row.find("p[@name='att']").set('value','0');effective.append(value);weighted.append(value+correction)
 def logarithmic(values):p=max(values);return p+10*math.log10(sum(10**((v-p)/10) for v in values))
 for key,value in [('db',logarithmic(effective)),('dba',logarithmic(weighted)),('att',0)]:spectrum.find(f"p[@name='cumul']/p[@name='{key}']").set('value',repr(value))
 return n

def create_entities(doc,kind,specs,assets=None,label_text=None):
 if not specs or len(specs)>200:raise ValidationError('Create between 1 and 200 objects per command')
 if kind not in ('source','point_receiver','surface_receiver'):raise ValidationError('Unsupported object kind')
 names={e.label.casefold() for e in doc.entities(EntityKind(kind))};fresh=allocator(doc);items=[]
 library=ET.fromstring(doc.application_library_xml() or b'<empty/>')
 parent=doc.root.find('Scene/donnees/'+{'source':'sources','point_receiver':'recepteursp','surface_receiver':'recepteurss'}[kind])
 if parent is None:raise ValidationError('Project has no compatible object container')
 for spec in specs:
  name=label(spec['name'])
  if name.casefold() in names:raise ValidationError('An object named '+name+' already exists; choose a different name')
  names.add(name.casefold())
  if kind=='source':n=source_node(doc,fresh,spec,library)
  elif kind=='point_receiver':
   n=fresh(copy.deepcopy(template('point-receiver')));n.set('name',name);xyz=point(spec['positionM']);set_position(n,'pos_recepteur',xyz);n.set(WB+'orientation_mode','vector');set_position(n,'direction_dot',[xyz[0],xyz[1]+1,xyz[2]])
   for axis,value in zip('uvw',[0,1,0]):n.find(f"prop/p[@name='{axis}']").set('value',str(value))
   if spec.get('group'):n.set(WB+'group_path',group_name(spec['group']))
  else:
   points=[point(p) for p in spec['polygonM']]
   if len(points) not in (3,4):raise ValidationError('A receiving area needs three or four planar vertices')
   frame=basis(points);triangulate([local(p,frame) for p in points]);spacing=number(spec.get('spacingM',.5),.05,10,'Grid spacing')
   a,b,c=cover_rectangle(points);cells=math.ceil(math.dist(a,b)/spacing)*math.ceil(math.dist(c,b)/spacing)
   if cells>100000:raise ValidationError('The receiving grid exceeds 100,000 cells. Increase its spacing or reduce the area.')
   n=ET.Element('recepteurscoupe',name=name,eid='97');n.set(WB+'mapping_polygon',json.dumps(points,separators=(',',':')));n.set(WB+'sampling_estimator','spps-polygon-area-v1')
   if spec.get('group'):n.set(WB+'group_path',group_name(spec['group']))
   for prefix,xyz in zip(['verta','vertb','vertc'],cover_rectangle(points)):
    pos=ET.SubElement(n,'position',name=prefix,eid='22',label=prefix)
    for axis,value in zip('xyz',xyz):ET.SubElement(pos,'p',name=axis,eid='25',label=axis,value=repr(value),pr='6')
   prop=ET.SubElement(n,'prop',name='Properties',eid='98');ET.SubElement(prop,'p',name='resolution',eid='25',label='Grid spacing (m)',value=repr(spacing),ex='1',pr='3',minValue='0.05');ET.SubElement(prop,'p',name='enabled',eid='26',label='Included in calculation',value='1')
   rendu=ET.SubElement(n,'rendu',name='Display',eid='99');ET.SubElement(rendu,'p',name='showplane',eid='26',label='Show the grid',value='1');ET.SubElement(rendu,'p',name='showlabels',eid='26',label='Show vertices name',value='0');ET.SubElement(rendu,'p',name='planecolor',eid='21',label='Cut color',r='114',g='175',b='212');fresh(n)
  items.append((parent,n))
 return additions(doc,items,assets,label_text or ('Create '+kind.replace('_',' ')+('s' if len(specs)>1 else '')))

def duplicate_entities(doc,ids,offset):
 offset=point(offset);fresh=allocator(doc);items=[];allnames={e.label.casefold() for e in doc.entities()}
 for eid in ids:
  e=doc.entity(eid)
  if e.ref.kind not in (EntityKind.SOURCE,EntityKind.POINT_RECEIVER,EntityKind.SURFACE_RECEIVER):raise ValidationError('Duplicate sources or receivers; room geometry is protected')
  original=doc.node_for(eid)
  if e.ref.kind==EntityKind.SURFACE_RECEIVER and original.tag!='recepteurscoupe':raise ValidationError('Scene-bound receiver duplication needs a separate sampling domain')
  n=fresh(copy.deepcopy(original));name=e.label+' copy';count=2
  while name.casefold() in allnames:name=e.label+' copy '+str(count);count+=1
  allnames.add(name.casefold());n.set('name',name)
  for pos in n.findall('position'):
   for axis,delta in zip('xyz',offset):
    p=pos.find(f"p[@name='{axis}']");p.set('value',repr(float(p.get('value'))+delta))
  if n.get(WB+'mapping_polygon'):
   points=json.loads(n.get(WB+'mapping_polygon'));n.set(WB+'mapping_polygon',json.dumps([[p[i]+offset[i] for i in range(3)] for p in points]))
  for key in ['cad_handle','cad_handles','source_parent','source_areas','cad_source_sha256']:n.attrib.pop(WB+key,None)
  items.append((doc.parent_for(doc.node_for(eid)),n))
 return additions(doc,items,label_text='Duplicate selection')

def delete_entities(doc,ids):
 if doc.read_only:raise ValidationError('Read-only project')
 if len(ids)!=len(set(ids)) or not ids:raise ValidationError('Choose distinct objects')
 removals=[];old_order=tuple(doc._nodes);selection=doc.selection.items
 for eid in ids:
  e=doc.entity(eid)
  if e.ref.kind not in (EntityKind.SOURCE,EntityKind.POINT_RECEIVER,EntityKind.SURFACE_RECEIVER):raise ValidationError('Room geometry and materials cannot be deleted here')
  n=doc.node_for(eid);parent=doc.parent_for(n);removals.append((parent,n,list(parent).index(n)))
 def apply():
  doc.selection.set([r for r in selection if r.entity_id not in ids])
  for parent,n,index in removals:parent.remove(n);unregister(doc,n)
 def undo():
  for parent,n,index in sorted(removals,key=lambda r:r[2]):parent.insert(index,n);register(doc,n,parent)
  doc._nodes={eid:doc._nodes[eid] for eid in old_order};doc.selection.set(selection)
 doc.commands.execute(EditCommand('Delete selection',apply,undo))

def write_mesh(polygons):
 vertices=[];by_point={};groups=[]
 for polygon in polygons:
  points=[point(p) for p in polygon['points']];frame=basis(points);localpoints=[local(p,frame) for p in points];triangles=triangulate(localpoints);indices=[]
  for p in points:
   key=tuple(round(x,6) for x in p)
   if key not in by_point:by_point[key]=len(vertices);vertices.append(p)
   indices.append(by_point[key])
  groups.append((polygon['name'],[tuple(indices[localpoints.index(q)] for q in t) for t in triangles]))
 if len(vertices)>200000 or sum(len(ts) for n,ts in groups)>200000:raise ValidationError('Geometry exceeds this importer budget')
 blocks=[(0,struct.pack('<I',len(vertices))+b''.join(struct.pack('<3f',*p) for p in vertices))]
 for name,triangles in groups:
  encoded=name.encode()[:254];body=struct.pack('<255sxI',encoded,len(triangles))
  for t in triangles:
   row=bytearray(32);struct.pack_into('<IIIH',row,0,*t,0);body+=row
  blocks.append((1,body))
 result=struct.pack('<II',1,2);offset=8
 for i,(kind,body) in enumerate(blocks):
  following=offset+12+len(body) if i+1<len(blocks) else 0;result+=struct.pack('<H2xII',kind,0,following)+body;offset+=12+len(body)
 return result,groups

def geometry_diagnostics(polygons):
 _,groups=write_mesh(polygons);edges={};weld={};verts=[]
 for poly,(name,tris) in zip(polygons,groups):
  for p in poly['points']:
   key=tuple(round(float(x),6) for x in p)
   if key not in weld:weld[key]=len(verts);verts.append(p)
 for name,triangles in groups:
  for t in triangles:
   for a,b in zip(t,t[1:]+t[:1]):key=tuple(sorted((a,b)));edges[key]=edges.get(key,0)+1
 opened=[e for e,count in edges.items() if count==1];nonmanifold=[e for e,count in edges.items() if count>2]
 points=[p for poly in polygons for p in poly['points']]
 return {'faces':len(polygons),'triangles':sum(len(t) for n,t in groups),'openEdges':len(opened),'nonManifoldEdges':len(nonmanifold),'boundsM':[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]],'issueEdgesM':[[verts[a],verts[b]] for a,b in (opened+nonmanifold)[:500]]}

def install_geometry(doc,polygons,reference=None):
 if doc.read_only:raise ValidationError('Read-only project')
 if doc.geometry().faces:raise ValidationError('This is initial geometry import. Start an empty project to import another room; geometry reconciliation remains a separate operation.')
 if not polygons or len(polygons)>20000:raise ValidationError('Import between 1 and 20,000 room faces')
 mesh,groups=write_mesh(polygons);diagnostics=geometry_diagnostics(polygons);fresh=allocator(doc);container=doc.root.find('Scene/donnees/sgroupes');items=[];assets={};token=str(uuid.uuid4());modelname='workbench/geometry/'+token+'.bin';assets[doc.base_prefix+modelname]=mesh
 for i,(poly,(name,triangles)) in enumerate(zip(polygons,groups)):
  n=ET.Element('gr',name=label(name),eid='5',facesFile='workbench/geometry/'+token+'-'+str(i)+'.finfo');fresh(n)
  if poly.get('layer'):n.set(WB+'group_path',poly['layer']);n.set(WB+'cad_layer',poly['layer'])
  if poly.get('handle'):n.set(WB+'cad_handle',poly['handle'])
  ET.SubElement(n,'p',name='aire',eid='25',readonly='1',label='Surface area (m2)',value='0',pr='4');ET.SubElement(n,'p',name='idmat',eid='24',hid='1',label='idmateriau',ex='1',value='0');fresh(n);assets[doc.base_prefix+n.get('facesFile')]=struct.pack('<I',len(triangles))+b''.join(struct.pack('<ii',i,j) for j in range(len(triangles)));items.append((container,n))
 url=next(n for n in doc.root.iter() if n.get('name')=='urlmodel');before=url.get('textValue');oldgeometry=doc._geometry;oldselection=doc.selection.items
 if reference:
  path='workbench/cad-references/'+hashlib.sha256(reference).hexdigest()+'.dxf';assets[doc.base_prefix+path]=reference
 asset_before={k:doc._extension_assets.get(k) for k in assets}
 def apply():
  doc._extension_assets.update(assets)
  for parent,n in items:parent.append(n);register(doc,n,parent)
  url.set('textValue',modelname);doc._geometry=None
 def undo():
  for parent,n in reversed(items):parent.remove(n);unregister(doc,n)
  for k,v in asset_before.items():
   if v is None:doc._extension_assets.pop(k,None)
   else:doc._extension_assets[k]=v
  url.set('textValue',before);doc._geometry=oldgeometry;doc.selection.set(oldselection)
 doc.commands.execute(EditCommand('Import room geometry',apply,undo));return diagnostics

def box_polygons(dimensions):
 x,y,z=[number(v,.1,1000,'Room dimension') for v in dimensions]
 shapes=[[[0,0,0],[0,y,0],[x,y,0],[x,0,0]],[[0,0,z],[x,0,z],[x,y,z],[0,y,z]],[[0,0,0],[x,0,0],[x,0,z],[0,0,z]],[[0,y,0],[0,y,z],[x,y,z],[x,y,0]],[[0,0,0],[0,0,z],[0,y,z],[0,y,0]],[[x,0,0],[x,y,0],[x,y,z],[x,0,z]]]
 return [{'name':name,'points':p} for name,p in zip(['Floor','Ceiling','Front wall','Back wall','Left wall','Right wall'],shapes)]

def new_project(storage,name,dimensions=None):
 name=label(name);root=copy.deepcopy(template('project'));root.set(WB+'project_id',str(uuid.uuid4()))
 for n in root.iter():
  if n.get('name')=='projectname':n.set('textValue',name)
 conf=root.find('Core/spps/configuration')
 for key,value in {'computation_method':'1','nbparticules':'100000','random_seed':'54321','duree_simulation':'2','pasdetemps':'0.005','surf_receiv_method':'1','trans_epsilon':'8'}.items():
  n=conf.find(f"p[@name='{key}']");n.set('choice' if 'choice' in n.attrib else 'value',value)
 for n in root.findall('Core/spps/core_conf_bfreq/p'):n.set('value','1' if n.get('name')=='1000' else '0')
 folder=Path(storage)/'new-projects'/str(uuid.uuid4());folder.mkdir(parents=True);seed=folder/'initial.proj';mesh,_=write_mesh([])
 with zipfile.ZipFile(seed,'w',zipfile.ZIP_DEFLATED) as z:z.writestr('projet_config.xml',ET.tostring(root,encoding='utf-8',xml_declaration=True));z.writestr('sceneMesh.bin',mesh)
 doc=ProjectDocument.open(seed);doc.imported=False;doc.container_format='isimpa';doc.migration_report['changes']=['Created from versioned native templates; no tutorial geometry, actors or results retained']
 if dimensions:install_geometry(doc,box_polygons(dimensions))
 initial=folder/(name+'.isimpa');doc.save_copy(initial);doc.source_path=initial;doc.original_sha256=hashlib.sha256(initial.read_bytes()).hexdigest();doc._recovered=True
 return doc
