"""Geometry-only overview; inspecting Properties never recalculates room RT."""
from collections import defaultdict
from .contracts import EntityKind
from .native_room import spaces

def physical_enclosure(doc, geometry=None):
 """Classify the physical room boundary before fitting/volume constraints.

 Open planar sheets remain panels. An open shell outside the closed rooms must
 not disappear merely because another room or a fitting island can be meshed.
 """
 g,parts=spaces(doc,geometry)
 # Unenclosed planar sheets are panels, not leaking room shells.
 from .native_air import classify
 remaining=set(range(len(g.faces)))-set().union(*(p['shellFaces'] for p in classify(doc,g)[1]));edges=defaultdict(set)
 for i in remaining:
  ps=[tuple(round(v,6) for v in g.vertices[j]) for j in g.faces[i].vertices]
  for a,b in zip(ps,ps[1:]+ps[:1]):edges[tuple(sorted((a,b)))].add(i)
 neighbours=defaultdict(set)
 for owners in edges.values():
  for i in owners:neighbours[i].update(owners)
 from .native_regions import contains
 enclosed=[[[g.vertices[j] for j in g.faces[i].vertices] for i in p['faces']] for p in parts]
 enclosed_info=[(boundary,[(min(q[k] for tri in boundary for q in tri),max(q[k] for tri in boundary for q in tri)) for k in range(3)]) for boundary in enclosed]
 unclosed=False;issue_ids=set()
 while remaining:
  todo=[next(iter(remaining))];component=set()
  while todo:
   i=todo.pop()
   if i not in remaining:continue
   remaining.remove(i);component.add(i);todo.extend(neighbours[i]&remaining)
  points=[g.vertices[j] for i in component for j in g.faces[i].vertices];a,b,c=[g.vertices[j] for j in g.faces[next(iter(component))].vertices];u=[b[k]-a[k] for k in range(3)];v=[c[k]-a[k] for k in range(3)];n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];length=sum(x*x for x in n)**.5
  if length<1e-12 or any(abs(sum((p[k]-a[k])*n[k] for k in range(3)))>length*1e-5 for p in points):
   centre=[sum(p[k] for p in points)/len(points) for k in range(3)]
   internal=any(all(bounds[k][0]-1e-6<=p[k]<=bounds[k][1]+1e-6 for p in points for k in range(3)) and contains(centre,boundary) for boundary,bounds in enclosed_info)
   if not internal:unclosed=True;issue_ids.update(g.faces[i].entity_id for i in component)
 status='empty' if not g.faces else 'open' if not parts or unclosed else 'closed'
 return g,parts,status,issue_ids

def overview(doc, space_id=None):
 from .native_workspace import report
 g,parts,status,issue_ids=physical_enclosure(doc)
 if space_id:
  part=next((p for p in parts if p['id']==space_id),None)
  ids=sorted({g.faces[i].entity_id for i in part['faces']}) if part else []
  return report('Space boundary',['Surface'],[(eid,doc.entity(eid).label,'surface',[doc.entity(eid).label]) for eid in ids])
 dimensions=[max((p[k] for p in g.vertices),default=0)-min((p[k] for p in g.vertices),default=0) for k in range(3)]
 count=sum(e.ref.kind in (EntityKind.SURFACE,EntityKind.SOURCE,EntityKind.POINT_RECEIVER,EntityKind.SURFACE_RECEIVER,EntityKind.FITTING_ZONE,EntityKind.VOLUME) for e in doc.entities())
 floor_area=sum(part['floorArea'] for part in parts)
 rows=[('floor-area','Floor area · plan projection · m²','area',[floor_area if parts else None]),('status','Boundary','status',[status]),('dimensions','Dimensions · m','dimensions',dimensions),('total','Enclosed volume · m³','volume',[sum(p['volume'] for p in parts) if parts else None]),('area','Enclosing surface area · m²','area',[sum(p['area'] for p in parts) if parts else None]),('objects','Objects','count',[count])]
 rows.extend((eid,doc.entity(eid).label,'issue',['Open or invalid boundary']) for eid in sorted(issue_ids))
 from .native_topology import diagnostics
 rows.extend((eid,doc.entity(eid).label,'topology_issue',[message]) for eid,message in diagnostics(g))
 rows.extend((p['id'],p['name'],'space',[p['name'],p['volume'],p['area'],p['floorArea']]) for p in parts)
 from .native_air import point_space
 for e in doc.entities(EntityKind.POINT_RECEIVER):
  point=[float(e.properties['position.'+a].value) for a in 'xyz'];part=point_space(point,parts);inside=part['id'] if part else None
  rows.append((e.ref.entity_id,e.label,'point_receiver',[inside]))
 return report('Project overview',['Value','Volume · m³','Boundary · m²'],rows,['Geometry updates automatically. Absorption and reverberation estimates refresh explicitly in Room Properties.'])
