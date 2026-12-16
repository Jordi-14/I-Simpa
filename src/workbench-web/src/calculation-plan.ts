import {configurationBands,frequencyProblems,frequencyCapability,bandDefinition} from './frequency-capabilities';
import type {Project} from './domain';
export type ParameterValue=string|number|boolean;
export interface MethodConfiguration {id:string;method:string;label?:string;bands?:number[];settings:Record<string,ParameterValue>}
export interface OutputApproach {configurationId:string;origin:'automatic'|'explicit'|'legacy'}
export interface CalculationRequest {
 frequencySelection?:'shared';outputs:string[];sources:string[];receivers:string[];
 planVersion?:1;
 approaches?:Record<string,OutputApproach>;
 configurations?:Record<string,MethodConfiguration>;
 metricSettings?:{sti?:{standard:'IEC 60268-16:2020';noiseMasking:boolean;signalMasking:boolean}};
}
export interface PlannedRequest extends CalculationRequest {planVersion:1;approaches:Record<string,OutputApproach>;configurations:Record<string,MethodConfiguration>}
export const outputs=[
 {id:'direct',name:'Direct sound level',detail:'Coverage from sources to receivers, before room reflections.',family:'Sound levels',path:'Direct-field propagation or the direct contribution of an energy run',demo:true},
 {id:'total',name:'Total sound level',detail:'Direct and reflected energy throughout the room.',family:'Sound levels',path:'Room-energy transport or a declared statistical room-field estimate',demo:true},
 {id:'echogram',name:'Energy echogram',detail:'Arrival energy over time at individual point receivers.',family:'Time & room response',path:'Time-resolved energy at point receivers',demo:true},
 {id:'t20',name:'Reverberation time · T20',detail:'Decay estimate at receivers, with a valid fitting range.',family:'Time & room response',path:'Energy response and qualified decay fitting',demo:true},
 {id:'c50',name:'Speech clarity · C50',detail:'Ratio of early energy (first 50 ms) to late energy.',family:'Time & room response',path:'Energy response with the fixed 50 ms clarity definition',demo:true},
 {id:'c80',name:'Music clarity · C80',detail:'Early-to-late energy ratio with an 80 ms boundary.',family:'Time & room response',path:'C80 derivation is not connected to this prototype',demo:false},
 {id:'sti',name:'Speech intelligibility · STI',detail:'Speech transmission including room response and background noise.',family:'Intelligibility',path:'Versioned STI derivation, speech/noise inputs and qualified response or statistical model required',demo:false},
 {id:'phase',name:'Phase & transfer response',detail:'Phase, interference, comb filtering and delay alignment.',family:'Coherent sound',path:'Complex-pressure backend, signal groups, DSP and phase reference required',demo:false},
 {id:'coherent',name:'Coherent sound level',detail:'Interference between sources sharing a signal, including idealized arrays.',family:'Coherent sound',path:'Qualified complex-pressure backend and calibrated source models required',demo:false},
 {id:'modes',name:'Room modes & pressure fields',detail:'Low-frequency resonances, spatial nodes and standing waves.',family:'Low-frequency waves',path:'Qualified wave solver, boundary model and converged mesh required',demo:false},
];
export interface CalculationMethod {id:string;name:string;outputs:string[];demo:boolean;requiresClosedRoom:boolean;description:string;unavailable?:string;parameters:Record<string,{type:'number'|'boolean'|'string';min?:number;max?:number;integer?:boolean;values?:string[]}>}
export const calculationMethods:CalculationMethod[]=[
 {id:'direct-field',name:'Direct-field propagation',outputs:['direct'],demo:true,requiresClosedRoom:false,description:'Direct paths with independent source-energy summation. Room reflections and coherent interference are excluded.',parameters:{shadowing:{type:'boolean'}}},
 {id:'spps-energy',name:'SPPS · room-energy transport',outputs:['direct','total','echogram','t20','c50','c80','sti'],demo:true,requiresClosedRoom:true,description:'Energy propagation with room reflections and scattering. Compatible outputs share the same captured response; this path does not supply pressure phase.',parameters:{particles:{type:'number',min:100,max:10000000,integer:true},duration:{type:'number',min:.001,max:60}}},
 {id:'statistical-room',name:'Statistical room field',outputs:['direct','total','sti'],demo:false,requiresClosedRoom:true,description:'Direct sound plus a statistically diffuse reverberant field. This assumption can be unsuitable for coupled or unevenly absorbing spaces.',unavailable:'The native classical-theory mapping adapter is not connected.',parameters:{reverberation:{type:'string',values:['eyring','sabine']}}},
 {id:'coherent-direct',name:'Coherent direct pressure',outputs:['coherent','phase'],demo:false,requiresClosedRoom:false,description:'Complex direct-pressure summation using declared signal groups, source data and DSP. Reflections and wave diffraction are excluded.',unavailable:'The qualified complex-pressure backend and phase-reference inputs are not connected.',parameters:{shadowing:{type:'boolean'}}},
 {id:'coherent-early',name:'Coherent direct + early reflections',outputs:['coherent','phase'],demo:false,requiresClosedRoom:false,description:'Complex direct sound and qualified early specular paths. Late diffuse energy and wave diffraction are excluded.',unavailable:'The qualified coherent early-reflection backend is not connected.',parameters:{reflectionOrder:{type:'number',min:1,max:10,integer:true},duration:{type:'number',min:.001,max:2}}},
 {id:'wave',name:'Low-frequency wave solver',outputs:['modes'],demo:false,requiresClosedRoom:true,description:'A resolved pressure field and room modes within a declared low-frequency range; mesh and boundary convergence are required.',unavailable:'The wave backend, boundary-condition editor and convergence checks are not connected.',parameters:{upperFrequency:{type:'number',min:1,max:1000},meshSize:{type:'number',min:.01,max:5}}},
];
export const methodById=(id:string)=>calculationMethods.find(method=>method.id===id);
export const outputById=(id:string)=>outputs.find(output=>output.id===id);
export const configurationId=(method:string)=>'calculation-'+method;
export function methodDefaults(method:string,project:Project,useFactoryValues=false):Record<string,ParameterValue> {
 switch(method){case 'direct-field':case 'coherent-direct':return {shadowing:true};case 'spps-energy':return {particles:useFactoryValues?100000:project.settings.particles,duration:useFactoryValues?2:project.settings.duration};case 'statistical-room':return {reverberation:'eyring'};case 'coherent-early':return {reflectionOrder:2,duration:.1};case 'wave':return {upperFrequency:200,meshSize:.2};default:return {};}
}
const copy=<T>(value:T):T=>structuredClone(value);
const baseRequest=(project:Project):CalculationRequest=>project.settings.request||{outputs:[],sources:project.entities.filter(e=>e.kind==='source'&&e.enabled).map(e=>e.id),receivers:project.entities.filter(e=>(e.kind==='receiver'||e.kind==='mapping')&&e.enabled).map(e=>e.id)};
export function defaultMethod(output:string):string {
 return output==='direct'?'direct-field':['coherent','phase'].includes(output)?'coherent-direct':output==='modes'?'wave':'spps-energy';
}
function ensureConfiguration(request:PlannedRequest,method:string,project:Project) {
 const base=configurationId(method);let id=base,index=2;while(request.configurations[id]&&request.configurations[id].method!==method)id=base+'-'+index++;request.configurations[id]||={id,method,settings:methodDefaults(method,project),bands:[...project.settings.bands]};return id;
}
export function calculationRequest(project:Project):PlannedRequest {
 const raw=baseRequest(project);
 const request:PlannedRequest={...copy(raw),frequencySelection:'shared',planVersion:1,approaches:copy(raw.approaches||{}),configurations:copy(raw.configurations||{})};
 if(raw.planVersion===1)return request;
 // Old saved requests used one global method. Preserve their SPPS selection;
 // never quietly change an existing study to the new direct-field default.
 for(const output of raw.outputs){const classical=project.settings.method==='Classical theory';const supported=methodById(classical?'statistical-room':'spps-energy')!.outputs.includes(output);const legacy=supported?(classical?'statistical-room':'spps-energy'):classical?'legacy-classical':defaultMethod(output);const id=ensureConfiguration(request,legacy,project);if(legacy==='legacy-classical')request.configurations[id].label='Legacy classical theory · adapter review required';request.approaches[output]={configurationId:id,origin:supported||classical?'legacy':'automatic'};}
 return request;
}
export interface CalculationGroup {id:string;configuration:MethodConfiguration;method?:CalculationMethod;outputs:string[]}
export function calculationGroups(project:Project):CalculationGroup[] {
 const request=calculationRequest(project),groups=new Map<string,CalculationGroup>();
 for(const output of request.outputs){const selection=request.approaches[output];if(!selection)continue;const config=request.configurations[selection.configurationId];if(!config)continue;let group=groups.get(config.id);if(!group){group={id:config.id,configuration:config,method:methodById(config.method),outputs:[]};groups.set(config.id,group)}group.outputs.push(output);}
 return [...groups.values()];
}
export function toggleRequestedOutput(project:Project,output:string):PlannedRequest {
 const request=calculationRequest(project);
 if(request.outputs.includes(output)){request.outputs=request.outputs.filter(id=>id!==output);return request;}
 if(!request.approaches[output]){
  const shared=calculationGroups(project).find(group=>group.method?.demo&&group.method.outputs.includes(output));
  const id=shared?.id||ensureConfiguration(request,defaultMethod(output),project);
  request.approaches[output]={configurationId:id,origin:'automatic'};
 }
 if(output==='sti')request.metricSettings={...request.metricSettings,sti:request.metricSettings?.sti||{standard:'IEC 60268-16:2020',noiseMasking:true,signalMasking:true}};
 request.outputs.push(output);return request;
}
export function chooseApproach(project:Project,output:string,configOrMethod:string):PlannedRequest {
 const request=calculationRequest(project);let id=configOrMethod;
 if(methodById(configOrMethod))id=ensureConfiguration(request,configOrMethod,project);
 const config=request.configurations[id],method=config&&methodById(config.method);
 if(!method?.outputs.includes(output))throw Error('Choose a calculation approach compatible with this output.');
 request.approaches[output]={configurationId:id,origin:'explicit'};return request;
}
export function outputConfiguration(project:Project,output:string){const request=calculationRequest(project),selection=request.approaches[output];return selection?request.configurations[selection.configurationId]:undefined;}
export function selectedApproachName(project:Project,output:string){const config=outputConfiguration(project,output);return config?(config.label||methodById(config.method)?.name||'Unavailable approach: '+config.method):'No approach selected';}
export function outputAvailability(project:Project,output:string):string|null {
 const definition=outputById(output),config=outputConfiguration(project,output),method=config&&methodById(config.method);
 if(!definition)return 'An unknown output is selected.';
 if(!config)return 'Choose a calculation approach.';
 if(!method)return 'This approach is not supported by this build: '+config.method+'.';
 if(!method.outputs.includes(output))return 'This approach cannot provide the selected output.';
 if(!definition.demo)return definition.path+'.';
 if(!method.demo)return method.unavailable||'This method is not connected.';
 return null;
}
export function methodParameterProblems(config:MethodConfiguration):string[] {
 const method=methodById(config.method);if(!method)return ['Unknown calculation method: '+config.method+'.'];
 const problems:string[]=[];
 for(const [key,value]of Object.entries(config.settings))if(!Object.hasOwn(method.parameters,key))problems.push('Unsupported setting '+key+' for '+method.name+'.');
 for(const [key,rule]of Object.entries(method.parameters)){
  const value=config.settings[key];
  if(typeof value!==rule.type||rule.type==='number'&&(!Number.isFinite(value)||rule.integer&&!Number.isInteger(value)||rule.min!==undefined&&(value as number)<rule.min||rule.max!==undefined&&(value as number)>rule.max)||rule.values&&!rule.values.includes(String(value)))problems.push('Invalid '+key+' setting for '+method.name+'.');
 }
 return problems;
}
export function requestProblems(project:Project):string[] {
 const raw=project.settings.request,request=calculationRequest(project),problems:string[]=[];
 if(raw?.frequencySelection!==undefined&&raw.frequencySelection!=='shared')problems.push('Unsupported frequency selection mode.');
 if(raw?.planVersion!==undefined&&raw.planVersion!==1)problems.push('This calculation-plan version is not supported.');
 if(!request.outputs.length)problems.push('Choose at least one output.');
 for(const output of request.outputs){const reason=outputAvailability(project,output);if(reason)problems.push((outputById(output)?.name||output)+': '+reason);}
 if(calculationGroups(project).some(g=>frequencyCapability(g.configuration.method))&&project.settings.bands.some(f=>!calculationGroups(project).some(g=>frequencyCapability(g.configuration.method)?.bands.includes(f))))problems.push('Some selected bands are unsupported by every active method. Remove them explicitly.');
 for(const group of calculationGroups(project))problems.push(...methodParameterProblems(group.configuration),...frequencyProblems(project,group.configuration));

 if(!project.entities.some(e=>e.kind==='source'&&e.enabled&&request.sources.includes(e.id)))problems.push('Include at least one source.');
 if(!project.entities.some(e=>(e.kind==='receiver'||e.kind==='mapping')&&e.enabled&&request.receivers.includes(e.id)))problems.push('Include a point receiver or mapping surface.');
 if(request.outputs.includes('echogram')&&!project.entities.some(e=>e.kind==='receiver'&&e.enabled&&request.receivers.includes(e.id)))problems.push('Echograms require at least one point receiver.');
 return [...new Set(problems)];
}
export const needsBandedFrequencies=(project:Project)=>!project.settings.request||!project.settings.request.outputs.length||calculationGroups(project).some(group=>['direct-field','spps-energy','statistical-room'].includes(group.configuration.method));
export function closedRoomMethods(project:Project):string[]{if(!project.settings.request)return [project.settings.method];const groups=calculationGroups(project);if(!groups.length)return [project.settings.method];return [...new Set(groups.filter(group=>!group.method||group.method.requiresClosedRoom).map(group=>group.method?.name||group.configuration.method))];}
export const requiresClosedEnclosure=(project:Project)=>closedRoomMethods(project).length>0;
export const usesRoomMaterials=(project:Project)=>!project.settings.request||calculationGroups(project).some(group=>['spps-energy','statistical-room','coherent-early','wave'].includes(group.configuration.method));
export const usesRoomEnergy=(project:Project)=>project.settings.request?calculationGroups(project).some(group=>group.configuration.method==='spps-energy'):project.settings.method==='SPPS';
export interface CapturedCalculation {id:string;method:string;label:string;outputs:string[];settings:Record<string,ParameterValue>;sources:string[];receivers:string[];bands:number[];execution:'synthetic-preview';catalogVersion:1|2;frequencyAxis?:{capabilityId:string;representation:'third-octave';convention:string;requested:number[];definitions:ReturnType<typeof bandDefinition>[]};geometryRequirement?:'closed-room'|'coordinate-surface'}
export function captureCalculationPlan(project:Project):CapturedCalculation[] {
 const request=calculationRequest(project);
 return calculationGroups(project).map(group=>({id:group.id,method:group.configuration.method,label:group.configuration.label||group.method?.name||group.configuration.method,outputs:[...group.outputs],settings:copy(group.configuration.settings),sources:project.entities.filter(e=>e.kind==='source'&&e.enabled&&request.sources.includes(e.id)).map(e=>e.id),receivers:project.entities.filter(e=>e.enabled&&request.receivers.includes(e.id)&&(e.kind==='receiver'||e.kind==='mapping'&&!group.outputs.every(output=>output==='echogram'))).map(e=>e.id),bands:configurationBands(project,group.configuration),frequencyAxis:frequencyCapability(group.configuration.method)?{capabilityId:frequencyCapability(group.configuration.method)!.id,representation:'third-octave',convention:frequencyCapability(group.configuration.method)!.convention,requested:[...project.settings.bands],definitions:configurationBands(project,group.configuration).map(bandDefinition)}:undefined,execution:'synthetic-preview',catalogVersion:2,geometryRequirement:group.method?.requiresClosedRoom!==false?'closed-room':'coordinate-surface'}));
}
export function validateRequestStructure(request:CalculationRequest) {
 if(request?.frequencySelection!==undefined&&request.frequencySelection!=='shared')throw Error('Invalid shared frequency selection.');
 if(!request||!Array.isArray(request.outputs)||!Array.isArray(request.sources)||!Array.isArray(request.receivers)||[...request.outputs,...request.sources,...request.receivers].some(value=>typeof value!=='string')||request.outputs.length>32)throw Error('Invalid calculation request.');
 if(request.planVersion!==undefined&&request.planVersion!==1)throw Error('Unsupported calculation-plan version.');
 const record=(value:unknown)=>!!value&&typeof value==='object'&&!Array.isArray(value);
 const validId=(value:string)=>/^[a-zA-Z0-9_-]{1,128}$/.test(value)&&!['__proto__','constructor','prototype'].includes(value);
 if(request.approaches!==undefined){if(!record(request.approaches)||Object.keys(request.approaches).length>32)throw Error('Invalid output approach list.');for(const [output,selection]of Object.entries(request.approaches))if(!validId(output)||!selection||!validId(selection.configurationId)||!['automatic','explicit','legacy'].includes(selection.origin))throw Error('Invalid output approach selection.');}
 if(request.configurations!==undefined){if(!record(request.configurations)||Object.keys(request.configurations).length>64)throw Error('Invalid calculation configuration list.');for(const [id,config]of Object.entries(request.configurations))if(!validId(id)||!config||config.id!==id||!validId(config.method)||config.label!==undefined&&(typeof config.label!=='string'||config.label.length>120)||config.bands!==undefined&&(!Array.isArray(config.bands)||config.bands.length>10000||new Set(config.bands).size!==config.bands.length||config.bands.some(f=>!Number.isFinite(f)||f<=0))||!record(config.settings)||Object.keys(config.settings).length>32||Object.values(config.settings).some(value=>!['string','number','boolean'].includes(typeof value)||typeof value==='number'&&!Number.isFinite(value)))throw Error('Invalid calculation configuration.');}
 if(request.metricSettings!==undefined){const sti=request.metricSettings.sti;if(!record(request.metricSettings)||sti&&(!record(sti)||sti.standard!=='IEC 60268-16:2020'||typeof sti.noiseMasking!=='boolean'||typeof sti.signalMasking!=='boolean'))throw Error('Invalid metric derivation settings.');}
}
