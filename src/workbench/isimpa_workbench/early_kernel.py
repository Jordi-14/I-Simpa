"""Conventional first-order specular paths on frozen finite planar patches.

No diffraction or finite-boundary pressure correction is implied by a valid
centre ray. Direct spreading/phase/calibration reuse the qualified point kernel.
"""

import copy, hashlib, json, math, sys
from pathlib import Path
import numpy as np

try:
    import direct_kernel as direct
except ImportError:
    from . import direct_kernel as direct

VERSION = "coherent-first-order-v1"
EPS = 1e-7


def visible_segments(origins, targets, triangles):
    origins = np.asarray(origins, float)
    targets = np.asarray(targets, float)
    triangles = np.asarray(triangles, float)
    result = np.ones(len(targets), bool)
    for start in range(0, len(targets), 64):
        o = origins[start : start + 64]
        direction = targets[start : start + 64] - o
        for lo in range(0, len(triangles), 256):
            tri = triangles[lo : lo + 256]
            a = tri[:, 0]
            e1 = tri[:, 1] - a
            e2 = tri[:, 2] - a
            h = np.cross(direction[:, None, :], e2[None, :, :])
            det = np.einsum("tq,ptq->pt", e1, h)
            valid = abs(det) > 1e-12
            inv = np.divide(1.0, det, out=np.zeros_like(det), where=valid)
            s = o[:, None, :] - a[None, :, :]
            u = np.einsum("ptq,ptq->pt", s, h) * inv
            q = np.cross(s, e1[None, :, :])
            v = np.einsum("pq,ptq->pt", direction, q) * inv
            t = np.einsum("tq,ptq->pt", e2, q) * inv
            blocked = (
                valid
                & (u >= -1e-9)
                & (v >= -1e-9)
                & (u + v <= 1 + 1e-9)
                & (t > EPS)
                & (t < 1 - EPS)
            )
            result[start : start + len(o)] &= ~np.any(blocked, axis=1)
    return result


def ring_contains(points, ring):
    inside = np.zeros(len(points), bool)
    edge = np.zeros(len(points), bool)
    ring = np.asarray(ring, float)
    for a, b in zip(ring, np.roll(ring, -1, axis=0)):
        d = b - a
        den = float(d @ d)
        if den == 0:
            continue
        t = np.clip(((points - a) @ d) / den, 0, 1)
        edge |= np.linalg.norm(points - a - t[:, None] * d, axis=1) < EPS
        crossing = (a[1] > points[:, 1]) != (b[1] > points[:, 1])
        intersection = a[0] + (points[:, 1] - a[1]) * d[0] / (
            d[1] if abs(d[1]) > 1e-30 else 1e-30
        )
        inside ^= crossing & (points[:, 0] < intersection)
    return inside, edge


def contains(points, patch):
    uv = np.column_stack(
        [points @ np.asarray(patch["u"]), points @ np.asarray(patch["v"])]
    )
    inside, edge = ring_contains(uv, patch["rings"][0])
    valid = inside & ~edge
    for ring in patch["rings"][1:]:
        hole, boundary = ring_contains(uv, ring)
        valid &= ~(hole | boundary)
    return valid, edge, uv


def owners_at(uv, patch):
    owners = []
    for face in patch["faces"]:
        a, b, c = np.asarray(face["uv"], float)
        ab = b - a
        ac = c - a
        ap = np.asarray(uv) - a
        den = ab[0] * ac[1] - ab[1] * ac[0]
        if abs(den) < 1e-15:
            continue
        u = (ap[0] * ac[1] - ap[1] * ac[0]) / den
        v = (ab[0] * ap[1] - ab[1] * ap[0]) / den
        if u >= -1e-7 and v >= -1e-7 and u + v <= 1 + 1e-7:
            owners.append(face)
    unique = {f["id"]: f for f in owners}
    return [unique[k] for k in sorted(unique)]


