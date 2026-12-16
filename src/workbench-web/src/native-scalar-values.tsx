import {t} from './native-i18n';
import React, { useEffect, useState } from 'react';
import type { NativeClient, Dataset } from './native-client';
import type { WorkspaceReport } from './native-contract.generated';
import { NativeTablePlot } from './native-table-plot';
import { Button } from './components';
export const displayedValue = (value: number | null, q: {
    referenceValue: number | null;
}) => value === null ? null : q.referenceValue ? (value > 0 ? 10 * Math.log10(value / q.referenceValue) : null) : value;
export const displayedUnit = (q: {
    referenceValue: number | null;
    unit: string;
}) => q.referenceValue ? 'dB' : q.unit;
export function NativeScalarValues({ client, dataset, onError }: {
    client: NativeClient;
    dataset: Extract<Dataset, {
        kind: 'scalar_band';
    }>;
    onError: (error: string) => void;
}) {
    const [report, setReport] = useState<WorkspaceReport | null>(null);
    useEffect(() => { let stopped = false; setReport(null); Promise.all([client.buffer(dataset.values), client.buffer(dataset.validity)]).then(([data, mask]) => { if (stopped)
        return; const values = dataset.values.dtype === 'float32' ? new Float32Array(data) : new Float64Array(data), valid = new Uint8Array(mask), unit = displayedUnit(dataset.quantity); setReport({ title: (dataset.quantityLabel || dataset.quantity.quantityId) + ' · ' + dataset.receiverLabel, columns: ['Frequency · Hz', (dataset.quantityLabel || 'Value') + '\r' + unit, ...(dataset.quantity.referenceValue ? ['Native\r' + dataset.quantity.unit] : [])], rows: dataset.bandAxis.bands.map((b, i) => ({ id: b.id, label: b.nominalHz + ' Hz', kind: 'band', values: [b.nominalHz, displayedValue(valid[i] ? values[i] : null, dataset.quantity), ...(dataset.quantity.referenceValue ? [valid[i] ? values[i] : null] : [])] })), notices: [...dataset.provenance.notes, 'Dataset: ' + dataset.datasetId, 'Captured input: ' + dataset.inputHash, ...dataset.provenance.artifactHashes.map(h => 'Source SHA-256: ' + h)], asset: null, geometry: null }); }).catch(e => { if (!stopped)
        onError(String(e)); }); return () => { stopped = true; }; }, [dataset.datasetId]);
    if (!report)
        return <p role="status">{t("Loading captured band values\u2026")}</p>;
    return <section aria-label="Captured band values"><h3>{report.title}</h3><NativeTablePlot report={report}/><Button onClick={() => { const quote = (v: unknown) => '"' + String(v ?? '').replaceAll('"', '""') + '"', text = [...report.notices.map(n => '# ' + n), report.columns.map(quote).join(','), ...report.rows.map(r => r.values.map(quote).join(','))].join('\n'), url = URL.createObjectURL(new Blob([text], { type: 'text/csv' })), a = document.createElement('a'); a.href = url; a.download = 'native-band-values.csv'; a.click(); setTimeout(() => URL.revokeObjectURL(url), 2000); }}>{t("Export spectrum CSV")}</Button><table className="data-table"><thead><tr>{report.columns.map(c => <th key={c}>{c.replace('\r', ' · ')}</th>)}</tr></thead><tbody>{report.rows.map(r => <tr key={r.id}>{r.values.map((v, i) => <td key={i}>{v === null ? 'Unavailable' : typeof v === 'number' ? v.toPrecision(8) : String(v)}</td>)}</tr>)}</tbody></table></section>;
}
