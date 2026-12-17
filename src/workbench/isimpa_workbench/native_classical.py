"""Classical-theory execution through the shared frozen native job supervisor."""
from pathlib import Path
import copy,json,xml.etree.ElementTree as ET
from .contracts import ValidationError
from .authoring import additions,allocator,template
from .fresh_preparation import prepare_fresh
from .execution import _method
from .model import ProjectDocument
from .native_service import reference,digest,canonical,identity
from .native_study import inputs,ensure
from .calculation_scope import current

def ensure_configuration(service,did):
 doc=service.documents[did]
 if doc.root.find('Core/tc') is None:
  n=copy.deepcopy(template('classical'));allocator(doc)(n);additions(doc,[(doc.root.find('Core'),n)],label_text='Add classical theory configuration');return True
 return False

def submit(service,did):
 doc=service.documents[did]
 from .native_room import spaces
 if len(spaces(doc)[1])>1:raise ValidationError('Classical diffuse-field theory requires one acoustic space. Use a single-space project; independently enclosed rooms do not share one statistical RT.')
 from .native_extensions import hook
 hook(service,did,'before_run')
 if ensure_configuration(service,did):service.revisions[did]+=1
 scope=current(doc);ctx=service.context(did);source_method=service.method(doc) if any(doc.node_for(e.ref.entity_id).tag=='spps' for e in doc.entities() if e.ref.kind.value=='method') else doc.entity(doc._node_ids[_method(doc.root,'ctr')]);bands=[k for k,p in source_method.properties.items() if k.startswith('bands.') and p.value is True]
 if not bands:raise ValidationError('Select supported calculation bands first')
 executable=service.engine.parent.parent/('ctr/classicalTheory.exe' if __import__('os').name=='nt' else 'ctr/classicalTheory')
 if not executable.is_file():raise ValidationError('The compiled classicalTheory engine is unavailable')
 frozen=ProjectDocument(doc.source_path,inputs(doc),doc._infos,doc.project_xml_member);method=frozen.entity(frozen._node_ids[_method(frozen.root,'ctr')]);frozen.configure_method(method.ref,{k:k in bands for k in method.properties if k.startswith('bands.')})
 snapshot,stages=prepare_fresh(frozen,executable,service.storage/'runs',service.mesher,source_ids=set(scope['sourceIds']),receiver_ids=set(scope['receiverIds']),method_id='ctr');directory=snapshot.directory;mapping=json.loads((directory/'entity-map.json').read_text());config=ET.parse(directory/'config.xml').getroot();norm=copy.deepcopy(config);norm.attrib.pop('workingdirectory',None);geo=service.geometry(doc)['geometryHash'];ih=digest(canonical({'config':digest(ET.tostring(norm)),'geometry':geo,'mesh':{a.relative_path:a.sha256 for a in snapshot.artifacts if a.relative_path in ('mesh.cbin','tetramesh.mbin','preparation.json')}}));mh=digest(ET.tostring(config.find('surface_absorption_enum')));sh=digest(ET.tostring(config.find('sources')));effective={'configurationId':'native-ctr','capabilityId':'native-ctr','capabilityVersion':'fresh-native-v1','methodId':'ctr','outputIds':['classical_results'],'effectiveBandIds':['band-'+k[6:] for k in bands],'excludedBandIds':[],'sourceIds':scope['sourceIds'],'receiverIds':scope['receiverIds'],'settings':[],'outputScopes':[{'outputId':'classical_'+domain,'receiverDomain':domain,'receiverIds':[e.ref.entity_id for e in frozen.entities() if e.ref.entity_id in scope['receiverIds'] and e.ref.kind.value in kinds]} for domain,kinds in [('point',['point_receiver']),('surface_samples',['surface_receiver'])] if any(e.ref.entity_id in scope['receiverIds'] and e.ref.kind.value in kinds for e in frozen.entities())]}
 effective['outputIds']=[o['outputId'] for o in effective['outputScopes']]
 request={'requestId':identity(),'context':ctx,'requestedBandIds':effective['effectiveBandIds'],'methods':[{k:v for k,v in effective.items() if k in ('configurationId','capabilityId','capabilityVersion','outputIds','sourceIds','receiverIds','settings')}]};capture={'scenarioName':ensure(service,did).scenarios[did]['name'],'runId':snapshot.run_id,'context':ctx,'inputHash':ih,'geometryHash':geo,'materialsHash':mh,'sourcesHash':sh,'request':request,'bandAxis':service.axis([int(k[6:]) for k in bands]),'effectiveMethods':[effective],'executableHash':snapshot.executable_sha256,'runtimeIdentity':snapshot.runtime_identity,'artifacts':[service.asset(directory/a.relative_path,'engine_input') for a in snapshot.artifacts],'provenance':service.provenance(hashes=[snapshot.executable_sha256],notes=['Actual compiled classicalTheory execution using current inputs and fresh meshing. Original tables and direct/Sabine/Eyring maps remain in the result catalog.'])}
 dto={'jobId':snapshot.run_id,'runId':snapshot.run_id,'state':'queued','sequence':0,'capture':capture,'progress':None,'message':'Queued for classical theory','datasetIds':[],'failureCode':None,'parentJobId':None};job={'dto':dto,'directory':directory,'snapshot':snapshot,'method':effective,'receiverMap':mapping['point_receivers'],'receivers':{e.ref.entity_id:tuple(e.properties['position.'+a].value for a in 'xyz') for e in frozen.entities() if e.ref.kind.value=='point_receiver'}};from .wire_contract import validate;validate(dto,'Job');service.jobs[snapshot.run_id]=job;service._persist_job(job);service.supervisor.submit(snapshot,stages);ensure(service,did).run_version+=1;service.emit('job.changed',dto);return copy.deepcopy(dto)


