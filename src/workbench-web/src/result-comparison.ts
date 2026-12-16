import {capturedBands,axisComparisonProblem} from './frequency-capabilities';
import type {Metric,Run} from './domain';

// A conservative preview guard. Production compatibility belongs to the typed
// result/estimator registry, including calibration, coherence and derivations.
export function scalarComparisonProblem(left:Run,right:Run,metric:Metric,band:number):string|null {
    if(left.project.projectId&&right.project.projectId&&left.project.projectId!==right.project.projectId)return 'These runs belong to different project identities. Explicit cross-project correspondence has not been established.';
    const available=(run:Run)=>(!run.project.settings.request||run.project.settings.request.outputs.includes(metric))&&capturedBands(run,metric).includes(band)&&(metric!=='c50'||run.timeData);
    if(!available(left)||!available(right))return 'The selected quantity or frequency was not captured in both runs.';
 const axisProblem=axisComparisonProblem(left,right,metric,band);if(axisProblem)return axisProblem;
    const a=left.calculationPlan?.find(group=>group.outputs.includes(metric)),b=right.calculationPlan?.find(group=>group.outputs.includes(metric));
    if(!!a!==!!b)return 'A recorded approach and an older unrecorded definition cannot yet be verified as equivalent.';
    if(a&&b){
        if(a.method!==b.method)return 'The runs use different calculation approaches. Their estimator compatibility has not been established.';
        if(a.execution!==b.execution||a.catalogVersion!==b.catalogVersion)return 'The captured execution or capability definitions differ.';
    }else if(left.project.settings.method!==right.project.settings.method)return 'The legacy calculation methods differ.';
    return null;
}
