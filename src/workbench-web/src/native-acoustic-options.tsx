import {t} from './native-i18n';
import React, { useState } from 'react';
import { Button } from './components';
export interface NativeAcousticOptions {
    clarityMs?: number[];
    definitionMs?: number[];
    rtIntervalsDb?: number[][];
    stageReference?: boolean;
    strengthReferencePa2?: number;
}
export function NativeAcousticSettings({ busy, onApply }: {
    busy: boolean;
    onApply: (options: NativeAcousticOptions) => void;
}) {
    const [clarity, setClarity] = useState('50, 80'), [definition, setDefinition] = useState('50'), [top, setTop] = useState(-5), [bottom, setBottom] = useState(-25), [stage, setStage] = useState(false), [reference, setReference] = useState(''), [error, setError] = useState('');
    const parse = (text: string) => { const values = text.split(/[,;\s]+/).filter(Boolean).map(Number); if (values.length > 20 || values.some(v => !Number.isFinite(v) || v < 1 || v > 10000))
        throw Error('Use up to 20 windows between 1 and 10,000 ms.'); return [...new Set(values)]; };
    return <details className="native-acoustic-settings"><summary>{t("Parameter settings")}</summary>
  <div className="two-fields"><label className="field">{t("Clarity windows \u00B7 ms")}<input aria-label="Clarity windows" value={clarity} onChange={e => setClarity(e.target.value)}/></label><label className="field">{t("Definition windows \u00B7 ms")}<input aria-label="Definition windows" value={definition} onChange={e => setDefinition(e.target.value)}/></label><label className="field">{t("Custom RT start \u00B7 dB")}<input aria-label="RT interval start" type="number" min="-99" max="0" value={top} onChange={e => setTop(e.target.valueAsNumber)}/></label><label className="field">{t("Custom RT end \u00B7 dB")}<input aria-label="RT interval end" type="number" min="-100" max="-1" value={bottom} onChange={e => setBottom(e.target.valueAsNumber)}/></label></div>
  <label className="check"><input type="checkbox" checked={stage} onChange={e => setStage(e.target.checked)}/>{t("I have verified the stage support reference geometry")}</label><p className="micro">{t("STearly: reflected energy at 20\u2013100 ms relative to 0\u201310 ms, from the recorded onset.")}</p>
  <label className="field">{t("Matching free-field reference at 10 m \u00B7 Pa\u00B2")}<input aria-label="Strength reference energy" type="number" min="0" step="any" value={reference} placeholder="Optional · Strength G" onChange={e => setReference(e.target.value)}/></label>
  {error && <p role="alert">{error}</p>}<Button disabled={busy} onClick={() => { try {
        if (!Number.isFinite(top) || !Number.isFinite(bottom) || top > 0 || bottom < -100 || bottom >= top)
            throw Error('Use a decreasing RT interval between 0 and −100 dB.');
        if (reference && (!Number.isFinite(Number(reference)) || Number(reference) <= 0))
            throw Error('The free-field reference must be positive.');
        const options = { clarityMs: parse(clarity), definitionMs: parse(definition), rtIntervalsDb: [[top, bottom]], stageReference: stage, ...(reference ? { strengthReferencePa2: Number(reference) } : {}) };
        setError('');
        onApply(options);
    }
    catch (e) {
        setError((e as Error).message);
    } }}>{t("Recalculate parameters")}</Button>
 </details>;
}