def read_results(service, job):
 """Adopt all three actual steady-field surface outputs independently."""
 from .native_service import digest
 from .wire_contract import validate
 cfg=ET.parse(job['directory']/'config.xml').getroot();sim=cfg.find('simulation');sim.set('surf_receiv_method','0')
 output=json.loads((job['directory']/'outputs.json').read_text());checks={r['relative_path']:r['sha256'] for r in output['artifacts']};results=[]
 paths={'direct':sim.get('direct_recepteurSOutputName',''),'sabine':sim.get('sabine_recepteurSOutputName',''),'eyring':sim.get('eyring_recepteurSOutputName','')}
 # Directory labels are produced by the compiled engine configuration, with
 # legacy English names used only if that config omits the optional attribute.
 for variant,folder in paths.items():
  chosen={name:sha for name,sha in checks.items() if folder.replace(chr(92),'/').strip('/') in Path(name).parts and name.endswith('.csbin')}
  if not chosen:continue
  sim.set('direct_calc','1' if variant=='direct' else '0')
  for old_id,record in service.read_surface_results(job,cfg,chosen):
   d=record['descriptor'];identity='dataset-'+digest((old_id+':ctr:'+variant).encode());d['datasetId']=identity
   if d['kind']!='unavailable':
    d['quantity']['quantityId']='native.ctr.'+variant+'_intensity';d['provenance']['producer']='Native classicalTheory';d['provenance']['notes']+=[f'Actual classicalTheory {variant} steady-field output. Native W/m² samples; reference 1 pW/m². This is not a simulated decay response.','Classical mapping retains its covering-grid estimator. The SPPS polygon-crossing estimator applies only to SPPS runs.']
   validate(d,'Dataset');results.append((identity,record))
 from .native_scalar_results import classical_tables
 results.extend(classical_tables(service,job,cfg,checks))
 if not results:
  identity='dataset-'+job['dto']['runId']+'-classical';d={'datasetId':identity,'runId':job['dto']['runId'],'kind':'unavailable','reason':'This classical run contains point/global tables only. Open Result catalog for the actual retained tables.','provenance':service.provenance(hashes=[job['dto']['capture']['inputHash']])};results.append((identity,{'descriptor':d,'rows':[]}))
 for identity,record in results:service.datasets[identity]=record
 job['readyIds']=[identity for identity,record in results]
