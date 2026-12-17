"""One Python study session owning scenario documents, history and definitions."""
from __future__ import annotations
import copy,json,uuid
from .contracts import CommandStack,EditCommand,ValidationError,SelectionModel
from .model import ProjectDocument,NS
WB='{'+NS+'}'
INDEX='workbench/study.json'
def report_member(prefix,report_id):return prefix+'workbench/reports/'+__import__('hashlib').sha256(report_id.encode()).hexdigest()+'.html'
FEATURE='native-study-v1'

def _managed(relative):return relative.startswith(('workbench/scenarios/','workbench/reports/')) or relative==INDEX

def inputs(doc):
 return {n:b for n,b in doc.archive_members().items() if not _managed(n[len(doc.base_prefix):]) and n!=doc.base_prefix+'workbench/native-web-runs.json' and not n.startswith(doc.base_prefix+'report/spps/native-web/') and n!=doc.base_prefix+'workbench/recovery.json'}

class ScenarioCommands:
 def __init__(self,study,did):self.study=study;self.did=did
 @property
 def changed(self):return self.study.history.changed
 @property
 def dirty(self):return self.study.history.dirty or self.study.recovered or self.study.run_version!=self.study.saved_run_version
 @property
 def undo_label(self):return self.study.history.undo_label
 @property
 def redo_label(self):return self.study.history.redo_label
 def execute(self,command):
  def call(fn):self.study.activate(self.did);fn()
  self.study.history.execute(EditCommand(command.label,lambda:call(command.apply),lambda:call(command.revert)))
 def transaction(self,label):return self.study.history.transaction(label)
 def undo(self):self.study.history.undo()
 def redo(self):self.study.history.redo()
 def mark_clean(self):
  self.study.history.mark_clean();self.study.recovered=False;self.study.saved_run_version=self.study.run_version
  for did in self.study.scenarios:
   self.study.service.documents[did]._recovered=False

class Study:
 def __init__(self,service,did,doc):
  self.service=service;self.id=str(uuid.uuid4());self.active=did;self.scenarios={};self.comparisons=[];self.reports=[];self.run_visibility={};self.run_version=0;self.saved_run_version=0;self.report_assets={};self.saved_path=doc.saved_path;self.recovered=doc._recovered;self.history=doc.commands
  # Commands already applied during initial room creation still belong to Baseline.
  for i,c in enumerate(self.history._commands):
   def wrap(fn):
    def run():self.activate(did);fn()
    return run
   self.history._commands[i]=EditCommand(c.label,wrap(c.apply),wrap(c.revert))
  self.retained={n:b for n,b in doc.archive_members().items() if n==doc.base_prefix+'workbench/native-web-runs.json' or n.startswith(doc.base_prefix+'report/spps/native-web/')}
 def add(self,did,doc,name,parent=None):
  self.scenarios[did]={'id':doc.scenario_id,'name':name,'documentId':did,'parentId':parent};self.service.document_studies[did]=self;doc._native_study=self;doc.commands=ScenarioCommands(self,did);doc.changed=doc.commands.changed
 def activate(self,did):
  if did not in self.scenarios:return
  self.active=did;self.service.active_document_id=did
 def dto(self):
  return {'sessionId':self.id,'activeScenarioId':self.service.documents[self.active].scenario_id,'scenarios':list(self.scenarios.values()),'comparisons':copy.deepcopy(self.comparisons),'reports':copy.deepcopy(self.reports),'runVisibility':[{'jobId':jid,'state':state} for jid,state in sorted(self.run_visibility.items())]}

def ensure(service,did):
 if not hasattr(service,'document_studies'):service.document_studies={}
 if did in service.document_studies:return service.document_studies[did]
 doc=service.documents[did];members=doc.archive_members();raw=members.get(doc.base_prefix+INDEX);catalog=json.loads(raw) if raw else None
 if catalog is not None:
  if catalog.get('schema')!=1 or not isinstance(catalog.get('scenarios'),list) or not 1<=len(catalog['scenarios'])<=100:raise ValidationError('Unsupported native study inventory')
  ids=[r['id'] for r in catalog['scenarios']]
  if len(set(ids))!=len(ids) or doc.scenario_id not in ids:raise ValidationError('Invalid native scenario identities')
 study=Study(service,did,doc)
 records=catalog['scenarios'] if catalog else [{'id':doc.scenario_id,'name':'Baseline'}]
 for r in records:
  if r['id']==doc.scenario_id:case=doc;case_did=did
  else:
   case_members={name:members[target] for name,target in r['members'].items()}
   case=ProjectDocument(doc.source_path,case_members,{},r['documentMember']);case_did=str(uuid.uuid4())
   if case.project_id!=doc.project_id or case.scenario_id!=r['id']:raise ValidationError('Scenario inventory/document identities disagree')
   service.documents[case_did]=case;service.revisions[case_did]=service.revisions[did];service.selection_revision[case_did]=0;service.origins[case_did]=service.origins[did]
   case.container_format=doc.container_format;case.saved_path=doc.saved_path;case._original_imports=doc._original_imports
   case._container_manifest_extra=copy.deepcopy(r.get('manifestExtra',{}));case._container_member_extra=copy.deepcopy(r.get('memberExtra',{}));case._container_opaque={name:members[target] for name,target in r.get('opaque',{}).items()}
  study.add(case_did,case,r['name'],r.get('parentId'))
 study.comparisons=copy.deepcopy(catalog.get('comparisons',[])) if catalog else [];study.reports=copy.deepcopy(catalog.get('reports',[])) if catalog else []
 for report in study.reports:
  name=report_member(doc.base_prefix,report['id'])
  if name not in members or __import__('hashlib').sha256(members[name]).hexdigest()!=report.get('htmlSha256'):raise ValidationError('Saved report asset is missing or changed')
  study.report_assets[report['id']]=members[name]
 study.run_visibility=copy.deepcopy(catalog.get('runVisibility',{})) if catalog else {}
 study.activate(did)
 return study

