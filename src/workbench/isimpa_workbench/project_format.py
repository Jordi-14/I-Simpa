"""Versioned .isimpa container around the single authoritative native document.

Content-addressed objects retain logical archive members and explicit imported
originals. No legacy projet_config.xml is exposed at the outer container root.
"""
from pathlib import Path, PurePosixPath
import hashlib,json,os,tempfile,zipfile
from .contracts import ValidationError
FORMAT='org.isimpa.project'
VERSION=1
SUPPORTED=frozenset({'air-region-roles-v1','reviewed-cad-revisions-v1','first-order-specular-v1','source-processing-v1','coherent-direct-v1','polygon-sampling-v1','native-document-v1','captured-runs-v1','cad-lineage-v1','receiving-polygons-v1','legacy-grid-clipping-v2','receiving-holes-v1','surface-activation-v1','detached-regions-v1','native-appearance-v1','method-instances-v1','orientation-modes-v1','python-tools-v1','derived-tables-v1','calculation-scope-v1','native-study-v1'})
MAX_TOTAL=2*1024**3
MAX_MEMBER=512*1024**2

def digest(data):return hashlib.sha256(data).hexdigest()
def safe_name(name):
 if not isinstance(name,str) or not name or '\\' in name or ':' in name or '\x00' in name:raise ValidationError('Invalid project member name')
 p=PurePosixPath(name)
 if p.is_absolute() or '..' in p.parts or name!=(str(p)+'/' if name.endswith('/') else str(p)):raise ValidationError('Unsafe project member path')
 return name

