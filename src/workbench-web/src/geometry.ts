import { Euler, Quaternion, ShapeUtils, Vector2, Vector3, Ray, Box3 } from 'three';
import type { Entity, Project, Vec3 } from './domain';

export const GEOMETRY_TOLERANCE = 1e-5;
export interface DetectedSpace {
    id: string;
    volume: number;
    area: number;
    faceIds: string[];
    sides: { id: string; side: number }[];
    min: Vec3;
    max: Vec3;
}
export interface GeometryReport {
    status: 'closed' | 'open' | 'invalid';
    spaces: DetectedSpace[];
    volume: number | null;
    openEdges: [Vec3, Vec3][];
    issueIds: string[];
    problems: string[];
}
export const isPanel = (e: Entity) => e.kind === 'surface' && e.geometryRole === 'panel';
export const geometryProtected = (e: Entity) => e.kind === 'surface' && e.geometryProtected !== false;
export function worldPoints(e: Entity): Vec3[] {
    const q = new Quaternion().setFromEuler(new Euler(...e.rotation.map(v => v * Math.PI / 180) as Vec3));
    return (e.polygon || []).map(p => new Vector3(...p).applyQuaternion(q).add(new Vector3(...e.position)).toArray() as Vec3);
}
export function polygonNormal(points: Vec3[]): Vector3 {
    const n = new Vector3();
    points.forEach((p, i) => { const q = points[(i + 1) % points.length]; n.x += (p[1] - q[1]) * (p[2] + q[2]); n.y += (p[2] - q[2]) * (p[0] + q[0]); n.z += (p[0] - q[0]) * (p[1] + q[1]); });
    return n;
}
export const polygonArea = (points: Vec3[]) => polygonNormal(points).length() / 2;
export function faceTriangles(points: Vec3[]): number[][] {
    const n = polygonNormal(points);
    const axis = Math.abs(n.x) > Math.abs(n.y) ? (Math.abs(n.x) > Math.abs(n.z) ? 0 : 2) : (Math.abs(n.y) > Math.abs(n.z) ? 1 : 2);
    return ShapeUtils.triangulateShape(points.map(p => new Vector2(p[(axis + 1) % 3], p[(axis + 2) % 3])), []);
}
export function setWorldPoints(e: Entity, points: Vec3[]) {
    e.position = points.reduce((a, b) => a.map((v, i) => v + b[i]) as Vec3, [0, 0, 0] as Vec3).map(v => v / points.length) as Vec3;
    e.rotation = [0, 0, 0];
    e.polygon = points.map(p => p.map((v, i) => v - e.position[i]) as Vec3);
    e.area = polygonArea(points);
    e.locallyEdited = true;
}
export function stableHash(value: string) { let h = 2166136261; for (let i = 0; i < value.length; i++) h = Math.imul(h ^ value.charCodeAt(i), 16777619); return (h >>> 0).toString(36); }
export const geometryKey = (p: Project) => JSON.stringify(p.entities.filter(e => e.kind === 'surface' && !isPanel(e)).map(e => [e.id, e.enabled, e.position, e.rotation, e.polygon]));
const cache = new Map<string, GeometryReport>();

