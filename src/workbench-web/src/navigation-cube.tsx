import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { SceneEngine } from './scene';
import { Vec3 } from './domain';
import { Icon } from './components';
interface Face {
    name: string;
    normal: Vec3;
    u: Vec3;
    v: Vec3;
}
const faces: Face[] = [
    { name: 'RIGHT', normal: [1, 0, 0], u: [0, 1, 0], v: [0, 0, 1] },
    { name: 'LEFT', normal: [-1, 0, 0], u: [0, -1, 0], v: [0, 0, 1] },
    { name: 'BACK', normal: [0, 1, 0], u: [-1, 0, 0], v: [0, 0, 1] },
    { name: 'FRONT', normal: [0, -1, 0], u: [1, 0, 0], v: [0, 0, 1] },
    { name: 'TOP', normal: [0, 0, 1], u: [1, 0, 0], v: [0, 1, 0] },
    { name: 'BOTTOM', normal: [0, 0, -1], u: [1, 0, 0], v: [0, -1, 0] }
];
function directionName(d: Vec3) { const names = []; if (d[2])
    names.push(d[2] > 0 ? 'Top' : 'Bottom'); if (d[1])
    names.push(d[1] < 0 ? 'Front' : 'Back'); if (d[0])
    names.push(d[0] > 0 ? 'Right' : 'Left'); return names.join('–'); }
