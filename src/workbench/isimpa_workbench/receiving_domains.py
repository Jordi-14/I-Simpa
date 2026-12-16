"""Recover triangular receiving domains from explicit EASE quad partitions.

This never changes room faces. Coincident or coplanar areas are not sufficient:
parts must carry the same original CAD face identity in the imported XDATA.
"""
from collections import Counter, defaultdict
import math
from .mapping_polygon import basis, local, sub, dot, cross, signed_area
from .contracts import ValidationError

TOLERANCE_M = 1e-5


def triangular_union(parts):
    """Return the original three outer corners, or None without flattening."""
    if len(parts)!=3 or any(len(p['points'])!=4 for p in parts):return None
    try:frame=basis([v for p in parts for v in p['points']])
    except ValidationError:return None
    points=[];buckets=defaultdict(list);polygons=[]
    def vertex(point):
        key=tuple(math.floor(v/TOLERANCE_M) for v in point)
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                for dz in (-1,0,1):
                    for i in buckets[(key[0]+dx,key[1]+dy,key[2]+dz)]:
                        if dot(sub(point,points[i]),sub(point,points[i]))<=TOLERANCE_M**2:return i
        i=len(points);points.append(point);buckets[key].append(i);return i
    for part in parts:polygons.append([vertex(p) for p in part['points']])
    if any(len(set(p))!=4 for p in polygons):return None
    areas=[signed_area([local(points[i],frame) for i in p]) for p in polygons]
    if min(abs(a) for a in areas)<1e-10 or any(a*areas[0]<=0 for a in areas):return None
    directed=Counter((a,b) for p in polygons for a,b in zip(p,p[1:]+p[:1]))
    edges=Counter(tuple(sorted((a,b))) for p in polygons for a,b in zip(p,p[1:]+p[:1]))
    if any(count>2 for count in edges.values()):return None
    if any(count==2 and (directed[a,b]!=1 or directed[b,a]!=1) for (a,b),count in edges.items()):return None
    neighbours=defaultdict(list)
    for (a,b),count in edges.items():
        if count==1:neighbours[a].append(b);neighbours[b].append(a)
    if not neighbours or any(len(n)!=2 for n in neighbours.values()):return None
    start=min(neighbours,key=lambda i:tuple(points[i]));loop=[start];last=None;a=start
    while True:
        choices=neighbours[a];b=choices[0] if choices[0]!=last else choices[1];last,a=a,b
        if a==start:break
        if a in loop:return None
        loop.append(a)
    # Multiple loops would enclose a hole or disconnected regions.
    if len(loop)!=len(neighbours):return None
    changed=True
    while changed and len(loop)>3:
        changed=False
        for i,b in enumerate(loop):
            a,c=loop[i-1],loop[(i+1)%len(loop)];ab=sub(points[b],points[a]);ac=sub(points[c],points[a]);length2=dot(ac,ac)
            if length2<=1e-20:continue
            bend=cross(ab,ac)
            if dot(bend,bend)<=TOLERANCE_M**2*length2 and 0<=dot(ab,ac)<=length2:
                loop.pop(i);changed=True;break
    if len(loop)!=3:return None
    triangle=[points[i] for i in loop];area=signed_area([local(p,frame) for p in triangle])
    if abs(abs(area)-sum(abs(a) for a in areas))>max(1e-8,sum(abs(a) for a in areas)*1e-7):return None
    if area*areas[0]<0:triangle.reverse()
    first=min(range(3),key=lambda i:tuple(triangle[i]));return triangle[first:]+triangle[:first]


def normalise_receiving_areas(areas, can_merge=None):
    groups=defaultdict(list)
    for area in areas:
        parent=area.get('sourceParent')
        if parent:groups[(area['layer'],area['group'],parent)].append(area)
    replacements={};removed=set();joined=[];warnings=[]
    for (_,_,parent),parts in groups.items():
        if len(parts)!=3:continue
        parts=sorted(parts,key=lambda p:(p['name'],p['handle']));triangle=triangular_union(parts)
        if triangle is None:continue
        reason=can_merge(parts) if can_merge else None
        if reason:
            warnings.append('Kept '+parts[0]['name']+' and its parts separate: '+reason);continue
        first,last=parts[0]['name'],parts[-1]['name'];prefix=first.rsplit('_',1)[0]
        if all(p['name'].rsplit('_',1)[0]==prefix and p['name'].rsplit('_',1)[-1].isdigit() for p in parts):name=first+'–'+last.rsplit('_',1)[-1]
        else:name=first+' · triangle'
        combined={**parts[0],'name':name,'points':triangle,'handles':[p['handle'] for p in parts],
                  'sourceAreas':[{'handle':p['handle'],'name':p['name'],'points':p['points']} for p in parts]}
        replacements[parts[0]['handle']]=combined;removed.update(p['handle'] for p in parts[1:]);joined.append(combined)
    result=[replacements.get(p['handle'],p) for p in areas if p['handle'] not in removed]
    return result,joined,warnings
