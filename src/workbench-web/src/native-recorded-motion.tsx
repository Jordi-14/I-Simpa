import {NativeViewRecording} from './native-view-recording';
import { t } from './native-i18n';
import React, { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { SceneEngine } from './scene';
import { blankProject } from './project-primitives';
import { NavigationCube } from './navigation-cube';
import { Button } from './components';
import type { WorkspaceReport } from './native-contract.generated';
/** Recorded positions/vectors only; this view never synthesizes trajectories. */
export function NativeRecordedMotion({ report }: {
    report: WorkspaceReport;
}) {
    const host = useRef<HTMLDivElement>(null), [engine, setEngine] = useState<SceneEngine | null>(null), [time, setTime] = useState(0), [playing, setPlaying] = useState(false), [paths, setPaths] = useState(false), [speed, setSpeed] = useState(1), [error, setError] = useState('');
    const vector = report.rows[0]?.kind === 'vector', records = useMemo(() => report.rows.filter(r => r.values.every(v => typeof v === 'number' && Number.isFinite(v))).map(r => r.values as number[]), [report]), times = useMemo(() => [...new Set(records.map(r => r[1]))].sort((a, b) => a - b), [records]), end = times.at(-1) || 0, step = times.length > 1 ? times[1] - times[0] : .01;
    const bounds = useMemo(() => {
        const box = new THREE.Box3();
        for (const r of records)
            box.expandByPoint(new THREE.Vector3(r[2], r[3], r[4]));
        return box;
    }, [records]);
    const maxVector = vector ? records.reduce((max, r) => Math.max(max, Math.hypot(r[5], r[6], r[7])), 0) : 0, scale = Math.max(.1, bounds.getSize(new THREE.Vector3()).length()) * .15 / (maxVector || 1);
    const playbackGeneration = useRef(0);
    useLayoutEffect(() => { playbackGeneration.current++; setPlaying(false); setTime(0); }, [report]);
    useEffect(() => {
        if (!host.current || bounds.isEmpty())
            return;
        const e = new SceneEngine(host.current, { select: () => { }, hover: () => { }, context: () => { }, transform: () => { }, measure: () => { }, error: setError }, 'iso', 'native');
        e.scene.background = new THREE.Color('#eef4f8');
        const size = bounds.getSize(new THREE.Vector3());
        const project = blankProject('Recorded native data');
        project.dimensions = size.toArray().map(v => Math.max(1, v)) as [
            number,
            number,
            number
        ];
        project.origin = bounds.min.toArray() as [
            number,
            number,
            number
        ];
        e.sync(project, [], { profile: 'cad', filter: 'all', tool: 'orbit', style: 'wire', grid: true, snap: false, dark: false, showAim: false, colorBy: 'group', issueEdges: [], reviewIds: [], selectionCycling: false });
        e.fitBounds(bounds.min.toArray() as [
            number,
            number,
            number
        ], bounds.max.toArray() as [
            number,
            number,
            number
        ]);
        setEngine(e);
        return () => e.dispose();
    }, [report]);
    useEffect(() => {
        if (!engine)
            return;
        const group = new THREE.Group(), shown = records.filter(r => Math.abs(r[1] - time) <= step * .51);
        if (vector) {
            for (const r of shown) {
                const d = new THREE.Vector3(r[5], r[6], r[7]);
                if (!d.length())
                    continue;
                group.add(new THREE.ArrowHelper(d.clone().normalize(), new THREE.Vector3(r[2], r[3], r[4]), d.length() * scale, 0x337eaa));
            }
        }
        else {
            const geometry = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(shown.flatMap(r => r.slice(2, 5)), 3));
            group.add(new THREE.Points(geometry, new THREE.PointsMaterial({ color: '#b77e36', size: 5, sizeAttenuation: false })));
            if (paths) {
                const particles = new Map<number, number[][]>();
                for (const r of records)
                    if (r[1] <= time) {
                        let points = particles.get(r[0]);
                        if (!points) { points = []; particles.set(r[0], points); }
                        points.push(r.slice(2, 5));
                    }
                for (const ps of particles.values())
                    if (ps.length > 1)
                        group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(ps.map(p => new THREE.Vector3(...p as [
                            number,
                            number,
                            number
                        ]))), new THREE.LineBasicMaterial({ color: '#7699af' })));
            }
        }
        engine.scene.add(group);
        return () => {
            engine.scene.remove(group);
            group.traverse(o => {
                const m = o as THREE.Mesh;
                m.geometry?.dispose();
                if (m.material)
                    (Array.isArray(m.material) ? m.material : [m.material]).forEach(x => x.dispose());
            });
        };
    }, [engine, time, paths, report]);
    useEffect(() => {
        if (!playing)
            return;
        let frame = 0, last: number | null = null;
        const generation = playbackGeneration.current;
        const tick = (now: number) => {
            if (generation !== playbackGeneration.current) return;
            const delta = last === null ? 0 : Math.max(0, now - last) / 1000 * speed;
            last = now;
            setTime(t => {
                if (generation !== playbackGeneration.current) return t;
                if (t + delta >= end) {
                    setPlaying(false);
                    return end;
                }
                return Math.max(0, t + delta);
            });
            frame = requestAnimationFrame(tick);
        };
        frame = requestAnimationFrame(tick);
        return () => cancelAnimationFrame(frame);
    }, [playing, speed, end]);
    return <section>{error && <p role="alert">{error}</p>}<div className="native-actions"><NativeViewRecording canvas={()=>host.current?.querySelector('canvas')||null} provenance={{sourceSha256:report.asset?.sha256,timeS:time,speed,unit:vector?'Native vector components; positions in m':'Native particle energy; positions in m',vectorDisplayScale:vector?scale:null}}/><Button onClick={() => {
            if (time >= end)
                setTime(0);
            setPlaying(v => !v);
        }}>{playing ? 'Pause' : 'Play'}</Button><Button onClick={() => { setPlaying(false); setTime(0); }}>{t("Stop")}</Button><Button onClick={() => setTime(Math.max(0, time - step))}>{t("Previous")}</Button><Button onClick={() => setTime(Math.min(end, time + step))}>{t("Next")}</Button><label>{t("Speed")}<select value={speed} onChange={e => setSpeed(Number(e.target.value))}>{[.25, 1, 4, 10].map(v => <option key={v} value={v}>{v}×</option>)}</select></label>{!vector && <label><input type="checkbox" checked={paths} onChange={e => setPaths(e.target.checked)}/>{t("Recorded ray paths")}</label>}</div><input aria-label="Recorded native time" type="range" min={0} max={end || step} step={step} value={time} onChange={e => setTime(e.target.valueAsNumber)}/><span>{time.toFixed(4)} {t("s \u00B7 last recorded sample")} {end.toFixed(4)} {t("s")}</span><div className="model-viewport" style={{ height: 400, position: 'relative' }}><div ref={host} style={{ width: '100%', height: '100%' }}/>{engine && <NavigationCube engine={engine}/>}</div><p className="micro">{t("Captured native positions only; no room geometry is inferred.")} {vector ? ' Vector scale: ' + scale.toPrecision(4) + ' displayed metres per native vector unit.' : ''}</p></section>;
}
