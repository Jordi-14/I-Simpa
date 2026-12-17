"""Legacy SPPS fitting domains: transparent mesh partitions and native spectra."""
from dataclasses import replace
from .contracts import EntityKind,ValidationError
from .legacy_geometry import GeometryFace,read_face_group
from .authoring import box_polygons
import math,json,xml.etree.ElementTree as ET

def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return [a[i]-b[i] for i in range(3)]
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def contains(p,triangles):
 direction=[1,.371390676,.217341];hits=[]
 for a,b,c in triangles:
  e1,e2=sub(b,a),sub(c,a);h=cross(direction,e2);det=dot(e1,h)
  if abs(det)<1e-10:continue
  q=sub(p,a);u=dot(q,h)/det
  if u< -1e-8 or u>1+1e-8:continue
  v=dot(direction,cross(q,e1))/det
  if v< -1e-8 or u+v>1+1e-8:continue
  t=dot(e2,cross(q,e1))/det
  if t>1e-8 and not any(abs(t-x)<1e-7 for x in hits):hits.append(t)
 return len(hits)%2==1

def regions(doc):
 from .native_surface_state import active_geometry
 geometry=active_geometry(doc);lookup={(f.group_index,f.face_index):i for i,f in enumerate(geometry.faces)};result=[]
 for e in doc.entities():
  if e.ref.kind not in (EntityKind.FITTING_ZONE,EntityKind.VOLUME):continue
  if e.properties.get('useforcalculation') and e.properties['useforcalculation'].value is False:continue
  n=doc.node_for(e.ref.entity_id);members=[];triangles=[]
  if n.get('{urn:isimpa:workbench:1}geometry_reference_unresolved'):
   raise ValidationError(e.label+': review the geometry binding before preparing the mesh')
  if n.get('{urn:isimpa:workbench:1}region_triangles'):triangles=json.loads(n.get('{urn:isimpa:workbench:1}region_triangles'))
  elif n.get('eid')=='56':
   def pos(key):return [float(e.properties[key+'.'+a].value) for a in 'xyz']
   a,b=pos('ba'),pos('hc')
   if any(a[i]>=b[i] for i in range(3)):raise ValidationError(e.label+': cuboid corners need positive dimensions')
   for face in box_polygons([b[i]-a[i] for i in range(3)]):
    p=[[v[k]+a[k] for k in range(3)] for v in face['points']];triangles.extend([[p[0],p[1],p[2]],[p[0],p[2],p[3]]])
  else:
   for g in n.iter('gr'):
    if g.get('facesFile'):
     for pair in read_face_group(doc.working_member(g.get('facesFile'))):
      if pair not in lookup:raise ValidationError(e.label+': missing region boundary face')
      i=lookup[pair];members.append(i);triangles.append([geometry.vertices[j] for j in geometry.faces[i].vertices])
  if not triangles:raise ValidationError(e.label+': a fitting region needs a closed boundary')
  edges={}
  for tri in triangles:
   for a,b in zip(tri,tri[1:]+tri[:1]):key=tuple(sorted((tuple(a),tuple(b))));edges[key]=edges.get(key,0)+1
  if any(v!=2 for v in edges.values()):raise ValidationError(e.label+': fitting boundary must be closed and manifold')
  result.append({'entity':e,'node':n,'id':int(e.native_key),'triangles':triangles,'members':members,'kind':e.ref.kind.value})
 return result

def export_regions(doc,root,export_scalars,active_bands=()):
 target=root.find('encombrement_enum')
 if target is None:target=ET.SubElement(root,'encombrement_enum')
 for r in regions(doc):
  if r['kind']!='fitting_zone':continue
  n=ET.SubElement(target,'encombrement',id=str(r['id']));export_scalars(r['node'],n)
  rows=r['node'].findall('absorption/p')
  available={int(row.get('name')) for row in rows if row.get('name','').isdigit()}
  if not set(active_bands)<=available:raise ValidationError(r['entity'].label+': fitting spectrum lacks selected bands')
  for row in rows:
   if not row.get('name','').isdigit():continue
   b=ET.SubElement(n,'bfreq',freq=row.get('name'));export_scalars(row,b)
 subdomains=root.find('subdomains')
 for e in doc.entities(EntityKind.VOLUME):
  n=ET.SubElement(subdomains,'volume',id=str(e.native_key),name=e.label);export_scalars(doc.node_for(e.ref.entity_id),n)

