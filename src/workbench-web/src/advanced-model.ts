import {clone,captureProjectInputs,uid,type Project,type Run,type Entity} from './domain';
import {blankProject} from './project-primitives';
import {createStudy,type Study} from './study-model';
import {toggleRequestedOutput} from './calculation-plan';
import {regenerateMapping} from './mapping';
export type AdvancedKind='coherent'|'decay'|'sti'|'paths'|'directional'|'wave';
export interface AdvancedInputs {kind:AdvancedKind;signal:string;delayMs:number;gainDb:number;invert:boolean;fitStart:number;fitEnd:number;noiseFloor:number;noiseDb:number|null;speechDb:number;panelWidth:number;frequency:number;yaw:number;channels:'energy'|'binaural';hrtf:string;upperFrequency:number;meshSize:number;memoryLimit:number}
export interface AdvancedPreview {schema:1;kind:AdvancedKind;title:string;execution:'design-fixture';inputs:AdvancedInputs}
export const advancedCases:{kind:AdvancedKind;title:string;detail:string}[]=[
 {kind:'coherent',title:'Shared signal & phase',detail:'Two-source delay, polarity and relative transfer response'},
 {kind:'decay',title:'Decay fit & noise floor',detail:'Invalid fitting range and a corrected decay estimate'},
 {kind:'sti',title:'STI missing inputs',detail:'Speech/noise prerequisites and unavailable derivation'},
 {kind:'paths',title:'Finite reflector & paths',detail:'Physical patch versus candidate path and footprint'},
 {kind:'directional',title:'Directional response',detail:'Receiver orientation, channel basis and missing HRTF'},
 {kind:'wave',title:'Wave resources',detail:'Frequency/mesh request and a resource-limit state'},
];
export function defaultAdvancedInputs(kind:AdvancedKind):AdvancedInputs {return {kind,signal:'Signal A',delayMs:1,gainDb:0,invert:false,fitStart:-5,fitEnd:-25,noiseFloor:-22,noiseDb:null,speechDb:65,panelWidth:1,frequency:500,yaw:0,channels:'energy',hrtf:'',upperFrequency:200,meshSize:.25,memoryLimit:2};}
export function advancedStudy(kind:AdvancedKind):Study {
 const project=blankProject('Design example · '+advancedCases.find(c=>c.kind===kind)!.title,{length:12,width:8,height:4,material:'plaster'});
 const actor=(id:string,name:string,kind:'source'|'receiver',position:Entity['position']):Entity=>({id,name,kind,position,rotation:[0,0,0],layer:kind==='source'?'Sound system':'Listening positions',enabled:true,visible:true,locked:false,...(kind==='source'?{power:90}:{})});
 project.entities.push(actor('source-a','Source A','source',[3,2,1.5]),actor('source-b','Source B','source',[5,2,1.5]),actor('listener-a','Receiver A','receiver',[4,5,1.2]));
 if(kind==='paths')project.entities.push({id:'reflector-r01',name:'Reflector R-01',kind:'surface',position:[0,0,0],rotation:[0,0,0],layer:'Reflector',enabled:true,visible:true,locked:false,material:'plaster',geometryProtected:false,geometryRole:'panel',polygon:[[5.5,3,2.5],[6.5,3,2.5],[6.5,5,2.5],[5.5,5,2.5]],area:2,role:'treatment'});
 project.designInputs=defaultAdvancedInputs(kind);project.settings.request=toggleRequestedOutput(project,kind==='coherent'?'phase':kind==='wave'?'modes':kind==='sti'?'sti':'echogram');
 return createStudy(project);
}
export function captureAdvanced(project:Project):Run {
 if(!project.designInputs)throw Error('Choose an advanced example first.');
 return {id:uid('design'),name:'Preview · '+advancedCases.find(c=>c.kind===project.designInputs!.kind)!.title,scenario:project.scenario,project:captureProjectInputs(project),samples:[],time:new Date().toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}),status:'complete',advancedPreview:{schema:1,kind:project.designInputs.kind,title:advancedCases.find(c=>c.kind===project.designInputs!.kind)!.title,execution:'design-fixture',inputs:clone(project.designInputs)}};
}
export function calculationRecoveryStudy():Study {
 const project=advancedStudy('decay').scenarios[0].project;
 project.name='Calculation recovery example';delete project.designInputs;delete project.settings.request;
 const mapping:Entity={id:'audience-map',name:'Audience plane',kind:'mapping',position:[0,0,0],rotation:[0,0,0],layer:'Audience',enabled:true,visible:true,locked:false,resolution:1,polygon:[[2,3,1.2],[10,3,1.2],[10,7,1.2],[2,7,1.2]],samplingSource:'Calculation example'};
 regenerateMapping(mapping);project.entities.push(mapping);
 for(const output of ['direct','total','echogram'])project.settings.request=toggleRequestedOutput(project,output);
 return createStudy(project);
}
export function advancedValidity(input:AdvancedInputs):{state:'illustrative'|'invalid'|'unavailable'|'resource-limit';message:string} {
 if(input.kind==='decay')return input.fitStart<=input.fitEnd||input.fitStart>0||input.fitEnd<=input.noiseFloor+3?{state:'invalid',message:'The fitting range overlaps the noise floor or is reversed. No reverberation value is available.'}:{state:'illustrative',message:'The selected range is above the example noise floor. The displayed fit is illustrative.'};
 if(input.kind==='sti')return {state:'unavailable',message:input.noiseDb===null?'Background noise at 1 kHz is missing. STI is unavailable.':'Inputs are present for this example band. The STI derivation service is not connected; no STI score is supplied.'};
 if(input.kind==='wave')return input.memoryLimit<8?{state:'resource-limit',message:'Example resource limit: the fixture requests 8 GB, above the selected limit. Raise the example limit to inspect the next state. No wave calculation has started.'}:{state:'unavailable',message:'The example resource check passes. The wave backend and convergence qualification are not connected.'};
 if(input.kind==='directional'&&input.channels==='binaural')return {state:'unavailable',message:input.hrtf?'The named HRTF is a reference only. A qualified reader/playback adapter is not connected.':'Choose an HRTF before a binaural request can be evaluated. No binaural data is available.'};
 if(input.kind==='paths')return {state:'illustrative',message:input.panelWidth<2?'The candidate centre misses the physical patch. Keep the finite-boundary diagnostic available; this is not a valid specular path or an SPL prediction.':'The candidate centre lies on the example patch. Geometry alone does not establish a pressure contribution.'};
 return {state:'illustrative',message:'Illustrative data for interface review; no calibrated acoustic prediction or native solver output.'};
}