def bundle(service,did):
 study=ensure(service,did);active=service.documents[did]
 if len(study.scenarios)==1 and not study.comparisons and not study.reports and not study.run_visibility and next(iter(study.scenarios.values()))['name']=='Baseline':return active.archive_members()
 members=inputs(active);members.update(study.retained);records=[]
 for case_did,r in study.scenarios.items():
  doc=service.documents[case_did];record={k:r[k] for k in ('id','name','parentId')};record['documentMember']=doc.project_xml_member;record['members']={};prefix=active.base_prefix+'workbench/scenarios/'+r['id']+'/members/'
  for name,data in inputs(doc).items():
   target=name if case_did==did else prefix+name;members[target]=data;record['members'][name]=target
  record['manifestExtra']=doc._container_manifest_extra;record['memberExtra']=doc._container_member_extra;record['opaque']={}
  for name,data in doc._container_opaque.items():
   target=active.base_prefix+'workbench/scenarios/'+r['id']+'/opaque/'+name;members[target]=data;record['opaque'][name]=target
  records.append(record)
 catalog={'schema':1,'activeScenarioId':active.scenario_id,'scenarios':records,'comparisons':study.comparisons,'reports':study.reports,'runVisibility':study.run_visibility}
 for report_id,data in study.report_assets.items():members[report_member(active.base_prefix,report_id)]=data
 members[active.base_prefix+INDEX]=(json.dumps(catalog,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
 return members

def after_command(service,op,result):
 if op=='project.open':return result # Open already returns the registered study snapshot.
 if not isinstance(result,dict) or 'context' not in result or 'entities' not in result or 'geometry' not in result:return result
 did=result['context']['documentId'];study=ensure(service,did);revision=max(service.revisions[d] for d in study.scenarios)
 for d in study.scenarios:service.revisions[d]=revision
 return service.snapshot(did)

def duplicate(service,did,name):
 from .authoring import label
 study=ensure(service,did);name=label(name)
 if len(study.scenarios)>=100:raise ValidationError('The study has reached its 100-scenario limit')
 if any(r['name'].casefold()==name.casefold() for r in study.scenarios.values()):raise ValidationError('Choose a unique scenario name')
 old=service.documents[did];new_id=str(uuid.uuid4());case_did=str(uuid.uuid4());members=inputs(old)
 case=ProjectDocument(old.source_path,members,{},old.project_xml_member);case.root.set(WB+'scenario_id',new_id);case.scenario_id=new_id;case.selection=SelectionModel(case.project_id,new_id,validator=case._validate_selection_ref)
 # Entity UUIDs establish lineage; scenario-qualified references are rebuilt from XML.
 case._nodes.clear();case._node_ids.clear();case._parents={c:p for p in case.root.iter() for c in p};case._index_entities();case._load_library(None)
 case.container_format=old.container_format;case._original_imports=old._original_imports;case._container_manifest_extra=copy.deepcopy(old._container_manifest_extra);case._container_member_extra=copy.deepcopy(old._container_member_extra);case._container_opaque=old._container_opaque.copy();case.saved_path=study.saved_path
 record={'id':new_id,'name':name,'documentId':case_did,'parentId':old.scenario_id}
 def apply():
  service.documents[case_did]=case;service.revisions[case_did]=service.revisions[did];service.selection_revision[case_did]=0;service.origins[case_did]=service.origins[did];study.add(case_did,case,name,old.scenario_id);study.activate(case_did)
 def revert():
  study.activate(did);study.scenarios.pop(case_did,None);service.document_studies.pop(case_did,None);service.documents.pop(case_did,None)
 old.commands.execute(EditCommand('Duplicate scenario',apply,revert));study.activate(case_did);service.revisions[case_did]+=1
 return service.snapshot(case_did)

def dispatch(service,c,did,doc):
 op,args=c['op'],c['args'];study=ensure(service,did)
 if op=='scenario.list':return study.dto()
 if op=='scenario.activate':
  target=next((d for d,r in study.scenarios.items() if r['id']==args['scenarioId']),None)
  if target is None:raise ValidationError('Scenario is no longer available')
  study.activate(target);return service.snapshot(target)
 if op=='scenario.duplicate':return duplicate(service,did,args['name'])
 if op=='scenario.rename':
  target=next((r for r in study.scenarios.values() if r['id']==args['scenarioId']),None)
  if target is None:raise ValidationError('Scenario is no longer available')
  from .authoring import label
  name=label(args['name']);old=target['name']
  if any(r is not target and r['name'].casefold()==name.casefold() for r in study.scenarios.values()):raise ValidationError('Choose a unique scenario name')
  doc.commands.execute(EditCommand('Rename scenario',lambda:target.update(name=name),lambda:target.update(name=old)))
 elif op in ('comparison.save','report.save'):
  definition=copy.deepcopy(args['definition'])
  from .authoring import label
  definition['name']=label(definition['name'])
  specs=[definition] if op=='comparison.save' else [definition['comparison']]+definition.get('sections',[])
  for spec in specs:
   for run_id in (spec['referenceRunId'],spec['alternativeRunId']):
    if run_id not in service.jobs or service.jobs[run_id]['dto']['capture']['context']['projectId']!=doc.project_id:raise ValidationError('Saved study definitions require captures from this project')
  key='comparisons' if op=='comparison.save' else 'reports';records=getattr(study,key);old=copy.deepcopy(records);old_assets=study.report_assets.copy();new_assets=old_assets.copy()
  if op=='report.save':
   from .native_reporting import render
   from hashlib import sha256
   definition['htmlSha256']=None;data=render(service,definition,did);definition['htmlSha256']=sha256(data).hexdigest();new_assets[definition['id']]=data
  next_records=[r for r in records if r['id']!=definition['id']]+[definition]
  if len(next_records)>100:raise ValidationError('The study has reached its saved-definition limit')
  def apply():setattr(study,key,next_records);study.report_assets=new_assets
  def revert():setattr(study,key,old);study.report_assets=old_assets
  doc.commands.execute(EditCommand('Save '+key[:-1],apply,revert))
 else:raise ValidationError('Unknown study operation')
 service.revisions[did]+=1;return service.snapshot(did)

READ_ONLY={'scenario.list'}
MUTATIONS={'scenario.activate','scenario.duplicate','scenario.rename','comparison.save','report.save'}
OPS=READ_ONLY|MUTATIONS

def validate_catalog(members,key,project_id,scenario_id):
 from .project_format import safe_name
 from .model import _parse_xml
 catalog=json.loads(members[key]);records=catalog.get('scenarios',[])
 if catalog.get('schema')!=1 or catalog.get('activeScenarioId')!=scenario_id or not isinstance(records,list) or not 1<=len(records)<=100:raise ValidationError('Invalid native study inventory')
 visibility=catalog.get('runVisibility',{})
 if not isinstance(visibility,dict) or len(visibility)>1000 or any(not isinstance(k,str) or v not in ('visible','archived','removed') for k,v in visibility.items()):raise ValidationError('Invalid run visibility inventory')
 ids=[]
 for r in records:
  sid=str(uuid.UUID(r['id']));ids.append(sid)
  if not isinstance(r.get('name'),str) or not r['name'].strip() or len(r['name'])>256:raise ValidationError('Invalid scenario name')
  mapping=r.get('members')
  if not isinstance(mapping,dict) or not mapping:raise ValidationError('Missing scenario assets')
  for name,target in mapping.items():
   safe_name(name);safe_name(target)
   if target not in members:raise ValidationError('Missing scenario asset: '+name)
  xml_member=r['documentMember'];safe_name(xml_member)
  root=_parse_xml(members[mapping[xml_member]])
  if root.get(WB+'project_id')!=project_id or root.get(WB+'scenario_id')!=sid:raise ValidationError('Scenario document identities disagree')
  for target in r.get('opaque',{}).values():
   safe_name(target)
   if target not in members:raise ValidationError('Missing opaque scenario asset')
 if len(set(ids))!=len(ids) or scenario_id not in ids:raise ValidationError('Duplicate or missing scenario identities')
 if len({r['name'].casefold() for r in records})!=len(records):raise ValidationError('Duplicate scenario names')
 from .wire_contract import validate
 for definition in catalog.get('comparisons',[]):validate(definition,'ComparisonDefinition')
 for definition in catalog.get('reports',[]):
  validate(definition,'ReportDefinition')
  name=report_member(key[:-len(INDEX)],definition['id'])
  if name not in members or __import__('hashlib').sha256(members[name]).hexdigest()!=definition.get('htmlSha256'):raise ValidationError('Saved report integrity mismatch')
 return catalog


def replace_session(service,did,document):
 old=ensure(service,did);origin=service.origins[did];revision=max(service.revisions[d] for d in old.scenarios)+1
 for case_did in list(old.scenarios):
  service.documents.pop(case_did,None);service.document_studies.pop(case_did,None)
 new_did=did;service.documents[new_did]=document;service.revisions[new_did]=revision;service.selection_revision[new_did]=0;service.origins[new_did]=origin;service.active_document_id=new_did;ensure(service,new_did);service.restore_runs(document);return service.snapshot(new_did)