def encode(members,document_member,project_id,scenario_id,name,originals=(),manifest_extra=None,member_extra=None):
 objects={}
 def ref(data):
  sha=digest(data);objects['objects/'+sha]=data;return {'sha256':sha,'bytes':len(data),'object':'objects/'+sha}
 records=[{**(member_extra or {}).get(k,{}),'name':safe_name(k),**ref(v)} for k,v in sorted(members.items())]
 original_records=[{**o.get('metadata',{}),'name':o['name'],'role':o.get('role','legacy_input'),**ref(o['data'])} for o in originals]
 features=['native-document-v1','air-region-roles-v1']
 if any('coherent-early'in k or b'coherent_early'in v for k,v in members.items()if k.endswith(('.xml','.json'))):features.append('first-order-specular-v1')
 if any(b'source_processing' in v for k,v in members.items()if k.endswith('.xml')):features.append('source-processing-v1')
 if any('coherent-direct'in k or b'coherent_direct'in v for k,v in members.items()if k.endswith(('.xml','.json'))):features.append('coherent-direct-v1')
 if any(k.endswith('workbench/settings/registered-tools.json') for k in members):features.append('python-tools-v1')
 if any('/report/User tables/' in k for k in members):features.append('derived-tables-v1')
 if any('native-web-runs.json' in k for k in members):features.append('captured-runs-v1')
 xml=members[document_member]
 if b'orientation_mode' in xml:features.append('orientation-modes-v1')
 if b'active_spps' in xml or b'active_tc' in xml:features.append('method-instances-v1')
 if b'calculation_scope' in xml:features.append('calculation-scope-v1')
 if any(n.endswith('/workbench/study.json') or n=='workbench/study.json' for n in members):features.append('native-study-v1')
 if any(n.get('{urn:isimpa:workbench:1}appearance') is not None for n in __import__('xml.etree.ElementTree',fromlist=['fromstring']).fromstring(xml).iter()):features.append('native-appearance-v1')
 if b'region_triangles' in xml:features.append('detached-regions-v1')
 if b'surface_enabled' in xml:features.append('surface-activation-v1')
 if b'mapping_holes' in xml:features.append('receiving-holes-v1')
 if b'geometry_revision' in xml:features.append('reviewed-cad-revisions-v1')
 if b'cad_handle' in xml:features.append('cad-lineage-v1')
 if b'mapping_polygon' in xml:features+=['receiving-polygons-v1','legacy-grid-clipping-v2']
 if any(b'spps-polygon-area-v1' in data for name,data in members.items() if name.lower().endswith('.xml')):features.append('polygon-sampling-v1')
 manifest={**(manifest_extra or {}),'format':FORMAT,'schemaVersion':VERSION,'requiredFeatures':features,'documentMember':safe_name(document_member),'projectId':project_id,'scenarioId':scenario_id,'name':name,'members':records,'originals':original_records}
 objects['manifest.json']=(json.dumps(manifest,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
 return objects

def decode(outer):
 try:m=json.loads(outer['manifest.json'])
 except (ValueError,UnicodeError,KeyError) as e:raise ValidationError('Invalid .isimpa manifest') from e
 if not isinstance(m,dict) or m.get('format')!=FORMAT:raise ValidationError('Not an .isimpa project')
 if type(m.get('schemaVersion')) is not int or m.get('schemaVersion')!=VERSION:raise ValidationError('Unsupported .isimpa schema version; project was not opened')
 required=m.get('requiredFeatures')
 if not isinstance(required,list) or any(not isinstance(x,str) for x in required):raise ValidationError('Invalid required-feature manifest')
 if len(required)!=len(set(required)):raise ValidationError('Duplicate required feature')
 if set(required)-SUPPORTED:raise ValidationError('Unsupported required project features: '+', '.join(sorted(set(required)-SUPPORTED)))
 if 'native-document-v1' not in required:raise ValidationError('Missing native document feature declaration')
 def data(record):
  if not isinstance(record,dict):raise ValidationError('Invalid project object record')
  sha=record.get('sha256');size=record.get('bytes');key=record.get('object')
  if not isinstance(sha,str) or len(sha)!=64 or key!='objects/'+sha or type(size) is not int or not 0<=size<=MAX_MEMBER:raise ValidationError('Invalid project object identity')
  value=outer.get(key)
  if value is None or len(value)!=size or digest(value)!=sha:raise ValidationError('Project object integrity mismatch')
  return value
 records=m.get('members');orig=m.get('originals',[])
 if not isinstance(records,list) or not records or len(records)>100000 or not isinstance(orig,list) or len(orig)>1000:raise ValidationError('Invalid project member inventory')
 result={}
 if sum(r.get('bytes',0) for r in records+orig if isinstance(r,dict) and type(r.get('bytes')) is int)>MAX_TOTAL:raise ValidationError('Logical project exceeds expanded archive budget')
 for record in records:
  if not isinstance(record,dict):raise ValidationError('Invalid project member record')
  name=safe_name(record.get('name'))
  if name in result:raise ValidationError('Duplicate logical project member')
  result[name]=data(record)
 originals=[]
 for record in orig:
  if not isinstance(record,dict):raise ValidationError('Invalid original asset record')
  if not isinstance(record.get('name'),str) or not record['name'] or len(record['name'])>512:raise ValidationError('Invalid original asset name')
  originals.append({'name':record['name'],'role':record.get('role','legacy_input'),'data':data(record),'metadata':{k:v for k,v in record.items() if k not in ('name','role','bytes','sha256','object')}})
 member=safe_name(m.get('documentMember'))
 if member not in result:raise ValidationError('Missing authoritative project document')
 xml=result[member]
 if len(xml)>64*1024**2 or b'<!doctype' in xml.lower():raise ValidationError('Unsupported authoritative XML data')
 import xml.etree.ElementTree as ET
 try:root=ET.fromstring(xml)
 except ET.ParseError as error:raise ValidationError('Invalid authoritative project XML') from error
 namespace='{urn:isimpa:workbench:1}'
 if root.get(namespace+'project_id')!=m.get('projectId') or root.get(namespace+'scenario_id')!=m.get('scenarioId'):raise ValidationError('Project manifest/document identities disagree')
 study_key=(member.rsplit('/',1)[0]+'/' if '/' in member else '')+'workbench/study.json'
 if study_key in result:
  if 'native-study-v1' not in required:raise ValidationError('Missing native study feature declaration')
  from .native_study import validate_catalog
  validate_catalog(result,study_key,m['projectId'],m['scenarioId'])
 # Unknown container-level data is retained as opaque bytes on a later save.
 known={'manifest.json'}|{r['object'] for r in records+orig}
 return result,member,originals,{k:v for k,v in outer.items() if k not in known},m

def write(path,members,document_member,project_id,scenario_id,name,originals=(),opaque=None,manifest_extra=None,member_extra=None):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 payload=encode(members,document_member,project_id,scenario_id,name,originals,manifest_extra,member_extra)
 for k,v in (opaque or {}).items():
  safe_name(k)
  if k not in payload:payload[k]=v
 if sum(map(len,payload.values()))>MAX_TOTAL:raise ValidationError('Project exceeds expanded archive budget')
 fd,tmp=tempfile.mkstemp(prefix='.'+path.name+'.',suffix='.tmp',dir=path.parent);os.close(fd);staging=Path(tmp)
 try:
  with zipfile.ZipFile(staging,'w',zipfile.ZIP_DEFLATED,allowZip64=True) as z:
   for k,v in payload.items():z.writestr(k,v)
  with staging.open('r+b') as f:os.fsync(f.fileno())
  with zipfile.ZipFile(staging) as z:
   if z.testzip():raise ValidationError('Saved project failed CRC validation')
   checked={n:z.read(n) for n in z.namelist()};decode(checked)
  os.replace(staging,path)
  try:
   fd=os.open(path.parent,os.O_RDONLY)
   try:os.fsync(fd)
   finally:os.close(fd)
  except OSError:pass
 finally:staging.unlink(missing_ok=True)
