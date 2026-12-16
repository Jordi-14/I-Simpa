import type {Run} from './domain';
// Browser adapter result kinds. Production classification belongs to S01's typed registry.
export function previewResultLabel(run:Run|undefined):string {
 if(!run)return 'No selected run';
 if(run.reflections)return 'Imported saved paths';
 if(run.advancedPreview)return 'Design fixture';
 return 'Synthetic results';
}
export function previewResultSetLabel(runs:Run[]):string {
 if(!runs.length)return 'No selected runs';
 const labels=new Set(runs.map(previewResultLabel));
 return labels.size===1?[...labels][0]:'Mixed data sources';
}
