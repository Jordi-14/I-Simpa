"""Check captured cut-grid geometry against its frozen measurement support."""
import math


def cut_grid_error(node, triangles):
    if node is None or node.tag != 'recepteur_surfacique_coupe':
        return None
    point = lambda prefix: [float(node.get(prefix+a)) for a in 'xyz']
    a,b,c = [point(prefix) for prefix in 'abc']
    u,v = [[p[i]-b[i] for i in range(3)] for p in (c,a)]
    dot = lambda x,y:sum(p*q for p,q in zip(x,y))
    cross = lambda x,y:[x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]]
    normal=cross(u,v);expected=math.sqrt(dot(normal,normal));uu,vv,uv=dot(u,u),dot(v,v),dot(u,v);det=uu*vv-uv*uv
    if expected<=1e-12 or not triangles:return 'Captured receiving-plane support is empty or degenerate.'
    areas=[];seen=set()
    for tri in triangles:
        key=tuple(sorted(tuple(round(x,6) for x in p) for p in tri))
        if key in seen:return 'Captured cut-grid geometry contains duplicate triangles.'
        seen.add(key)
        for p in tri:
            d=[p[i]-b[i] for i in range(3)]
            s=(dot(d,u)*vv-dot(d,v)*uv)/det;t=(dot(d,v)*uu-dot(d,u)*uv)/det
            if abs(dot(d,normal))/expected>1e-4 or min(s,t)<-1e-4 or max(s,t)>1+1e-4:
                return 'Captured cut-grid triangles leave the frozen receiving plane.'
        x,y,z=tri;n=cross([y[i]-x[i] for i in range(3)],[z[i]-x[i] for i in range(3)]);areas.append(math.sqrt(dot(n,n))/2)
    mean=expected/len(areas)
    if abs(sum(areas)-expected)>max(1e-6,expected*1e-4) or any(abs(area-mean)>max(1e-7,mean*1e-3) for area in areas):
        return 'Captured cut-grid triangles do not preserve the frozen receiving area and uniform native cells; rerun with the corrected engine.'
    return None