// A conservative planar boundary check for the prototype, not a TetGen mesh or
// a general solid validator. Split T-junctions, then join half-face air wedges
// around each edge. Bounded positive-volume cells are distinct air regions.
export function analyseGeometry(p: Project): GeometryReport {
    const key = geometryKey(p), cached = cache.get(key); if (cached) return cached;
    const report: GeometryReport = { status: 'closed', spaces: [], volume: null, openEdges: [], issueIds: [], problems: [] };
    const faces = p.entities.filter(e => e.kind === 'surface' && e.enabled && !isPanel(e));
    const vertices: Vector3[] = [], lookup = new Map<string, number>();
    const data = faces.map(face => {
        const points = worldPoints(face), normal = polygonNormal(points).normalize();
        if (points.length < 3 || polygonArea(points) < 1e-8 || points.some(v => v.some(x => !Number.isFinite(x)))) { report.issueIds.push(face.id); report.problems.push('A boundary face is degenerate.'); }
        else if (points.some(point => Math.abs(normal.dot(new Vector3(...point).sub(new Vector3(...points[0])))) > GEOMETRY_TOLERANCE)) { report.issueIds.push(face.id); report.problems.push('A boundary face is not planar.'); }
        const ids = points.map(point => { const hash = point.map(v => Math.round(v / GEOMETRY_TOLERANCE)).join(','); if (!lookup.has(hash)) { lookup.set(hash, vertices.length); vertices.push(new Vector3(...point)); } return lookup.get(hash)!; });
        return { face, points, normal, ids };
    });
    type Incident = { face: number; sign: number };
    const edges = new Map<string, { a: number; b: number; incident: Incident[] }>();
    data.forEach((face, fi) => face.ids.forEach((ia, i) => {
        const ib = face.ids[(i + 1) % face.ids.length]; if (ia === ib) return;
        const a = vertices[ia], delta = vertices[ib].clone().sub(a), length = delta.length(); if (length < GEOMETRY_TOLERANCE) return;
        const splits: [number, number][] = [[0, ia], [1, ib]], l2 = length * length;
        vertices.forEach((v, index) => {
            const dx = v.x - a.x, dy = v.y - a.y, dz = v.z - a.z;
            const t = (dx * delta.x + dy * delta.y + dz * delta.z) / l2;
            if (t <= GEOMETRY_TOLERANCE / length || t >= 1 - GEOMETRY_TOLERANCE / length) return;
            const distance2 = (dx - t * delta.x) ** 2 + (dy - t * delta.y) ** 2 + (dz - t * delta.z) ** 2;
            if (distance2 < GEOMETRY_TOLERANCE ** 2) splits.push([t, index]);
        });
        splits.sort((a, b) => a[0] - b[0]);
        for (let j = 0; j < splits.length - 1; j++) {
            const u = splits[j][1], v = splits[j + 1][1]; if (u === v) continue;
            const a = Math.min(u, v), b = Math.max(u, v), k = a + ':' + b;
            let edge = edges.get(k); if (!edge) { edge = { a, b, incident: [] }; edges.set(k, edge); }
            if (!edge.incident.some(item => item.face === fi)) edge.incident.push({ face: fi, sign: u < v ? 1 : -1 });
        }
    }));
    const parent = data.flatMap((_, i) => [2 * i, 2 * i + 1]);
    const root = (id: number): number => { while (parent[id] !== id) { parent[id] = parent[parent[id]]; id = parent[id]; } return id; };
    const join = (a: number, b: number) => { parent[root(a)] = root(b); };
    edges.forEach(edge => {
        const direction = vertices[edge.b].clone().sub(vertices[edge.a]).normalize();
        const u = direction.clone().cross(Math.abs(direction.x) < .8 ? new Vector3(1, 0, 0) : new Vector3(0, 1, 0)).normalize(), v = direction.clone().cross(u);
        const rays = edge.incident.map(incident => { const r = data[incident.face].normal.clone().cross(direction).multiplyScalar(incident.sign); return { face: incident.face, angle: Math.atan2(r.dot(v), r.dot(u)) }; }).sort((a, b) => a.angle - b.angle);
        if (rays.length === 1) { report.openEdges.push([vertices[edge.a].toArray() as Vec3, vertices[edge.b].toArray() as Vec3]); report.issueIds.push(data[rays[0].face].face.id); join(rays[0].face * 2, rays[0].face * 2 + 1); return; }
        rays.forEach((ray, i) => {
            const next = rays[(i + 1) % rays.length], gap = (next.angle - ray.angle + Math.PI * 2) % (Math.PI * 2);
            if (gap < 1e-7) { report.issueIds.push(data[ray.face].face.id, data[next.face].face.id); report.problems.push('Coincident boundary faces need review.'); }
            const mid = ray.angle + gap / 2, point = u.clone().multiplyScalar(Math.cos(mid)).addScaledVector(v, Math.sin(mid));
            join(ray.face * 2 + (data[ray.face].normal.dot(point) > 0 ? 0 : 1), next.face * 2 + (data[next.face].normal.dot(point) > 0 ? 0 : 1));
        });
    });
    const cells = new Map<number, { volume: number; sides: { face: number; side: number }[] }>();
    data.forEach((face, fi) => {
        const p0 = new Vector3(...(face.points[0] || [0, 0, 0])); let signed = 0;
        for (let j = 1; j < face.points.length - 1; j++) signed += p0.dot(new Vector3(...face.points[j]).cross(new Vector3(...face.points[j + 1]))) / 6;
        for (let side = 0; side < 2; side++) { const id = root(fi * 2 + side); let cell = cells.get(id); if (!cell) { cell = { volume: 0, sides: [] }; cells.set(id, cell); } cell.volume += signed * (side === 0 ? -1 : 1); cell.sides.push({ face: fi, side }); }
    });
    cells.forEach(cell => {
        if (cell.volume < 1e-5) return;
        const sides = cell.sides.map(item => ({ id: data[item.face].face.id, side: item.side }));
        const ids = [...new Set(sides.map(item => item.id))].sort(), box = new Box3();
        cell.sides.forEach(item => data[item.face].points.forEach(point => box.expandByPoint(new Vector3(...point))));
        report.spaces.push({ id: 'space-' + stableHash(ids.join('|')), volume: cell.volume, area: cell.sides.reduce((sum, item) => sum + polygonArea(data[item.face].points), 0), faceIds: ids, sides, min: box.min.toArray() as Vec3, max: box.max.toArray() as Vec3 });
    });
    report.spaces.sort((a, b) => a.min[0] - b.min[0] || a.min[1] - b.min[1] || a.id.localeCompare(b.id));
    // Separate nested shells can describe solids/cavities instead of extra air.
    // Leave that ambiguity unavailable rather than summing overlapping volumes.
    report.spaces.forEach((space, i) => report.spaces.slice(i + 1).forEach(other => {
        const contained = (a: DetectedSpace, b: DetectedSpace) => a.min.every((v, j) => v >= b.min[j] - GEOMETRY_TOLERANCE && a.max[j] <= b.max[j] + GEOMETRY_TOLERANCE);
        if (contained(space, other) || contained(other, space)) report.problems.push('Nested enclosures need air/solid classification.');
        else if (space.min.every((v, j) => Math.max(v, other.min[j]) < Math.min(space.max[j], other.max[j]) - GEOMETRY_TOLERANCE) && !space.faceIds.some(id => other.faceIds.includes(id))) report.problems.push('Overlapping enclosure bounds need geometric review.');
    }));
    report.issueIds = [...new Set(report.issueIds)]; report.problems = [...new Set(report.problems)];
    if (report.problems.length) report.status = 'invalid';
    else if (report.openEdges.length || !report.spaces.length) report.status = 'open';
    report.volume = report.status === 'closed' ? report.spaces.reduce((sum, s) => sum + s.volume, 0) : null;
    if (cache.size > 12) cache.delete(cache.keys().next().value!); cache.set(key, report);
    return report;
}
export function spaceName(p: Project, space: DetectedSpace, index: number) { return p.room?.spaces?.[space.id]?.name || (analyseGeometry(p).spaces.length === 1 ? 'Room' : 'Space ' + (index + 1)); }
export function pointInSpace(point: Vec3, space: DetectedSpace, project: Project): boolean {
    if (point.some((v, i) => v < space.min[i] - GEOMETRY_TOLERANCE || v > space.max[i] + GEOMETRY_TOLERANCE)) return false;
    const ray = new Ray(new Vector3(...point), new Vector3(1, .371, .529).normalize()), hits: number[] = [];
    for (const id of space.faceIds) {
        const e = project.entities.find(e => e.id === id); if (!e) continue;
        const points = worldPoints(e);
        for (const tri of faceTriangles(points)) { const hit = ray.intersectTriangle(new Vector3(...points[tri[0]]), new Vector3(...points[tri[1]]), new Vector3(...points[tri[2]]), false, new Vector3()); if (hit) { const distance = hit.distanceTo(ray.origin); if (distance > GEOMETRY_TOLERANCE && !hits.some(v => Math.abs(v - distance) < GEOMETRY_TOLERANCE)) hits.push(distance); } }
    }
    return hits.length % 2 === 1;
}

export function projectedFloorArea(project: Project, space: DetectedSpace): number {
    return space.sides.reduce((sum, item) => { const e = project.entities.find(e => e.id === item.id); if (!e) return sum; const points = worldPoints(e), normal = polygonNormal(points).normalize().multiplyScalar(item.side === 0 ? -1 : 1); return normal.z < -1e-6 ? sum + polygonArea(points) * -normal.z : sum; }, 0);
}
