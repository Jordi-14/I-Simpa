#!/usr/bin/env python3
"""Independent Pyroomacoustics first-order fields and Trimesh visibility."""

from pathlib import Path
import json, sys, time, math, os, hashlib

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/first-order-20261216"
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
sys.path[:0] = [str(ROOT / "src/workbench")]
import numpy as np
import pyroomacoustics as pra
import trimesh
from scipy import signal

pra.constants.set("num_threads", 1)
pra.constants.set("rir_hpf_enable", False)
pra.constants.set("frac_delay_length", 321)


def transform(x, f, fs):
    _, h = signal.freqz(np.asarray(x, float), worN=f, fs=fs)
    return h * np.exp(
        2j * np.pi * f * (pra.constants.get("frac_delay_length") // 2) / fs
    )


def reference(data, order):
    fs = 192000
    f = np.asarray(data["frequenciesHz"])
    points = np.asarray(data["positionsM"])
    sources = data["sources"]
    fields = np.zeros((len(data["signals"]), len(points), len(f)), complex)
    for k, hz in enumerate(f):
        walls = {}
        for p in data["patches"]:
            n = np.asarray(p["normal"])
            axis = int(np.argmax(abs(n)))
            distance = p["distance"]
            name = {
                0: ("west", "east"),
                1: ("south", "north"),
                2: ("floor", "ceiling"),
            }[axis][0 if abs(distance) < 1e-6 else 1]
            source = np.asarray(sources[0]["positionM"])
            side = "front" if source @ n > distance else "rear"
            re, im = p[side][k]
            if abs(im) > 1e-10:
                raise ValueError(
                    "This PRA scalar-energy material reference cannot represent arbitrary reflection phase"
                )
            walls[name] = pra.Material(max(0.0, 1 - re * re))
        for start in range(0, len(points), 32):
            batch = points[start : start + 32]
            room = pra.ShoeBox(
                [12, 10, 4],
                fs=fs,
                max_order=order,
                materials=walls,
                air_absorption=False,
                ray_tracing=False,
            )
            room.set_sound_speed(data["soundSpeedMs"])
            for s in sources:
                p = s["processing"]
                strength = (
                    20e-6
                    * 10 ** (p["referenceSplDb"] / 20)
                    * p["referenceDistanceM"]
                    * 10 ** (p["gainDb"] / 20)
                    * p["polarity"]
                )
                room.add_source(
                    s["positionM"],
                    signal=np.asarray([strength]),
                    delay=s["emissionDelayS"] + p["delayMs"] / 1000,
                )
            room.add_microphone_array(batch.T)
            room.compute_rir()
            premix = room.simulate(return_premix=True, recompute_rir=False)
            for si, s in enumerate(sources):
                for m in range(len(batch)):
                    fields[s["signalIndex"], start + m, k] += transform(
                        premix[si, m], np.asarray([hz]), fs
                    )[0]
    return fields


def metrics(a, b, scale=0.2):
    valid = (abs(a) > 0.01 * scale) & (abs(b) > 0.01 * scale)
    delta = abs(a - b)
    level = 20 * np.log10(abs(a[valid]) / abs(b[valid]))
    phase = np.angle(a[valid] * b[valid].conjugate(), deg=True)
    d = dict(
        samples=a.size,
        relativeSamples=int(valid.sum()),
        excludedRelative=int((~valid).sum()),
        maxPressureErrorPa=float(delta.max()),
        maxLevelErrorDb=float(np.max(abs(level))) if len(level) else 0,
        maxPhaseErrorDeg=float(np.max(abs(phase))) if len(phase) else 0,
    )
    d["passed"] = bool(
        delta.max() <= 0.01 * scale
        and (not len(level) or max(abs(level)) <= 0.05)
        and (not len(phase) or max(abs(phase)) <= 0.5)
    )
    return d


def independent_visible(origins, targets, triangles):
    mesh = trimesh.Trimesh(
        vertices=np.asarray(triangles).reshape(-1, 3),
        faces=np.arange(len(triangles) * 3).reshape(-1, 3),
        process=False,
    )
    intersector = trimesh.ray.ray_triangle.RayMeshIntersector(mesh)
    origins = np.asarray(origins, float)
    targets = np.asarray(targets, float)
    vectors = targets - origins
    length = np.linalg.norm(vectors, axis=1)
    directions = vectors / length[:, None]
    locations, rays, faces = intersector.intersects_location(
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
    q = json.loads((OUT / "qualification.json").read_text())
    result = dict(passed=True, cases=[])
    for c in q["referenceCases"]:
        directory = Path(c["directory"])
        data = json.loads((directory / "direct-input.json").read_text())
        a = np.load(directory / "direct-results.npz")
        t = time.monotonic()
        direct = reference(data, 0)
        early = reference(data, 1)
        record = dict(name=c["name"], seconds=time.monotonic() - t, components={})
        for name, expected in [
            ("direct", direct),
            ("reflected", early - direct),
            ("early", early),
        ]:
            actual = a[name + "_pressure_real"] + 1j * a[name + "_pressure_imag"]
            record["components"][name] = metrics(actual, expected)
        record["passed"] = all(v["passed"] for v in record["components"].values())
        result["passed"] &= record["passed"]
        result["cases"].append(record)
        np.savez_compressed(
            directory / "independent-reference.npz",
            frequencies=data["frequenciesHz"],
            positions=data["positionsM"],
            direct=direct,
            reflected=early - direct,
            early=early,
        )
        print(
            ("PASS " if record["passed"] else "FAIL ") + json.dumps(record), flush=True
        )
    result["versions"] = dict(
        pyroomacoustics=pra.__version__, trimesh=trimesh.__version__
    )
    result["referenceSettings"] = dict(
        sampleRate=192000,
        filterTaps=321,
        rirHighpass=False,
        maxOrder=1,
        tolerances=dict(levelDb=0.05, phaseDeg=0.5, pressureFraction=0.01),
    )
    (OUT / "independent-comparison.json").write_text(json.dumps(result, indent=2))
    print("OVERALL", result["passed"])


if __name__ == "__main__":
    main()