# Internal acoustic-volume partitions constrain TetGen but are not walls. The
# native tetrahedron region ID carries their identity; no acoustic face is added.
CONSTRAINT_ONLY = -2


def _triangle_key(triangle):
 return tuple(sorted(tuple(p) for p in triangle))


def _uncovered_boundary(triangle, existing):
 """Keep only boundary area not already constrained by coplanar scene facets.

 Detached scene boundaries and cuboids can use another diagonal than the scene.
 Reuse their covered area as a PLC constraint, without changing scene geometry,
 material/receiver markers, or offsetting a fitting boundary into the room.
 """
 normal=cross(sub(triangle[1],triangle[0]),sub(triangle[2],triangle[0]))
 length=math.sqrt(dot(normal,normal))
 if length<=1e-12:raise ValidationError('Degenerate region boundary triangle')
 coplanar=[]
 for candidate in existing:
  if all(abs(dot(normal,sub(p,triangle[0])))<=length*1e-9 for p in candidate):
   coplanar.append(candidate)
 if not coplanar:return [triangle]
 from .native_planar import geometry_library,polygon,triangles
 from .mapping_polygon import local
 shape,frame=polygon(triangle);s=geometry_library();remainder=shape
 for candidate in coplanar:
  cover=s.Polygon([local(p,frame) for p in candidate])
  if cover.area<=1e-12 or not remainder.intersects(cover):continue
  remainder=remainder.difference(cover)
  if remainder.is_empty or remainder.area<=max(1e-12,shape.area*1e-12):return []
 if abs(remainder.area-shape.area)<=max(1e-12,shape.area*1e-12):return [triangle]
 return triangles(remainder,frame)


def augmented(doc,assignments):
 from .native_surface_state import active_geometry
 g=active_geometry(doc);rs=regions(doc);vertices=list(g.vertices);faces=list(g.faces);fit_ids=[-1]*len(faces);assignments=list(assignments)
 constraints=[[g.vertices[i] for i in face.vertices] for face in faces]
 exact={_triangle_key(triangle):i for i,triangle in enumerate(constraints)}
 for r in rs:
  fitting=r['kind']=='fitting_zone'
  if fitting:
   for i in r['members']:fit_ids[i]=r['id']
  # Scene-linked definitions already reuse their referenced acoustic facets.
  # Detached fitting AND volume boundaries need actual interior PLC constraints.
  if r['node'].get('eid')!='56' and not r['node'].get('{urn:isimpa:workbench:1}region_triangles'):continue
  for triangle in r['triangles']:
   key=_triangle_key(triangle)
   if key in exact:
    if fitting:fit_ids[exact[key]]=r['id']
    continue
   for tri in _uncovered_boundary(triangle,constraints):
    key=_triangle_key(tri)
    if key in exact:
     if fitting:fit_ids[exact[key]]=r['id']
     continue
    start=len(vertices);vertices.extend(tuple(p) for p in tri)
    exact[key]=len(faces);constraints.append(tri)
    faces.append(GeometryFace((start,start+1,start+2),-1,len(faces),r['entity'].ref.entity_id))
    assignments.append(assignments[0]);fit_ids.append(r['id'] if fitting else CONSTRAINT_ONLY)
 return replace(g,vertices=tuple(vertices),faces=tuple(faces)),assignments,fit_ids,rs

def tetra_id(p,rs):
 fitting=[r['id'] for r in rs if r['kind']=='fitting_zone' and contains(p,r['triangles'])]
 if len(fitting)>1:raise ValidationError('Overlapping active fitting regions need an explicit non-overlapping partition')
 if fitting:return fitting[0]
 volumes=[r['id'] for r in rs if r['kind']=='volume' and contains(p,r['triangles'])]
 if len(volumes)>1:raise ValidationError('Overlapping acoustic volumes need a non-overlapping region definition')
 return volumes[0] if volumes else 0


