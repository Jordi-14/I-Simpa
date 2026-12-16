import type {CalculationScope,Entity,ProjectSnapshot} from './native-contract.generated';
export const modelActive=(entity:Entity)=>!entity.properties.some(p=>['enable','enabled'].includes(p.spec.key)&&p.value===false);
export const calculationActors=(project:ProjectSnapshot)=>project.entities.filter(e=>['source','point_receiver','surface_receiver'].includes(e.ref.kind)&&modelActive(e));
export function calculationScope(project:ProjectSnapshot):CalculationScope{
 const actors=calculationActors(project);
 return project.calculationScope||{sourceIds:actors.filter(e=>e.ref.kind==='source').map(e=>e.ref.entityId),receiverIds:actors.filter(e=>e.ref.kind!=='source').map(e=>e.ref.entityId)};
}
export function scopeProblems(project:ProjectSnapshot,scope:CalculationScope,outputs:string[]){
 const selected=calculationActors(project).filter(e=>scope.receiverIds.includes(e.ref.entityId)),problems:string[]=[];
 if(!scope.sourceIds.length)problems.push('Select at least one source.');
 if(outputs.includes('receiver_echograms')&&!selected.some(e=>e.ref.kind==='point_receiver'))problems.push('Select a point receiver for Energy echogram.');
 if(outputs.includes('surface_levels')&&!selected.some(e=>e.ref.kind==='surface_receiver'))problems.push('Select a mapping surface for Total SPL.');
 return problems;
}
