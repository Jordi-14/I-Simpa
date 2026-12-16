"""Versioned passive SPPS cell domains, independent of display triangulation."""
import hashlib,json,math,subprocess
from functools import lru_cache
from .contracts import ValidationError
from .mapping_polygon import sub,dot,cross
from .native_planar import polygon,geometry_library

ESTIMATOR='spps-polygon-area-v1'
LEGACY='legacy-cover-grid-clipped-v2'
WB='{urn:isimpa:workbench:1}'

def estimator(node):
    value=node.get(WB+'sampling_estimator',LEGACY)
    if value not in (ESTIMATOR,LEGACY):raise ValidationError('Unsupported receiving estimator: '+value)
    return value

def cells(points,holes,a,b,c,resolution):
    domain,_=polygon(points,holes)
    if not math.isfinite(resolution) or resolution<=0:raise ValidationError('Mapping resolution must be positive')
    bc,ba=sub(c,b),sub(a,b);lu,lv=math.sqrt(dot(bc,bc)),math.sqrt(dot(ba,ba));area_scale=math.sqrt(dot(cross(bc,ba),cross(bc,ba)))
    if min(lu,lv,area_scale)<1e-10:raise ValidationError('Mapping frame is degenerate')
    # The core uses float32 geometry; send explicit dimensions to avoid a ceil
    # disagreement at exact resolution multiples. The domain uses physical m².
    nu,nv=math.ceil(lu/resolution),math.ceil(lv/resolution)
    if nu*nv>100000:raise ValidationError('Polygon grid exceeds the 100,000-cell budget')
    s=geometry_library()
    def uv(p):
        q=sub(p,b);aa,cc,ac=dot(bc,bc),dot(ba,ba),dot(bc,ba);det=aa*cc-ac*ac
        return ((dot(q,bc)*cc-dot(q,ba)*ac)/det,(dot(q,ba)*aa-dot(q,bc)*ac)/det)
    shape=s.Polygon([uv(p)for p in points],[[uv(p)for p in h]for h in holes])
    if not shape.is_valid or shape.area<=0:raise ValidationError('Invalid polygon sampling domain')
    if not s.box(-1e-7,-1e-7,1+1e-7,1+1e-7).covers(shape):raise ValidationError('Receiving domain lies outside its calculation frame')
    result=[]
    for row in range(nu):
        for col in range(nv):
            clipped=shape.intersection(s.box(row/nu,col/nv,(row+1)/nu,(col+1)/nv))
            if clipped.area*area_scale<=1e-12:continue
            pieces=[]
            for part in s.get_parts(clipped):
                if part.geom_type!='Polygon' or part.area<=0:continue
                for tri in s.get_parts(s.constrained_delaunay_triangles(part)):
                    if not part.covers(tri):raise ValidationError('Polygon cell triangulation crossed its domain')
                    pieces.append([list(p)for p in list(tri.exterior.coords)[:3]])
            if not pieces:raise ValidationError('Nonempty sampling cell has no triangles')
            result.append({'row':row,'col':col,'id':f'grid-{row}-{col}','areaM2':clipped.area*area_scale,'trianglesUV':pieces})
    total=sum(x['areaM2']for x in result)
    if not result or abs(total-domain.area)>max(1e-8,domain.area*1e-8):raise ValidationError('Receiving cells do not preserve domain area')
    if sum(len(x['trianglesUV'])for x in result)>100000:raise ValidationError('Polygon triangulation exceeds the 100,000-piece budget')
    return {'estimatorId':ESTIMATOR,'version':1,'gridU':nu,'gridV':nv,'areaM2':total,'cells':result}

def write_config(receiver,metadata,definition):
    import xml.etree.ElementTree as ET
    receiver.set('estimator',ESTIMATOR)
    sampling=ET.SubElement(receiver,'polygon_sampling',version='1',grid_u=str(definition['gridU']),grid_v=str(definition['gridV']),area=repr(definition['areaM2']))
    for cell in definition['cells']:
        node=ET.SubElement(sampling,'cell',row=str(cell['row']),col=str(cell['col']),area=repr(cell['areaM2']))
        for tri in cell['trianglesUV']:ET.SubElement(node,'triangle',**{axis+str(i):repr(p[j])for i,p in enumerate(tri)for j,axis in enumerate(('u','v'))})
    metadata.set('estimator',ESTIMATOR);metadata.set('sampling',json.dumps(definition,separators=(',',':'),sort_keys=True))

