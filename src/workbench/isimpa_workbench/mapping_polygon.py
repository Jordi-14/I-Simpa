"""Planar receiving-domain geometry; no changes to acoustic boundary meshes."""
import math
from .contracts import ValidationError

def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(v):
 n=math.sqrt(dot(v,v))
 if n<1e-10:raise ValidationError('Receiving polygon has collinear vertices')
 return tuple(x/n for x in v)
def basis(points):
 if len(points)<3 or any(len(p)!=3 or any(not math.isfinite(x) for x in p) for p in points):raise ValidationError('Receiving polygon needs finite 3D vertices')
 a=points[0];u=unit(sub(points[1],a));normal=None
 for p in points[2:]:
  n=cross(u,sub(p,a))
  if dot(n,n)>1e-16:normal=unit(n);break
 if normal is None:raise ValidationError('Receiving polygon is degenerate')
 v=cross(normal,u)
 if any(abs(dot(normal,sub(p,a)))>1e-5 for p in points):raise ValidationError('Receiving polygon is nonplanar')
 return a,u,v

def local(p,b):return (dot(sub(p,b[0]),b[1]),dot(sub(p,b[0]),b[2]))
def world(p,b):return tuple(b[0][i]+p[0]*b[1][i]+p[1]*b[2][i] for i in range(3))
def signed_area(p):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))/2

def orient(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def inside(p,poly,tol=1e-7):
 result=False
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if abs(orient(a,b,p))<=tol and min(a[0],b[0])-tol<=p[0]<=max(a[0],b[0])+tol and min(a[1],b[1])-tol<=p[1]<=max(a[1],b[1])+tol:return True
  if (a[1]>p[1])!=(b[1]>p[1]) and p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]:result=not result
 return result

def triangulate(poly):
 p=list(poly)
 if signed_area(p)<0:p.reverse()
 if abs(signed_area(p))<1e-10:raise ValidationError('Receiving polygon has zero area')
 result=[]
 while len(p)>3:
  found=False
  for i,b in enumerate(p):
   a,c=p[i-1],p[(i+1)%len(p)]
   if orient(a,b,c)<=1e-12:continue
   if any(inside(q,[a,b,c],1e-10) for j,q in enumerate(p) if j not in {i,(i-1)%len(p),(i+1)%len(p)}):continue
   result.append([a,b,c]);p.pop(i);found=True;break
  if not found:raise ValidationError('Receiving polygon is self-intersecting or degenerate')
 result.append(p);return result

def cover_rectangle(points):
 b=basis(points);p=[local(v,b) for v in points];triangulate(p)
 lo=[min(q[i] for q in p) for i in (0,1)];hi=[max(q[i] for q in p) for i in (0,1)]
 # Native three-point cut convention: B is the common corner, A/B/C span the parallelogram.
 return [world((lo[0],hi[1]),b),world(tuple(lo),b),world((hi[0],lo[1]),b)]

def intersect_convex(subject,clip):
 p=list(subject)
 if signed_area(clip)<0:clip=list(reversed(clip))
 for a,b in zip(clip,clip[1:]+clip[:1]):
  old=p;p=[]
  if not old:break
  for s,e in zip(old,old[1:]+old[:1]):
   ds,de=orient(a,b,s),orient(a,b,e)
   # Snap before classifying. A tolerant sign test with an unsnapped line
   # intersection can extrapolate past an endpoint when both signs are negative.
   ds=0. if abs(ds)<=1e-9 else ds;de=0. if abs(de)<=1e-9 else de
   si,ei=ds>=0.,de>=0.
   if si:p.append(s)
   if si!=ei:
    t=ds/(ds-de);p.append((s[0]+t*(e[0]-s[0]),s[1]+t*(e[1]-s[1])))
 return p

def clip_native_triangles(triangles,polygon,holes=()):
 if holes:
  from .native_planar import clip
  return clip(triangles,polygon,holes)
 b=basis(polygon);parts=triangulate([local(p,b) for p in polygon]);result=[]
 for index,triangle in enumerate(triangles):
  subject=[local(p,b) for p in triangle]
  for part in parts:
   p=intersect_convex(subject,part)
   for i in range(1,len(p)-1):
    tri=[p[0],p[i],p[i+1]]
    if abs(signed_area(tri))>1e-10:result.append((index,tuple(world(q,b) for q in tri)))
 return result
