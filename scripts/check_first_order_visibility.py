#!/usr/bin/env python3
"""Independent actual-theatre segment and finite-patch checks using Trimesh."""

from pathlib import Path
import copy, hashlib, json, sys, time
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/workbench")]
from isimpa_workbench.early_kernel import calculate
from isimpa_workbench.native_planar import geometry_library

OUT = ROOT / "build/first-order-20261216"


class Reference:
    def __init__(self, triangles):
        self.mesh = trimesh.Trimesh(
            vertices=np.asarray(triangles).reshape(-1, 3),
            faces=np.arange(len(triangles) * 3).reshape(-1, 3),
            process=False,
        )
        self.ray = trimesh.ray.ray_triangle.RayMeshIntersector(self.mesh)

    def visible(self, origins, targets):
        origins = np.asarray(origins, float)
        targets = np.asarray(targets, float)
        vectors = targets - origins
        length = np.linalg.norm(vectors, axis=1)
        directions = vectors / length[:, None]
        locations, rays, faces = self.ray.intersects_location(
            origins, directions, multiple_hits=True
        )
        result = np.ones(len(targets), bool)
        for p, r in zip(locations, rays):
            d = np.linalg.norm(p - origins[r])
            tol = max(1e-6, length[r] * 1e-7)
            if tol < d < length[r] - tol:
                result[r] = False
        return result


def main():
    q = json.loads((OUT / "laboratori-qualification.json").read_text())
    directory = Path(q["runs"][0]["directory"])
    data = json.loads((directory / "direct-input.json").read_text())
    raw = np.load(directory / "direct-results.npz")
    ref = Reference(data["trianglesM"])
    points = np.asarray(data["positionsM"])
    t = time.monotonic()
    direct = []
    for i, source in enumerate(data["sources"]):
        expected = ref.visible(
            np.repeat([source["positionM"]], len(points), axis=0), points
        )
        actual = raw["visible"][i].astype(bool)
        direct.append(
            dict(
                sourceId=source["id"],
                samples=len(points),
                mismatches=int(np.count_nonzero(expected != actual)),
                passed=bool(np.array_equal(expected, actual)),
            )
        )
    # All original point receivers plus a predeclared evenly spaced map subset.
    selected = sorted(
        set(
            [r["start"] for r in data["receivers"] if r["kind"] == "point"]
            + np.linspace(0, len(points) - 1, 64, dtype=int).tolist()
        )
    )
    probe = copy.deepcopy(data)
    probe["positionsM"] = points[selected].tolist()
    probe["receivers"] = [
        dict(
            id="probe-" + str(index),
            name="Probe " + str(index),
            kind="point",
            count=1,
            start=i,
            group="Validation probes",
        )
        for i, index in enumerate(selected)
    ]
    result, bundle = calculate(probe)
    actual = {
        (p["sourceId"], p["receiverId"], p["patchId"])
        for p in bundle["paths"]
        if p["order"] == 1
    }
    expected = set()
    ambiguous = 0
    candidates = 0
    s = geometry_library()
    pnts = np.asarray(probe["positionsM"])
    for source in data["sources"]:
        origin = np.asarray(source["positionM"])
        for patch in data["patches"]:
            n = np.asarray(patch["normal"])
            plane = n * patch["distance"]
            sd = (origin - plane) @ n
            rd = (pnts - plane) @ n
            same = (sd * rd > 1e-14) & (abs(rd) > 1e-7) & (abs(sd) > 1e-7)
            image = trimesh.transform_points(
                [origin], trimesh.transformations.reflection_matrix(plane, n)
            )[0]
            b, valid = trimesh.intersections.plane_lines(
                plane,
                n,
                np.asarray([np.repeat([image], len(pnts), axis=0), pnts]),
                line_segments=False,
            )
            indices = np.flatnonzero(valid)
            inside = np.zeros(len(indices), bool)
            for face in patch["faces"]:
                tri = np.repeat([face["points"]], len(indices), axis=0)
                coords = trimesh.triangles.points_to_barycentric(tri, b)
                inside |= np.all(coords >= -1e-9, axis=1) & np.all(
                    coords <= 1 + 1e-9, axis=1
                )
            uv = np.column_stack(
                [b @ np.asarray(patch["u"]), b @ np.asarray(patch["v"])]
            )
            poly = s.Polygon(patch["rings"][0], patch["rings"][1:])
            edge = np.array([poly.boundary.distance(s.Point(p)) < 1e-7 for p in uv])
            ambiguous += int(np.count_nonzero(edge & inside & same[indices]))
            length = np.linalg.norm(b - origin, axis=1) + np.linalg.norm(
                b - pnts[indices], axis=1
            )
            keep = (
                inside
                & ~edge
                & same[indices]
                & (
                    length / data["soundSpeedMs"]
                    <= data["earlySettings"]["maxPathMs"] / 1000
                )
            )
            ids = indices[keep]
            bounce = b[keep]
            candidates += len(ids)
            if not len(ids):
                continue
            clear = ref.visible(
                np.repeat([origin], len(ids), axis=0), bounce
            ) & ref.visible(pnts[ids], bounce)
            for index in ids[clear]:
                expected.add(
                    (source["id"], probe["receivers"][index]["id"], patch["id"])
                )
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    proof = dict(
        nativeRunId=q["runs"][0]["runId"],
        frozenInputSha256=hashlib.sha256(
            (directory / "direct-input.json").read_bytes()
        ).hexdigest(),
        passed=all(r["passed"] for r in direct) and not missing and not extra,
        reference="Trimesh ray_triangle + Rtree, reflection_matrix, plane_lines and triangle barycentrics; GEOS boundary-distance exclusion",
        version=trimesh.__version__,
        direct=direct,
        reflectionProbePoints=len(selected),
        candidateLegPairs=candidates,
        expectedReflections=len(expected),
        actualReflections=len(actual),
        missing=missing,
        extra=extra,
        ambiguousBoundaryExcluded=ambiguous,
        seconds=time.monotonic() - t,
        scope="Actual theatre triangles and physical patch input; direct visibility at every retained point, full reflection candidate/leg comparison at all listeners plus 64 fixed map probes. No diffraction/finite-footprint or manufacturer qualification.",
    )
    (OUT / "theatre-visibility.json").write_text(json.dumps(proof, indent=2))
    print(json.dumps(proof, indent=2))
    assert proof["passed"]


if __name__ == "__main__":
    main()
