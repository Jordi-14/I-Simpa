/** Validate the JSON boundary before sending an atomic polygon update. Geometry is validated by the native model. */
export function parsePolygonHoles(text: string): number[][][] {
    let value: unknown;
    try { value = JSON.parse(text); }
    catch { throw Error('Exclusion holes must be valid JSON: an array of XYZ rings.'); }
    if (!Array.isArray(value) || value.some(ring => !Array.isArray(ring) || ring.length < 3 || ring.some(point => !Array.isArray(point) || point.length !== 3 || point.some(coordinate => typeof coordinate !== 'number' || !Number.isFinite(coordinate)))))
        throw Error('Each exclusion hole needs at least three XYZ points with finite coordinates.');
    return value as number[][][];
}
