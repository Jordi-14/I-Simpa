import React, { useState } from 'react';
import { Spectrum, interpolateMissing } from './bands';
import { BANDS, bandLabel, parseNumber } from './domain';
import { Button, Field } from './components';

export function NoiseSpectrumEditor({ value, inherited, onChange, onError }: {
    value: Spectrum;
    inherited: boolean;
    onChange: (values: Spectrum, label: string) => void;
    onError: (message: string) => void;
}) {
    const [selected, setSelected] = useState<number[]>([]);
    const [anchor, setAnchor] = useState<number | null>(null);
    const [message, setMessage] = useState('');
    const selectBand = (index: number, shift: boolean) => {
        if (shift && anchor !== null) {
            const range = BANDS.map((_, i) => i).filter(i => i >= Math.min(anchor, index) && i <= Math.max(anchor, index));
            setSelected(old => [...new Set([...old, ...range])]);
        } else {
            setSelected(old => old.includes(index) ? old.filter(i => i !== index) : [...old, index]);
            setAnchor(index);
        }
        setMessage('');
    };
    const interpolate = () => {
        const values = interpolateMissing(value, selected);
        const count = values.filter((v, i) => v !== null && value[i] === null).length;
        if (count) onChange(values, 'Interpolate background noise spectrum');
        setMessage(count ? `${count} ${count === 1 ? 'value' : 'values'} filled. End bands use the nearest known level.` :
            'No values filled. Select blank bands and enter at least one known level.');
    };
    const clear = () => {
        const values = value.map((v, i) => selected.includes(i) ? null : v);
        const count = values.filter((v, i) => v === null && value[i] !== null).length;
        if (count) onChange(values, 'Clear selected background noise values');
        setMessage(`${count} ${count === 1 ? 'value' : 'values'} cleared.`);
    };
    return <>
        <div className="interpolation-tools noise-interpolation">
            <strong>Fill missing bands</strong>
            <div><Button disabled={inherited || !selected.length} onClick={interpolate}
                title="Fill selected blanks between known levels; outside that range, use the nearest known level.">Interpolate</Button>
                <Button disabled={inherited || !selected.length} onClick={clear}>Clear selected values</Button></div>
            <small>{selected.length} bands selected · Shift-click extends a range</small>
            {inherited ? <p>Uncheck Use project default to edit this Space.</p> :
                <p>Interpolates selected blanks between known levels; holds the nearest level at either end. Existing levels stay unchanged.</p>}
            {message && <p role="status">{message}</p>}
        </div>
        <table className="data-table noise-table"><thead><tr>
            <th><input type="checkbox" aria-label="Select all noise bands" disabled={inherited}
                checked={selected.length === BANDS.length} onChange={e => {
                    setSelected(e.target.checked ? BANDS.map((_, i) => i) : []); setAnchor(null); setMessage('');
                }}/></th><th>Hz</th><th>Level · dB SPL</th>
        </tr></thead><tbody>{BANDS.map((band, i) => <tr key={band} className={selected.includes(i) ? 'band-selected' : ''}>
            <td><input type="checkbox" aria-label={'Select noise ' + band + ' Hz'} disabled={inherited}
                checked={selected.includes(i)} onChange={e => selectBand(i, !!(e.nativeEvent as MouseEvent).shiftKey)}/></td>
            <td>{bandLabel(band)}</td><td><Field label={'Noise ' + band + ' Hz'} value={value[i] ?? ''}
                disabled={inherited} onError={onError} onCommit={text => {
                    const values = [...value]; values[i] = text.trim() ? parseNumber(text) : null;
                    onChange(values, 'Edit background noise spectrum'); setMessage('');
                }}/></td>
        </tr>)}</tbody></table>
    </>;
}
