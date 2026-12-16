import { t } from './native-i18n';
import React from 'react';
import type { Job } from './native-contract.generated';
export const jobIsRecovered = (job: Job) => job.state === 'interrupted' && job.failureCode === 'exit_status_unverified' && job.datasetIds.length > 0;
export const jobHasResults = (job: Job) => job.state === 'succeeded' || jobIsRecovered(job);
const labels: Record<string, string> = { queued: 'Waiting', validating: 'Checking inputs', preparing: 'Preparing inputs', meshing: 'Generating mesh', running: 'Calculating', postprocessing: 'Checking results', succeeded: 'Complete', failed: 'Failed', cancelled: 'Cancelled', cancelling: 'Cancelling', interrupted: 'Interrupted' };
export const jobStatusLabel = (job: Job) => jobIsRecovered(job) ? 'Results recovered' : labels[job.state];
export function NativeJobProgress({ job, preparing = false }: {
    job?: Job;
    preparing?: boolean;
}) {
    const state = preparing ? 'meshing' : job?.state || 'queued', terminal = ['succeeded', 'failed', 'cancelled', 'interrupted'].includes(state);
    const recovered = !!job && jobIsRecovered(job);
    const value = state === 'succeeded' ? 1 : state === 'running' || terminal ? job?.progress ?? null : null;
    const percent = value === null ? null : state === 'succeeded' ? '100' : (Math.floor(Math.min(value, .9999) * 1000) / 10).toFixed(1);
    return <div className={'native-job-progress ' + state} data-native-progress-state={state}>
  <div className="native-job-progress-label"><strong>{preparing ? 'Preparing inputs and mesh' : job ? jobStatusLabel(job) : labels[state]}</strong>{percent !== null && !recovered && <span>{percent}%</span>}</div>
  <progress aria-label={preparing ? 'Mesh preparation progress' : 'Calculation progress'} max={1} value={value ?? (terminal ? 0 : undefined)}/>
  {state === 'running' && <small>{job?.capture.effectiveMethods[0]?.methodId==='ctr'?'Classical theory ·':job?.capture.effectiveMethods[0]?.methodId==='coherent_direct'?'Coherent direct ·':job?.capture.effectiveMethods[0]?.methodId==='coherent_early'?'First reflections ·':'SPPS ·'} {job?.capture.request.requestedBandIds.length} {job?.capture.bandAxis.bandwidth==='discrete'?'frequencies ·':t("bands \u00B7")} {job?.capture.request.methods[0].sourceIds.length} {t("sources")}</small>}
  {preparing && <small>{t("Progress will be reported when the native engine starts.")}</small>}
  {state === 'postprocessing' && <small>{t("The calculation has ended. Results are being checked before they become available.")}</small>}
  {state === 'interrupted' && <small>{recovered ? 'Outputs passed validation. The service lost the final exit status; inspect the recovered results.' : 'Logs and partial output are retained. This run is not marked complete.'}</small>}
 </div>;
}