export function NavigationCube({ engine, onCaption }: {
    engine: SceneEngine;
    onCaption?: (caption: string) => void;
}) {
    const [quaternion, setQuaternion] = useState([0, 0, 0, 1]), [hover, setHover] = useState(''), [caption, setCaption] = useState('Isometric'), [menu, setMenu] = useState(false),[projection,setProjection]=useState(engine.projection);
    const last = useRef(''), callback = useRef(onCaption);
    callback.current = onCaption;
    const down = useRef<{
        x: number;
        y: number;
        lastX: number;
        lastY: number;
        dragged: boolean;
        direction: Vec3 | null;
    } | null>(null);
    useEffect(() => { const tick = () => { setProjection(engine.projection);const q = engine.camera.quaternion.toArray(); const key = q.map(v => v.toFixed(4)).join(','); if (last.current !== key) {
        last.current = key;
        setQuaternion(q);
        const normal = engine.camera.position.clone().sub(engine.orbit.target).normalize();
        let label = '3D view';
        if (Math.abs(normal.z) > .998)
            label = normal.z > 0 ? 'Top' : 'Bottom';
        else if (Math.abs(normal.x) > .998)
            label = normal.x > 0 ? 'Right' : 'Left';
        else if (Math.abs(normal.y) > .998)
            label = normal.y < 0 ? 'Front' : 'Back';
        else if (Math.max(Math.abs(normal.x), Math.abs(normal.y), Math.abs(normal.z)) - Math.min(Math.abs(normal.x), Math.abs(normal.y), Math.abs(normal.z)) < .18)
            label = 'Isometric';
        setCaption(label);
        callback.current?.(label);
    } };const canvas=engine.renderer.domElement;canvas.addEventListener('isimpa-view-changed',tick);tick();return()=>canvas.removeEventListener('isimpa-view-changed',tick); }, [engine]);
    const inverse = new THREE.Quaternion(...quaternion as [
        number,
        number,
        number,
        number
    ]).invert();
    const project = (point: Vec3) => { const p = new THREE.Vector3(...point).applyQuaternion(inverse); return [69 + p.x * 27, 71 - p.y * 27, p.z]; };
    const pointOn = (face: Face, u: number, v: number): Vec3 => face.normal.map((n, i) => n + face.u[i] * u + face.v[i] * v) as Vec3;
    const visible = faces.map(face => ({ face, depth: new THREE.Vector3(...face.normal).applyQuaternion(inverse).z })).filter(item => item.depth > .015).sort((a, b) => a.depth - b.depth);
    const limits = [-1, -.66, .66, 1];
    const home=()=>{engine.home();setMenu(false)};
    return <div className="navigation-cube" data-testid="navigation-cube"><div className="cube-top-controls"><button title="Home view" aria-label="Home view" data-cube="home" onClick={home}><Icon name="home" size={15}/></button><span /><button title="Roll counterclockwise 90°" aria-label="Roll counterclockwise 90 degrees" data-cube="roll-left" onClick={() => engine.roll(-1)}><Icon name="roll-left" size={14}/></button><button title="Roll clockwise 90°" aria-label="Roll clockwise 90 degrees" data-cube="roll-right" onClick={() => engine.roll(1)}><Icon name="rotate" size={14}/></button></div>
 <div className="cube-body"><button className="cube-turn turn-top" aria-label="Turn view up" title="Adjacent upper view" data-cube="up" onClick={() => engine.turn(0, 1)}><svg viewBox="0 0 12 8"><path d="m6 1 5 6H1Z"/></svg></button><button className="cube-turn turn-left" aria-label="Turn view left" title="Adjacent left view" data-cube="left" onClick={() => engine.turn(-1, 0)}><svg viewBox="0 0 8 12"><path d="m1 6 6-5v10Z"/></svg></button>
 <svg className="cube-svg" viewBox="0 0 138 142" tabIndex={0} aria-label="Navigation cube. Click faces, edges or corners. Drag to orbit. Arrow keys turn; Home returns home." onContextMenu={event => { event.preventDefault(); setMenu(v => !v); }} onKeyDown={event => { const commands: Record<string, () => void> = { ArrowLeft: () => engine.turn(-1, 0), ArrowRight: () => engine.turn(1, 0), ArrowUp: () => engine.turn(0, 1), ArrowDown: () => engine.turn(0, -1), Home: home }; if (commands[event.key]) {
        event.preventDefault();
        event.stopPropagation();
        commands[event.key]();
    } }} onPointerDown={event => { if (event.button !== 0)
        return; event.preventDefault(); event.stopPropagation(); event.currentTarget.focus(); event.currentTarget.setPointerCapture(event.pointerId); const target = (event.target as Element).closest('[data-snap]'); down.current = { x: event.clientX, y: event.clientY, lastX: event.clientX, lastY: event.clientY, dragged: false, direction: target ? JSON.parse(target.getAttribute('data-snap')!) : null }; }} onPointerMove={event => { const start = down.current; if (!start)
        return; if (Math.hypot(event.clientX - start.x, event.clientY - start.y) > 4)
        start.dragged = true; if (start.dragged)
        engine.orbitBy(event.clientX - start.lastX, event.clientY - start.lastY); start.lastX = event.clientX; start.lastY = event.clientY; }} onPointerUp={event => { const start = down.current; down.current = null; if (start && !start.dragged && start.direction)
        engine.orient(start.direction); if (event.currentTarget.hasPointerCapture(event.pointerId))
        event.currentTarget.releasePointerCapture(event.pointerId); }}>{visible.map(({ face }) => { const outline = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([u, v]) => project(pointOn(face, u, v))).map(p => p.slice(0, 2).join(',')).join(' '); const center = project(face.normal); const u = new THREE.Vector3(...face.u).applyQuaternion(inverse); const v = new THREE.Vector3(...face.v).applyQuaternion(inverse); const labelTransform = `matrix(${u.x} ${-u.y} ${-v.x} ${v.y} ${center[0]} ${center[1]})`; return <g key={face.name}><polygon className="cube-face" points={outline}/>{[0, 1, 2].flatMap(row => [0, 1, 2].map(col => { const direction = face.normal.map((n, i) => n + face.u[i] * (col - 1) + face.v[i] * (row - 1)) as Vec3; const key = direction.join(','); const points = [[limits[col], limits[row]], [limits[col + 1], limits[row]], [limits[col + 1], limits[row + 1]], [limits[col], limits[row + 1]]].map(([x, y]) => project(pointOn(face, x, y))).map(p => p.slice(0, 2).join(',')).join(' '); return <polygon key={row + '-' + col} data-snap={JSON.stringify(direction)} data-snap-name={directionName(direction)} className={'cube-hit ' + (hover === key ? 'hover' : '')} points={points} role="button" aria-label={directionName(direction) + ' view'} onPointerEnter={() => setHover(key)} onPointerLeave={() => setHover('')}><title>{directionName(direction)} view</title></polygon>; }))}<text x="0" y="3" data-cube-label={face.name} textAnchor="middle" transform={labelTransform}>{face.name}</text></g>; })}</svg>
 <button className="cube-turn turn-right" aria-label="Turn view right" title="Adjacent right view" data-cube="right" onClick={() => engine.turn(1, 0)}><svg viewBox="0 0 8 12"><path d="m7 6-6 5V1Z"/></svg></button><button className="cube-turn turn-bottom" aria-label="Turn view down" title="Adjacent lower view" data-cube="down" onClick={() => engine.turn(0, -1)}><svg viewBox="0 0 12 8"><path d="m6 7-5-6h10Z"/></svg></button></div>
 <label className="cube-projection"><select aria-label="View projection" value={projection} onChange={event=>{const value=event.target.value as typeof projection;engine.setProjection(value);setProjection(value);}}><option value="perspective">Perspective</option><option value="orthographic">Orthographic</option></select></label><div className="cube-caption"><span>{caption}</span><button aria-label="Navigation cube menu" title="Home view settings" onClick={() => setMenu(v => !v)}><Icon name="down" size={12}/></button></div>{menu && <div className="cube-menu"><button onClick={home}>Go Home</button><button onClick={() => { engine.saveHome(); setMenu(false); }}>Set current view as Home</button><button onClick={() => { engine.resetHome();setMenu(false); }}>Reset Home</button><button onClick={() => { engine.fit(); setMenu(false); }}>Zoom Extents</button></div>}</div>;
}