def conforming_facets(geometry):
 """Split export constraints at shared boundary edges, retaining face markers.

 A fitting touching a wall introduces edges in the wall's plane. TetGen needs
 those intersections as explicit vertices on both incident facets. This changes
 only the generated PLC; original scene faces/material/receiver identities stay
 represented by their original marker through each subdivision.
 """
 original=[tuple(geometry.vertices[i] for i in face.vertices) for face in geometry.faces]
 extra=[triangle for face,triangle in zip(geometry.faces,original) if face.group_index<0]
 if not extra:return [(i+1,triangle) for i,triangle in enumerate(original)]
 from .native_planar import geometry_library,polygon,triangles
 from .mapping_polygon import local
 s=geometry_library();result=[]
 extra_edges=[(a,b) for triangle in extra for a,b in zip(triangle,triangle[1:]+triangle[:1])]
 # Canonicalize roundoff from plane projections against real input coordinates.
 buckets={}
 def canonical(point):
  point=tuple(point);key=tuple(round(x/1e-9) for x in point)
  for dx in (-1,0,1):
   for dy in (-1,0,1):
    for dz in (-1,0,1):
     for old in buckets.get((key[0]+dx,key[1]+dy,key[2]+dz),()):
      if sum((a-b)**2 for a,b in zip(old,point))<=1e-18:return old
  buckets.setdefault(key,[]).append(point);return point
 for triangle in original:
  for p in triangle:canonical(p)
 for i,triangle in enumerate(original):
  normal=cross(sub(triangle[1],triangle[0]),sub(triangle[2],triangle[0]));length=math.sqrt(dot(normal,normal))
  edges=[edge for edge in extra_edges if all(abs(dot(normal,sub(p,triangle[0])))<=length*1e-9 for p in edge)]
  if not edges:result.append((i+1,triangle));continue
  shape,frame=polygon(triangle);lines=[shape.boundary]
  for a,b in edges:
   segment=s.LineString([local(a,frame),local(b,frame)]).intersection(shape)
   if segment.length>1e-10:lines.extend(part for part in s.get_parts(segment) if part.geom_type=='LineString')
  parts=s.polygonize(s.get_parts(s.union_all(lines)));start=len(result)
  for part in s.get_parts(parts):
   if not shape.covers(part.representative_point()):continue
   for tri in triangles(part,frame):result.append((i+1,tuple(canonical(p) for p in tri)))
  area=sum(math.sqrt(dot(n,n))/2 for _,(a,b,c) in result[start:] for n in [cross(sub(b,a),sub(c,a))])
  if abs(area-shape.area)>max(1e-8,shape.area*1e-8):raise ValidationError('Region mesh constraints do not preserve scene face area')
 # Intersections on one plane are collinear vertices on adjacent facets. Keep
 # them in each incident polygon ring before constrained triangulation.
 input_points={p for triangle in original for p in triangle}
 points=list({canonical(p) for triangle in extra for p in triangle}|{p for _,triangle in result for p in triangle if p not in input_points});conforming=[]
 for marker,triangle in result:
  ring=[]
  for a,b in zip(triangle,triangle[1:]+triangle[:1]):
   edge=sub(b,a);length2=dot(edge,edge);along=[(0,a)]
   for p in points:
    delta=sub(p,a);t=dot(delta,edge)/length2
    if 1e-10<t<1-1e-10 and dot(cross(delta,edge),cross(delta,edge))<=length2*1e-18:along.append((max(0,t),p))
   ring.extend(p for _,p in sorted(along))
  if len(ring)==3:conforming.append((marker,triangle));continue
  shape,frame=polygon(ring)
  conforming.extend((marker,tuple(canonical(p) for p in tri)) for tri in triangles(shape,frame))
 return conforming