def point_path(
    data, source, receiver, order, field, length, bounce=None, patch=None, uv=None
):
    p = source["processing"]
    owners = owners_at(uv, patch) if patch else []
    identity = hashlib.sha256(
        json.dumps(
            [source["id"], receiver["id"], patch["id"] if patch else "direct"],
            sort_keys=True,
        ).encode()
    ).hexdigest()[:32]
    points = (
        [source["positionM"]]
        + ([list(map(float, bounce))] if bounce is not None else [])
        + [data["positionsM"][receiver["start"]]]
    )
    return dict(
        id="path-" + identity,
        sourceId=source["id"],
        sourceName=source["name"],
        signalId=data["signals"][source["signalIndex"]]["id"],
        receiverId=receiver["id"],
        receiverName=receiver["name"],
        order=order,
        propagationTimeS=length / data["soundSpeedMs"],
        arrivalS=length / data["soundSpeedMs"]
        + source["emissionDelayS"]
        + p["delayMs"] / 1000,
        lengthM=length,
        patchId=patch["id"] if patch else None,
        surfaceIds=[f["id"] for f in owners],
        surfaceNames=[f["name"] for f in owners],
        groups=sorted({f["group"] for f in owners}),
        pointsM=points,
        realPa=field.real.tolist(),
        imaginaryPa=field.imag.tolist(),
        incidenceCosine=(
            float(
                abs(
                    np.dot(
                        (np.asarray(source["positionM"]) - bounce)
                        / np.linalg.norm(np.asarray(source["positionM"]) - bounce),
                        patch["normal"],
                    )
                )
            )
            if patch
            else None
        ),
        boundary=patch["provenance"] if patch else [],
        timeMeaning="Geometric propagation plus explicit source/channel delay; arbitrary source/boundary filter group delay is not a resolved impulse arrival",
    )


