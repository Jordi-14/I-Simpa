"""Statistical room estimates from native geometry/materials and ISO air loss."""
from collections import defaultdict,deque
import math,hashlib,json
from .contracts import EntityKind

def atmosphere(f,t,rh,p):
 T=t+273.15;ratio=T/293.15;pr=p/101325;sat=10**(-6.8346*(273.16/T)**1.261+4.6151);h=rh*sat/pr;o=pr*(24+40400*h*(.02+h)/(.391+h));n=pr*ratio**(-.5)*(9+280*h*math.exp(-4.17*(ratio**(-1/3)-1)))
 return 8.686*f*f*(1.84e-11/pr*math.sqrt(ratio)+ratio**(-2.5)*(.01275*math.exp(-2239.1/T)/(o+f*f/o)+.1068*math.exp(-3352/T)/(n+f*f/n)))
def area(points):
 a,b,c=points;u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)];return math.sqrt(sum(x*x for x in (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])))/2

def spaces(doc,geometry=None):
 from .native_surface_state import active_geometry
 g=geometry if geometry is not None else active_geometry(doc);keys=[tuple(round(v,6) for v in p) for p in g.vertices];edges=defaultdict(list);neighbors=defaultdict(set)
 for i,f in enumerate(g.faces):
  vs=[keys[x] for x in f.vertices]
  for a,b in zip(vs,vs[1:]+vs[:1]):edges[tuple(sorted((a,b)))].append(i)
 for owners in edges.values():
  for a in owners:neighbors[a].update(owners)
 seen=set();parts=[]
 for start in range(len(g.faces)):
  if start in seen:continue
  q=[start];part=set()
  while q:
   i=q.pop()
   if i in seen:continue
   seen.add(i);part.add(i);q.extend(neighbors[i]-seen)
  boundary=[(e,owners) for e,owners in edges.items() if any(i in part for i in owners)]
  if not boundary or any(len(owners)!=2 for e,owners in boundary):continue
  volume=0;surface=0
  for i in part:
   ps=[g.vertices[j] for j in g.faces[i].vertices];a,b,c=ps;surface+=area(ps);volume+=sum(a[k]*(b[(k+1)%3]*c[(k+2)%3]-b[(k+2)%3]*c[(k+1)%3]) for k in range(3))/6
  if abs(volume)>1e-8:parts.append({'id':str(start),'faces':part,'volume':abs(volume),'area':surface})
 # A face-array offset changes after meshing/export and is not a space ID.
 signatures={}
 for part in parts:
  owners=tuple(sorted({g.faces[i].entity_id for i in part['faces']}));signatures.setdefault(owners,[]).append(part)
 for owners,group in signatures.items():
  for part in group:
   support=owners if len(group)==1 else (owners,sorted(tuple(sorted(keys[j] for j in g.faces[i].vertices)) for i in part['faces']))
   part['id']='space-'+hashlib.sha256(json.dumps(support).encode()).hexdigest()[:24]
 from .native_workspace import retained
 names=retained(doc,'space-names',{})
 for index,part in enumerate(parts):part['name']=names.get(part['id'],'Space '+str(index+1))
 return g,parts

def exposed_surfaces(g,parts,all_parts):
 """Count enclosing faces once and genuine internal sheets on both exposed sides."""
 from .native_regions import contains
 chosen=set().union(*(p['faces'] for p in parts));closed=set().union(*(p['faces'] for p in all_parts));weights={i:1 for i in chosen}
 boundaries=[[[g.vertices[j] for j in g.faces[i].vertices] for i in p['faces']] for p in parts]
 for i,face in enumerate(g.faces):
  if i in closed:continue
  a,b,c=[g.vertices[j] for j in face.vertices];u=[b[k]-a[k] for k in range(3)];v=[c[k]-a[k] for k in range(3)];n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];length=math.sqrt(sum(x*x for x in n))
  if length<1e-12:continue
  centre=[(a[k]+b[k]+c[k])/3 for k in range(3)];front=[centre[k]+n[k]/length*1e-5 for k in range(3)];rear=[centre[k]-n[k]/length*1e-5 for k in range(3)]
  if any(contains(front,boundary) and contains(rear,boundary) for boundary in boundaries):weights[i]=2
 return weights

