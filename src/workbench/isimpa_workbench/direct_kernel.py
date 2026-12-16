"""Calibrated frequency-domain Green function for declared point radiators.

RMS convention: p = p_ref*r_ref/r * exp(-j*2*pi*f*(r/c+delay)).
Complex pressures sum within one input; mean squares sum between independent
inputs. This module is copied, hashed and executed inside each frozen run.
"""

import json, math, sys, time
from pathlib import Path
import numpy as np

VERSION = "coherent-direct-point-v1"


def air_db_m(f, t, rh, p):
    T = t + 273.15
    ratio = T / 293.15
    pr = p / 101325
    sat = 10 ** (-6.8346 * (273.16 / T) ** 1.261 + 4.6151)
    h = rh * sat / pr
    o = pr * (24 + 40400 * h * (0.02 + h) / (0.391 + h))
    n = pr * ratio ** (-0.5) * (9 + 280 * h * math.exp(-4.17 * (ratio ** (-1 / 3) - 1)))
    return (
        8.686
        * f
        * f
        * (
            1.84e-11 / pr * math.sqrt(ratio)
            + ratio ** (-2.5)
            * (
                0.01275 * math.exp(-2239.1 / T) / (o + f * f / o)
                + 0.1068 * math.exp(-3352 / T) / (n + f * f / n)
            )
        )
    )


def visibility(source, points, triangles):
    """Two-sided opaque segments; endpoints are excluded from obstruction."""
    points = np.asarray(points, float)
    triangles = np.asarray(triangles, float)
    visible = np.ones(len(points), bool)
    if triangles.size == 0:
        return visible
    for start in range(0, len(points), 128):
        target = points[start : start + 128]
        direction = target - source
        for lo in range(0, len(triangles), 256):
            tri = triangles[lo : lo + 256]
            a = tri[:, 0]
            e1 = tri[:, 1] - a
            e2 = tri[:, 2] - a
            h = np.cross(direction[:, None, :], e2[None, :, :])
            det = np.einsum("tq,ptq->pt", e1, h)
            valid = np.abs(det) > 1e-12
            inv = np.divide(1.0, det, out=np.zeros_like(det), where=valid)
            s = source - a
            u = np.einsum("tq,ptq->pt", s, h) * inv
            q = np.cross(s, e1)
            v = np.einsum("pq,tq->pt", direction, q) * inv
            t = np.einsum("tq,tq->t", e2, q)[None, :] * inv
            blocked = (
                valid
                & (u >= -1e-9)
                & (v >= -1e-9)
                & (u + v <= 1 + 1e-9)
                & (t > 1e-7)
                & (t < 1 - 1e-7)
            )
            visible[start : start + len(target)] &= ~np.any(blocked, axis=1)
    return visible


def calculate(data, progress=lambda value: None):
    frequencies = np.asarray(data["frequenciesHz"], float)
    points = np.asarray(data["positionsM"], float)
    c = data["soundSpeedMs"]
    groups = data["signals"]
    sources = data["sources"]
    shape = (len(points), len(frequencies))
    pressure = np.zeros((len(groups), *shape), complex)
    per_source = []
    distances = []
    visible_source = []
    air = np.asarray(
        [
            air_db_m(f, *data["atmosphere"]) if data["settings"]["airAbsorption"] else 0
            for f in frequencies
        ]
    )
    for i, source in enumerate(sources):
        p = source["processing"]
        position = np.asarray(source["positionM"])
        r = np.linalg.norm(points - position, axis=1)
        if np.any(r < 0.01):
            raise ValueError(
                "A receiver is within 1 cm of a point radiator; move it outside the singular source region"
            )
        visible = (
            visibility(position, points, data["trianglesM"])
            if data["settings"]["occlusion"]
            else np.ones(len(points), bool)
        )
        ref = p["referenceDistanceM"]
        if p["model"] == "ideal_point":
            response = np.full(
                len(frequencies), 20e-6 * 10 ** (p["referenceSplDb"] / 20), complex
            )
            phase_distance = r[:, None]
        else:
            lookup = {row[0]: complex(row[1], row[2]) for row in p["response"]}
            if any(f not in lookup for f in frequencies):
                raise ValueError(
                    "Complex calibration lacks a requested frequency; phase is not interpolated"
                )
            response = np.asarray([lookup[f] for f in frequencies])
            phase_distance = r[:, None] - (
                ref if p["phaseIncludesReferenceTravel"] else 0
            )
            if np.any(r < ref):
                raise ValueError(
                    "Complex point calibration cannot be extrapolated inside its reference distance"
                )
        delay = source["emissionDelayS"] + p["delayMs"] / 1000
        factor = p["polarity"] * 10 ** (p["gainDb"] / 20) * ref / r[:, None]
        field = (
            response[None, :]
            * factor
            * np.exp(
                -1j * 2 * np.pi * frequencies[None, :] * (phase_distance / c + delay)
            )
            * 10 ** (-air[None, :] * (r[:, None] - ref) / 20)
            * visible[:, None]
        )
        pressure[source["signalIndex"]] += field
        per_source.append(field)
        distances.append(r)
        visible_source.append(visible)
        progress((i + 1) / len(sources) * 0.95)
    total = np.sum(np.abs(pressure) ** 2, axis=0)
    threshold = np.maximum(
        np.max(np.abs(pressure), axis=1, keepdims=True) * 1e-8, 1e-10
    )
    valid = np.abs(pressure) > threshold
    return {
        "pressure_real": pressure.real,
        "pressure_imag": pressure.imag,
        "phase_valid": valid.astype("uint8"),
        "total_pa2": total,
        "source_real": np.asarray(per_source).real,
        "source_imag": np.asarray(per_source).imag,
        "distance_m": np.asarray(distances),
        "visible": np.asarray(visible_source, dtype="uint8"),
    }


def main():
    root = Path(sys.argv[1]).resolve()
    data = json.loads(root.read_text())

    def update(value):
        target = root.parent / "direct-progress.json"
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps({"fraction": value}))
        tmp.replace(target)

    result = calculate(data, update)
    np.savez_compressed(root.parent / "direct-results.npz", **result)
    update(1.0)
    print("Coherent direct calculation complete", flush=True)


if __name__ == "__main__":
    main()