def calculate(data, progress=lambda value: None):
    base = direct.calculate(data, lambda f: progress(f * 0.08))
    dsrc = base["source_real"] + 1j * base["source_imag"]
    dgroup = base["pressure_real"] + 1j * base["pressure_imag"]
    reflected = np.zeros_like(dsrc)
    points = np.asarray(data["positionsM"], float)
    triangles = np.asarray(data["trianglesM"], float)
    paths = []
    point_receivers = {r["start"]: r for r in data["receivers"] if r["kind"] == "point"}
    diagnostics = dict(
        candidates=0,
        accepted=0,
        outsidePatch=0,
        oppositeSide=0,
        boundaryAmbiguous=0,
        blockedLeg=0,
        pathLimit=0,
        visibilityTriangleTests=0,
    )
    for si, source in enumerate(data["sources"]):
        for pos, receiver in point_receivers.items():
            if base["visible"][si, pos]:
                paths.append(
                    point_path(
                        data,
                        source,
                        receiver,
                        0,
                        dsrc[si, pos],
                        float(base["distance_m"][si, pos]),
                    )
                )
        s = np.asarray(source["positionM"], float)
        for pi, patch in enumerate(data["patches"]):
            n = np.asarray(patch["normal"])
            distance = patch["distance"]
            sd = float(s @ n - distance)
            rd = points @ n - distance
            diagnostics["candidates"] += len(points)
            same = (sd * rd > EPS**2) & (abs(rd) > EPS) & (abs(sd) > EPS)
            diagnostics["oppositeSide"] += int(np.count_nonzero(~same))
            image = s - 2 * sd * n
            den = sd + rd
            t = np.divide(sd, den, out=np.zeros_like(rd), where=abs(den) > EPS)
            bounce = image[None, :] + t[:, None] * (points - image[None, :])
            inside, edge, uv = contains(bounce, patch)
            diagnostics["boundaryAmbiguous"] += int(np.count_nonzero(same & edge))
            diagnostics["outsidePatch"] += int(np.count_nonzero(same & ~inside))
            length = np.linalg.norm(points - image, axis=1)
            time_ok = (
                length / data["soundSpeedMs"]
                <= data["earlySettings"]["maxPathMs"] / 1000
            )
            diagnostics["pathLimit"] += int(np.count_nonzero(same & inside & ~time_ok))
            indices = np.flatnonzero(same & inside & time_ok)
            if not len(indices):
                continue
            diagnostics["visibilityTriangleTests"] += 2 * len(indices) * len(triangles)
            if diagnostics["visibilityTriangleTests"] > 300_000_000:
                raise ValueError(
                    "Reflection visibility budget exceeded; reduce the receiver grid or source selection"
                )
            b = bounce[indices]
            clear = direct.visibility(s, b, triangles) & visible_segments(
                points[indices], b, triangles
            )
            diagnostics["blockedLeg"] += int(np.count_nonzero(~clear))
            indices = indices[clear]
            if not len(indices):
                continue
            definition = dict(
                data,
                sources=[dict(source, positionM=image.tolist())],
                positionsM=points[indices].tolist(),
                trianglesM=[],
                settings=dict(data["settings"], occlusion=False),
            )
            contribution = direct.calculate(definition)
            field = contribution["source_real"][0] + 1j * contribution["source_imag"][0]
            values = np.asarray(patch["front"] if sd > 0 else patch["rear"], float)
            coefficient = values[:, 0] + 1j * values[:, 1]
            field *= coefficient[None, :]
            reflected[si, indices] += field
            diagnostics["accepted"] += len(indices)
            for row, index in enumerate(indices):
                if int(index) in point_receivers:
                    paths.append(
                        point_path(
                            data,
                            source,
                            point_receivers[int(index)],
                            1,
                            field[row],
                            float(length[index]),
                            bounce[index],
                            patch,
                            uv[index],
                        )
                    )
            progress(
                0.08
                + 0.87
                * (si * len(data["patches"]) + pi + 1)
                / (len(data["sources"]) * len(data["patches"]))
            )
    rgroup = np.zeros_like(dgroup)
    for si, source in enumerate(data["sources"]):
        rgroup[source["signalIndex"]] += reflected[si]
    combined = dgroup + rgroup
    result = dict(base)
    for name, group, src in [
        ("direct", dgroup, dsrc),
        ("reflected", rgroup, reflected),
        ("early", combined, dsrc + reflected),
    ]:
        threshold = np.maximum(np.max(abs(group), axis=1, keepdims=True) * 1e-8, 1e-10)
        result.update(
            {
                name + "_pressure_real": group.real,
                name + "_pressure_imag": group.imag,
                name + "_phase_valid": (abs(group) > threshold).astype("uint8"),
                name + "_total_pa2": np.sum(abs(group) ** 2, axis=0),
                name + "_source_real": src.real,
                name + "_source_imag": src.imag,
            }
        )
    paths.sort(key=lambda p: (p["receiverId"], p["arrivalS"], p["sourceId"], p["id"]))
    pathdata = dict(
        schema="isimpa.early-paths/1",
        version=VERSION,
        frequenciesHz=data["frequenciesHz"],
        paths=paths,
        diagnostics=diagnostics,
        sources=data["sources"],
        receivers=[r for r in data["receivers"] if r["kind"] == "point"],
        surfaces=data["surfaceContext"],
        patches=[
            {k: p[k] for k in ("id", "normal", "distance", "areaM2", "provenance")}
            for p in data["patches"]
        ],
        settings=data["earlySettings"],
        soundSpeedMs=data["soundSpeedMs"],
        scope="Conventional direct + first-order specular centre rays. No diffraction, finite-footprint wave correction, higher orders, diffuse field or SPPS tail.",
    )
    return result, pathdata


def main():
    path = Path(sys.argv[1]).resolve()
    data = json.loads(path.read_text())

    def update(value):
        target = path.parent / "direct-progress.json"
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps({"fraction": value}))
        tmp.replace(target)

    result, paths = calculate(data, update)
    np.savez_compressed(path.parent / "direct-results.npz", **result)
    (path.parent / "early-paths.json").write_text(
        json.dumps(paths, allow_nan=False, separators=(",", ":"))
    )
    update(1.0)
    print(
        "First-order reflection calculation complete: "
        + str(len(paths["paths"]))
        + " point paths",
        flush=True,
    )


if __name__ == "__main__":
    main()