def calculate(doc,selected=None):
 from .native_workspace import report
 g,parts=spaces(doc);all_parts=parts
 if selected:parts=[p for p in parts if p['id']==selected]
 if not selected and len(parts)>1:return report('Room properties',['Space','Air volume · m³','Boundary · m²'],[(s['id'],s['name'],'space',[s['name'],s['volume'],s['area']]) for s in parts],[f'{len(parts)} independent enclosed spaces · total {sum(s["volume"] for s in parts):.4g} m³.','Select one space for statistical reverberation estimates. Summing independent room volumes does not establish one diffuse-field RT.'])
 if not parts:return report('Room properties',notices=['No closed consistently oriented enclosure was identified. Open surfaces and thin panels do not create air volumes. Review geometry before accepting statistical estimates.'])
 mats={e.native_key:e for e in doc.materials()};env=next((e for e in doc.entities(EntityKind.OTHER) if 'temperature' in e.properties),None)
 if env is None:return report('Room properties',notices=['Stored atmospheric conditions are missing; no default acoustic estimate has been substituted.'])
 val=lambda k,d:float(env.properties[k].value) if env and k in env.properties else d;t,h,p=val('temperature',20),val('humidite',50),val('pression',101325);rows=[];vol=sum(s['volume'] for s in parts);faces=exposed_surfaces(g,parts,all_parts);areas={i:area([g.vertices[j] for j in g.faces[i].vertices])*weight for i,weight in faces.items()};totalarea=sum(areas.values());bands=sorted({int(k.split('.')[0]) for m in mats.values() for k in m.properties if k.endswith('.absorb')})
 for f in bands:
  absorption=0;missing=False
  for i in faces:
   face=g.faces[i];e=doc.entity(face.entity_id);mid=str(e.properties['idmat'].value);coefficient=mats[mid].properties.get(str(f)+'.absorb')
   if not coefficient or coefficient.value is None:missing=True;continue
   absorption+=areas[i]*float(coefficient.value)
  alpha=absorption/totalarea;coefficient=val('absatmo',0) if env.properties.get('disable_absatmo_computation') and env.properties['disable_absatmo_computation'].value is True else atmosphere(f,t,h,p)*math.log(10)/10;air=4*coefficient*vol;a=absorption+air;ey=-totalarea*math.log1p(-min(alpha,1-1e-15))+air
  rows.append((str(f),str(f)+' Hz','band',[f,None if missing else absorption,None if missing else alpha,None if missing or a<=0 else .163*vol/a,None if missing or ey<=0 else .163*vol/ey,air]))
 by_material=defaultdict(float)
 for i,value in areas.items():by_material[str(doc.entity(g.faces[i].entity_id).properties['idmat'].value)]+=value
 result=report('Room properties',['Hz','Absorption · m²','Mean α','Sabine · s','Eyring · s','Air equivalent area · m²'],rows,[f'{len(parts)} enclosed space(s) · total {vol:.4g} m³ · exposed surface {totalarea:.4g} m²',*[f'{s["name"]}: {s["volume"]:.4g} m³; ID {s["id"]}' for i,s in enumerate(parts)],'Statistical estimates; not SPPS decay fits. Air attenuation uses ISO 9613-1. Enclosing surfaces count once; internal sheets wholly inside this space count both exposed sides using their native material. Separate rear-side material physics is not inferred.'])

 result['materialAreas']=[{'materialId':mats[mid].ref.entity_id,'name':mats[mid].label,'areaM2':value} for mid,value in sorted(by_material.items())]
 return result
