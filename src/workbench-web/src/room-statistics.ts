import {atmosphericAbsorption,airEnergyLoss} from './atmosphere';
import { Spectrum } from './bands';
import { BANDS, Project, mat } from './domain';
import { DetectedSpace, isPanel, pointInSpace, polygonArea, worldPoints } from './geometry';

function roomSurfaces(project: Project, space: DetectedSpace) {
    const ids = new Set(space.faceIds);
    return project.entities.filter(e => e.kind === 'surface' && e.enabled &&
        (ids.has(e.id) || (isPanel(e) && pointInSpace(e.position, space, project))));
}

// Only inputs used by the statistical preview invalidate it. Selection, display
// colors, source/receiver edits, noise do not enter these formulas. Atmosphere does affect decay.
export function roomStatisticsKey(project: Project, space: DetectedSpace) {
    const surfaces = roomSurfaces(project, space);
    const definitions = [...new Set(surfaces.flatMap(e => [mat(e.material, project).id,...(isPanel(e)&&e.rearMaterial?[mat(e.rearMaterial,project).id]:[])]))]
        .map(id => { const m = mat(id, project); return [m.id, m.name, m.alpha, m.side || 'both']; });
    return JSON.stringify([space.id, space.volume,project.settings.temperature,project.settings.humidity,project.settings.pressure??101325,
        surfaces.map(e => [e.id, e.position, e.rotation, e.polygon, e.material,e.rearMaterial, isPanel(e)]), definitions]);
}

export function roomStatistics(project: Project, space: DetectedSpace) {
    const byMaterial = new Map<string, { name: string; area: number }>();
    let area = 0;
    const absorption: Spectrum = BANDS.map(() => 0);
    roomSurfaces(project, space).forEach(e => {
        const front = mat(e.material, project),faceArea=polygonArea(worldPoints(e));
        const sides=[{m:front,exposed:faceArea}];
        if(isPanel(e)&&(e.rearMaterial||front.side!=='one'))sides.push({m:mat(e.rearMaterial||e.material,project),exposed:faceArea});
        sides.forEach(({m,exposed})=>{
        area += exposed;
        m.alpha.forEach((a, i) => {
            if (a === null) absorption[i] = null;
            else if (absorption[i] !== null) absorption[i] = absorption[i]! + exposed * a;
        });
        const old = byMaterial.get(m.id);
        if (old) old.area += exposed;
        else byMaterial.set(m.id, { name: m.name, area: exposed });
        });
    });
    const average = absorption.map(a => a === null ? null : area ? a / area : 0);
    const airDb=BANDS.map(f=>atmosphericAbsorption(f,project.settings.temperature,project.settings.humidity,project.settings.pressure??101325)),airArea=airDb.map(v=>4*airEnergyLoss(v)*space.volume);
    return { area, absorption, average, airDb,airArea, byMaterial: [...byMaterial.values()],
        sabine: absorption.map((a,i) => a === null ? null : .163 * space.volume / (a+airArea[i])),
        eyring: average.map((a,i) => a === null ? null : a === 1 ? 0 : .163 * space.volume / (-area * Math.log(1 - a)+airArea[i])) };
}