def validate_sources(config):
    # Crossing density divided by incidence cosine has no defined direct-field
    # estimate when an emitter lies exactly in the measurement plane.
    if config.find('simulation').get('surf_receiv_method')!='1':return
    for receiver in config.findall('recepteurss/*'):
        if receiver.get('estimator')!=ESTIMATOR:continue
        a,b,c=[[float(receiver.get(p+axis))for axis in 'xyz']for p in 'abc'];normal=cross(sub(a,b),sub(c,b));length=math.sqrt(dot(normal,normal))
        for source in config.findall('sources/source'):
            xyz=[float(source.get(k))for k in 'xyz']
            if abs(dot(normal,sub(xyz,b)))<=1e-5*length:
                raise ValidationError(f"Source '{source.get('name','Source')}' is coplanar with SPPS pressure mapping '{receiver.get('name','Mapping')}'. Crossing-based pressure sampling cannot resolve this direct grazing field. Separate the source and plane, or use another calculation method.")

@lru_cache(maxsize=32)
def engine_capabilities(path,sha):
    try:
        p=subprocess.run([path,'--capabilities'],capture_output=True,text=True,timeout=10)
        info=json.loads(p.stdout)
        return info if p.returncode==0 and isinstance(info,dict)else {}
    except subprocess.TimeoutExpired as error:raise ValidationError('SPPS capability check timed out; retry after the engine finishes its first launch') from error
    except OSError as error:raise ValidationError('SPPS capabilities could not be queried: '+str(error)) from error
    except ValueError:return {}

def require_engine(config,engine):
    if any(n.get('estimator')==ESTIMATOR for n in config.findall('recepteurss/*')):
        caps=engine_capabilities(str(engine),hashlib.sha256(engine.read_bytes()).hexdigest())
        if ESTIMATOR not in caps.get('receiverEstimators',[]):raise ValidationError('This SPPS binary lacks polygon-aware sampling v1. Use a capable engine or explicitly retain the legacy estimator.')

def upgrade(doc,ids,target=ESTIMATOR):
    from .contracts import EntityKind
    ids=doc._editable_ids(ids)
    if target not in (ESTIMATOR,LEGACY):raise ValidationError('Unknown receiver sampling estimator')
    deltas=[]
    for eid in ids:
        node=doc.node_for(eid)
        if doc.entity(eid).ref.kind!=EntityKind.SURFACE_RECEIVER or not node.get(WB+'mapping_polygon'):raise ValidationError('Choose planar receiving polygons')
        polygon(json.loads(node.get(WB+'mapping_polygon')),json.loads(node.get(WB+'mapping_holes','[]')))
        deltas.append((node,WB+'sampling_estimator',node.get(WB+'sampling_estimator'),target))
    if not deltas:raise ValidationError('Choose receiving polygons')
    doc._execute_deltas('Change receiving estimator; new calculation required',deltas)

def decode_result(receiver,metadata,triangles,band_rows):
    """Validate emitted pieces; return one row per physical measurement cell."""
    if metadata is None:raise ValidationError('Polygon capture lacks its frozen measurement metadata')
    definition=json.loads(metadata.get('sampling','{}'))
    if definition.get('estimatorId')!=ESTIMATOR or definition.get('version')!=1:raise ValidationError('Captured polygon sampling definition is unavailable')
    a,b,c=[[float(receiver.get(p+axis))for axis in 'xyz']for p in 'abc'];bc,ba=sub(c,b),sub(a,b)
    samples=[];owners=[];source_faces=[];drawing=[];index=0
    for cell_index,cell in enumerate(definition['cells']):
        source_faces.append(index)
        for piece in cell['trianglesUV']:
            expected=[[b[i]+uv[0]*bc[i]+uv[1]*ba[i]for i in range(3)]for uv in piece]
            if index>=len(triangles) or any(abs(x-y)>1e-4 for p,q in zip(triangles[index],expected)for x,y in zip(p,q)):raise ValidationError('Native polygon pieces differ from frozen measurement geometry')
            if any(row[index]!=row[source_faces[-1]]for row in band_rows):raise ValidationError('A physical cell has inconsistent native display-piece responses')
            edge1,edge2=sub(expected[1],expected[0]),sub(expected[2],expected[0])
            if dot(cross(edge1,edge2),cross(edge1,edge2))>0:
                owners.append(cell_index);drawing.append(expected)
            index+=1
        samples.append(cell['id'])
    if index!=len(triangles):raise ValidationError('Native polygon output has unexpected triangles')
    if set(owners)!=set(range(len(samples))):raise ValidationError('A retained measurement cell has no resolvable drawing geometry')
    measurement={'estimatorId':ESTIMATOR,'version':1,'domainAreaM2':definition['areaM2'],'cellAreasM2':[c['areaM2']for c in definition['cells']],'sourceFaceIndices':source_faces}
    return samples,owners,source_faces,measurement,drawing
