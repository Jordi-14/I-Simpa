#!/usr/bin/env python3
"""Independent, pinned free-software comparisons for the direct point model.

Run with build/free-reference-20261216/env/bin/python. References use the real
Pyroomacoustics Room/RIR/simulate API, not a second local Green-function formula.
Only its documented common filter latency is removed. No fitted normalization.
"""

from __future__ import annotations

import copy
import csv
import hashlib
import importlib.metadata
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/free-reference-20261216"
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
os.environ["MPLCONFIGDIR"] = str(OUT / "matplotlib-cache")
sys.path.insert(0, str(ROOT / "src/workbench"))
import numpy as np
import pyroomacoustics as pra
from scipy import signal
from isimpa_workbench.direct_kernel import calculate, air_db_m

pra.constants.set("num_threads", 1)
pra.constants.set("rir_hpf_enable", False)
pra.constants.set("frac_delay_length", 321)
AIR_PATH = (
    OUT / "acoustic-toolbox-reference/acoustic_toolbox/standards/iso_9613_1_1993.py"
)
spec = importlib.util.spec_from_file_location("independent_iso9613", AIR_PATH)
iso = importlib.util.module_from_spec(spec)
spec.loader.exec_module(iso)
TOL = dict(
    levelDb=0.05,
    phaseDeg=0.5,
    complexFractionOfFixedReference=0.01,
    relativeTestFloorFraction=0.01,
    airRelative=1e-9,
    airAbsoluteDbM=1e-12,
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def alpha_reference(frequencies, atmosphere):
    # Low-level ISO equations use RH percent, Kelvin, and kPa. These are unit
    # conversions, not an empirically fitted correction to the coefficients.
    temp, rh_percent, pressure_pa = atmosphere
    temperature, pressure = temp + 273.15, pressure_pa / 1000
    h = iso.molar_concentration_water_vapour(
        rh_percent, iso.saturation_pressure(temperature), pressure
    )
    oxygen = iso.relaxation_frequency_oxygen(pressure, h)
    nitrogen = iso.relaxation_frequency_nitrogen(pressure, temperature, h)
    return iso.attenuation_coefficient(
        pressure,
        temperature,
        iso.REFERENCE_PRESSURE,
        iso.REFERENCE_TEMPERATURE,
        nitrogen,
        oxygen,
        np.asarray(frequencies, float),
    )


def config(signal_id="common", **changes):
    result = dict(
        model="ideal_point",
        gainDb=0.0,
        delayMs=0.0,
        polarity=1,
        signalId=signal_id,
        signalName=signal_id,
        referenceSplDb=80.0,
        referenceDistanceM=1.0,
        idealAssumptionConfirmed=True,
    )
    result.update(changes)
    return result


def source(position, processing=None, emission=0.0, fir=None):
    return dict(
        positionM=position,
        processing=processing or config(),
        emissionDelayS=emission,
        referenceFir=fir or [1.0],
    )


def case(name, sources, points, frequencies=None, room=None):
    frequencies = frequencies or [
        20,
        31.5,
        50,
        63,
        125,
        250,
        500,
        1000,
        2000,
        4000,
        8000,
        16000,
        20000,
    ]
    groups = list(dict.fromkeys(s["processing"]["signalId"] for s in sources))
    for i, s in enumerate(sources):
        s.update(
            id="S" + str(i + 1),
            name="S" + str(i + 1),
            signalIndex=groups.index(s["processing"]["signalId"]),
        )
    return dict(
        name=name,
        data=dict(
            version="coherent-direct-point-v1",
            frequenciesHz=frequencies,
            settings=dict(airAbsorption=False, occlusion=bool(room)),
            sources=sources,
            signals=[dict(id=g, name=g) for g in groups],
            positionsM=points,
            trianglesM=[],
            soundSpeedMs=343.23197767690584,
            atmosphere=[20, 50, 101325],
        ),
        referenceRoom=room,
    )


def rectangles_triangles(polygon, rectangles, height=3.0):
    triangles = []
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        q = [
            [a[0], a[1], 0],
            [b[0], b[1], 0],
            [b[0], b[1], height],
            [a[0], a[1], height],
        ]
        triangles.extend([[q[0], q[1], q[2]], [q[0], q[2], q[3]]])
    for x0, x1, y0, y1 in rectangles:
        for z in [0, height]:
            q = [[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]]
            triangles.extend([[q[0], q[1], q[2]], [q[0], q[2], q[3]]])
    return triangles


def fixtures():
    origin = [5, 5, 2]
    points = [
        [6, 5, 2],
        [7, 5, 2],
        [10, 5, 2],
        [25, 5, 2],
        [8.3, 9.7, 1.1],
        [2.5, 3.8, 4.2],
    ]
    cases = [case("absolute-calibration-and-spreading", [source(origin)], points)]
    cases.append(
        case(
            "reference-distance-2m",
            [source(origin, config(referenceDistanceM=2.0))],
            points,
        )
    )
    pair = [source(origin), source(origin)]
    cases.append(case("coherent-colocated-pair", copy.deepcopy(pair), points))
    independent = copy.deepcopy(pair)
    independent[1]["processing"] = config("independent")
    cases.append(case("independent-colocated-pair", independent, points))
    reversed_pair = copy.deepcopy(pair)
    reversed_pair[1]["processing"]["polarity"] = -1
    cases.append(case("polarity-null", reversed_pair, points))
    delayed = copy.deepcopy(pair)
    delayed[1]["processing"]["delayMs"] = 2
    cases.append(case("2ms-delay-comb", delayed, points, list(range(100, 2001, 10))))
    varied = [
        source([3, 5, 2], config(gainDb=-2.3, delayMs=2.125), emission=0.0015),
        source([8, 5.75, 2.4], config(polarity=-1)),
    ]
    cases.append(case("separated-gain-delay-polarity", varied, points))
    for measured in [False, True]:
        fir = [0.6, -0.2, 0.15]
        c = case(
            "complex-FIR-" + ("measured-reference" if measured else "origin-reference"),
            [source(origin, config(gainDb=1.5, delayMs=2.125), fir=fir)],
            points,
        )
        f = np.asarray(c["data"]["frequenciesHz"])
        _, hf = signal.freqz(fir, worN=f, fs=192000)
        response = (
            0.2
            * hf
            * np.exp(
                -2j * np.pi * f * (1 / c["data"]["soundSpeedMs"] if measured else 0)
            )
        )
        c["data"]["sources"][0]["processing"].update(
            model="complex_point",
            phaseIncludesReferenceTravel=measured,
            response=[
                [float(hz), float(v.real), float(v.imag)] for hz, v in zip(f, response)
            ],
        )
        # None of these receiver distances is below the calibrated reference.
        cases.append(c)
    polygon = [[0, 0], [6, 0], [6, 2], [2, 2], [2, 6], [0, 6]]
    c = case(
        "nonconvex-visibility",
        [source([4, 1, 1.5])],
        [[1, 1, 1.5], [1, 2.4, 1.5], [1, 3, 1.5], [1, 4, 1.5], [1, 5, 2]],
        [125, 250, 1000, 4000],
        room=dict(corners=polygon, height=3),
    )
    c["data"]["trianglesM"] = rectangles_triangles(
        polygon, [(0, 6, 0, 2), (0, 2, 2, 6)]
    )
    c["expectedVisibility"] = [[1, 1, 0, 0, 0]]
    cases.append(c)
    polygon = [
        [0, 0],
        [2.95, 0],
        [2.95, 2.5],
        [3.05, 2.5],
        [3.05, 0],
        [6, 0],
        [6, 6],
        [3.05, 6],
        [3.05, 3.5],
        [2.95, 3.5],
        [2.95, 6],
        [0, 6],
    ]
    c = case(
        "finite-door-aperture",
        [source([1, 3, 1.5])],
        [[5, 3, 1.5], [5, 1, 1.5], [5, 5, 1.5], [5, 2.2, 2], [5, 1.5, 1.5]],
        [125, 250, 1000, 4000],
        room=dict(corners=polygon, height=3),
    )
    c["data"]["trianglesM"] = rectangles_triangles(
        polygon, [(0, 2.95, 0, 6), (2.95, 3.05, 2.5, 3.5), (3.05, 6, 0, 6)]
    )
    c["expectedVisibility"] = [[1, 0, 0, 1, 0]]
    cases.append(c)
    reverse = copy.deepcopy(c)
    reverse["name"] = "finite-door-reversed-winding"
    reverse["data"]["trianglesM"] = [t[::-1] for t in reverse["data"]["trianglesM"]]
    cases.append(reverse)
    air = case(
        "air-attenuated-field",
        [source(origin)],
        points,
        [50, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 10000],
    )
    air["data"]["settings"]["airAbsorption"] = True
    cases.append(air)
    # Actual native captures, including physical polygon-cell receiver positions.
    old = ROOT / "build/coherent-direct-20261215"
    q = json.loads((old / "qualification.json").read_text())
    for entry in q["runs"]:
        if entry["scenarioName"] == "Free field control":
            continue
        directory = old / "demo-session/runs" / entry["runId"]
        data = json.loads((directory / "direct-input.json").read_text())
        freefield = any(s["name"] == "Free source" for s in data["sources"])
        cases.append(
            dict(
                name=(
                    "captured-empty-geometry-control"
                    if freefield
                    else "captured-ideal-"
                    + entry["scenarioName"].lower().replace(" ", "-")
                ),
                data=data,
                captureDirectory=str(directory),
                referenceRoom=None,
            )
        )
    lab = json.loads((old / "laboratori-qualification.json").read_text())
    for i, entry in enumerate(lab["runs"]):
        paths = list(
            old.glob(
                "laboratori-session-*/runs/" + entry["runId"] + "/direct-input.json"
            )
        )
        assert len(paths) == 1
        directory = paths[0].parent
        data = json.loads(paths[0].read_text())
        cases.append(
            dict(
                name="captured-laboratori-" + str(i + 1),
                data=data,
                captureDirectory=str(directory),
                referenceRoom=None,
                visibilityScope="Only captured unoccluded paths; bounding-box reference does not validate theatre visibility",
            )
        )
    return cases


def fourier(samples, frequencies, fs):
    nonzero = np.flatnonzero(samples)
    if not len(nonzero):
        return np.zeros(len(frequencies), complex)
    a, b = int(nonzero[0]), int(nonzero[-1]) + 1
    # Exact zero trimming preserves the original time reference, including
    # physical/source delays; it is not peak alignment or window fitting.
    values = np.asarray(samples[a:b], float)
    f = np.asarray(frequencies, float)
    if len(f) > 2 and np.allclose(np.diff(f), f[1] - f[0], rtol=0, atol=1e-10):
        h = signal.czt(
            values,
            m=len(f),
            w=np.exp(-2j * np.pi * (f[1] - f[0]) / fs),
            a=np.exp(2j * np.pi * f[0] / fs),
        )
    else:
        _, h = signal.freqz(values, worN=f, fs=fs)
    return h * np.exp(-2j * np.pi * np.asarray(frequencies) * a / fs)


def reference(case, fs=192000):
    data = case["data"]
    points = np.asarray(data["positionsM"], float)
    f = np.asarray(data["frequenciesHz"], float)
    sources = data["sources"]
    result = np.zeros((len(sources), len(points), len(f)), complex)
    visible = np.zeros((len(sources), len(points)), bool)
    common = np.zeros((len(data["signals"]), len(points), len(f)), complex)
    latency = pra.constants.get("frac_delay_length") // 2
    delay_notes = []
    for start in range(0, len(points), 32):
        batch = points[start : start + 32]
        spec = case.get("referenceRoom")
        if spec:
            room = pra.Room.from_corners(
                np.asarray(spec["corners"], float).T,
                fs=fs,
                max_order=0,
                materials=pra.Material(0.0),
                air_absorption=False,
                ray_tracing=False,
            )
            room.extrude(spec["height"], materials=pra.Material(0.0))
            shift = np.zeros(3)
        else:
            bounds = np.vstack([points, np.asarray([s["positionM"] for s in sources])])
            shift = bounds.min(axis=0) - 2
            size = bounds.max(axis=0) - shift + 2
            room = pra.ShoeBox(
                size,
                fs=fs,
                max_order=0,
                materials=pra.Material(0.0),
                air_absorption=False,
                ray_tracing=False,
            )
        room.set_sound_speed(data["soundSpeedMs"])
        for source in sources:
            p = source["processing"]
            pref = 20e-6 * 10 ** (p.get("referenceSplDb", 80) / 20)
            # PRA 0.11 compute_ism_rir is attenuation/distance (no 4π factor).
            # This input-only conversion is fixed by the declared 1 m calibration.
            strength = (
                pref
                * p["referenceDistanceM"]
                * 10 ** (p["gainDb"] / 20)
                * p["polarity"]
            )
            fir = source.get("referenceFir", [1.0])
            delay = source["emissionDelayS"] + p["delayMs"] / 1000
            exact = delay * fs
            quantized = math.floor(exact)
            if abs(exact - round(exact)) > 1e-7:
                raise ValueError(
                    "Unmatched sub-sample source delay; profile does not silently quantize it"
                )
            delay_notes.append(dict(requestedS=delay, referenceSamples=quantized))
            room.add_source(
                np.asarray(source["positionM"]) - shift,
                signal=strength * np.asarray(fir),
                delay=delay,
            )
        room.add_microphone_array(batch.T - shift[:, None])
        room.compute_rir()
        premix = room.simulate(return_premix=True, recompute_rir=False)
        correction = np.exp(2j * np.pi * f * latency / fs)
        for s, source in enumerate(sources):
            for m in range(len(batch)):
                visible[s, start + m] = bool(np.any(room.rir[m][s]))
                result[s, start + m] = fourier(premix[s, m], f, fs) * correction
        if not data["settings"]["airAbsorption"]:
            for g in range(len(data["signals"])):
                idx = [i for i, s in enumerate(sources) if s["signalIndex"] == g]
                summed = np.sum(premix[idx], axis=0)
                for m in range(len(batch)):
                    common[g, start + m] = fourier(summed[m], f, fs) * correction
    if data["settings"]["airAbsorption"]:
        alpha = alpha_reference(f, data["atmosphere"])
        for i, s in enumerate(sources):
            r = np.linalg.norm(points - np.asarray(s["positionM"]), axis=1)
            result[i] *= 10 ** (
                -alpha[None, :]
                * (r[:, None] - s["processing"]["referenceDistanceM"])
                / 20
            )
            common[s["signalIndex"]] += result[i]
    return dict(
        source=result,
        pressure=common,
        total=np.sum(abs(common) ** 2, axis=0),
        visible=visible,
        metadata=dict(
            fs=fs,
            globalFilterLatencySamples=latency,
            delays=delay_notes[: len(sources)],
        ),
    )


def metrics(actual, expected, scale, eligible=None):
    eligible = (
        np.ones(actual.shape, bool)
        if eligible is None
        else np.broadcast_to(eligible, actual.shape)
    )
    absolute = abs(actual - expected)
    valid = eligible & (abs(actual) > scale * 0.01) & (abs(expected) > scale * 0.01)
    level = np.zeros(actual.shape)
    phase = np.zeros(actual.shape)
    level[valid] = 20 * np.log10(abs(actual[valid]) / abs(expected[valid]))
    phase[valid] = np.angle(actual[valid] * expected[valid].conjugate(), deg=True)
    maximum = lambda a, mask: float(np.max(a[mask])) if np.any(mask) else 0.0
    result = dict(
        samples=int(np.count_nonzero(eligible)),
        relativeSamples=int(np.count_nonzero(valid)),
        relativeExcluded=int(np.count_nonzero(eligible & ~valid)),
        scopeExcluded=int(np.count_nonzero(~eligible)),
        maxComplexErrorPa=maximum(absolute, eligible),
        maxComplexFractionOfFixedReference=maximum(absolute / scale, eligible),
        maxLevelErrorDb=maximum(abs(level), valid),
        maxPhaseErrorDeg=maximum(abs(phase), valid),
    )
    result["passed"] = (
        result["maxComplexFractionOfFixedReference"]
        <= TOL["complexFractionOfFixedReference"]
        and result["maxLevelErrorDb"] <= TOL["levelDb"]
        and result["maxPhaseErrorDeg"] <= TOL["phaseDeg"]
    )
    return result


def run_case(c, fs=192000):
    data = c["data"]
    start = time.monotonic()
    ref = reference(c, fs)
    if c.get("captureDirectory"):
        directory = Path(c["captureDirectory"])
        outputs = json.loads((directory / "outputs.json").read_text())
        expected = next(
            a["sha256"]
            for a in outputs["artifacts"]
            if a["relative_path"] == "direct-results.npz"
        )
        if sha(directory / "direct-results.npz") != expected:
            raise ValueError("Frozen captured output checksum mismatch")
        snapshot = json.loads((directory / "snapshot.json").read_text())
        for artifact in snapshot["artifacts"]:
            if (
                artifact["relative_path"] in ("direct-input.json", "direct_kernel.py")
                and sha(directory / artifact["relative_path"]) != artifact["sha256"]
            ):
                raise ValueError("Frozen capture input/code checksum mismatch")
        raw = np.load(directory / "direct-results.npz", allow_pickle=False)
        actual = {k: raw[k] for k in raw.files}
    else:
        actual = calculate(data)
    fields = actual["pressure_real"] + 1j * actual["pressure_imag"]
    per_source = actual["source_real"] + 1j * actual["source_imag"]
    scale = max(
        20e-6 * 10 ** (s["processing"].get("referenceSplDb", 80) / 20)
        for s in data["sources"]
    )
    eligible = None
    total_eligible = None
    if c.get("visibilityScope"):
        eligible = actual["visible"].astype(bool)[:, :, None]
        total_eligible = np.all(actual["visible"].astype(bool), axis=0)[None, :, None]
    src = metrics(per_source, ref["source"], scale, eligible)
    group = metrics(fields, ref["pressure"], scale, total_eligible)
    total = metrics(
        np.sqrt(actual["total_pa2"]).astype(complex),
        np.sqrt(ref["total"]).astype(complex),
        scale,
        total_eligible[0] if total_eligible is not None else None,
    )
    visibility = True
    if c.get("referenceRoom"):
        visibility = bool(
            np.array_equal(actual["visible"].astype(bool), ref["visible"])
        )
        if "expectedVisibility" in c:
            visibility = visibility and np.array_equal(
                ref["visible"], np.asarray(c["expectedVisibility"], bool)
            )
    result = dict(
        name=c["name"],
        sampleRate=fs,
        referenceFilterLength=pra.constants.get("frac_delay_length"),
        referenceLutGranularity=pra.constants.get("sinc_lut_granularity"),
        receivers=len(data["positionsM"]),
        sources=len(data["sources"]),
        frequencies=len(data["frequenciesHz"]),
        source=src,
        group=group,
        total=total,
        visibilityPassed=bool(visibility),
        seconds=time.monotonic() - start,
        scope=c.get(
            "visibilityScope", "Matching direct propagation and represented visibility"
        ),
        passed=bool(
            src["passed"] and group["passed"] and total["passed"] and visibility
        ),
        referenceMetadata=ref["metadata"],
    )
    name = c["name"] + "-" + str(fs)
    np.savez_compressed(
        OUT / "arrays" / (name + ".npz"),
        frequencies=np.asarray(data["frequenciesHz"]),
        positions=np.asarray(data["positionsM"]),
        actual=fields,
        reference=ref["pressure"],
        actualSource=per_source,
        referenceSource=ref["source"],
        actualTotal=actual["total_pa2"],
        referenceTotal=ref["total"],
        referenceVisible=ref["visible"],
        actualVisible=actual["visible"],
    )
    print(
        ("PASS " if result["passed"] else "FAIL ")
        + name
        + " "
        + json.dumps(
            dict(
                levelDb=group["maxLevelErrorDb"],
                phaseDeg=group["maxPhaseErrorDeg"],
                complexPa=group["maxComplexErrorPa"],
                seconds=result["seconds"],
            )
        ),
        flush=True,
    )
    return result


def atmosphere_cases():
    rows = []
    frequencies = [50, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 10000]
    for temp in [-20, 0, 20, 35, 50]:
        for rh in [10, 50, 100]:
            for pressure in [80000, 101325, 120000]:
                ref = alpha_reference(frequencies, [temp, rh, pressure])
                actual = np.asarray(
                    [air_db_m(f, temp, rh, pressure) for f in frequencies]
                )
                for hz, a, b in zip(frequencies, actual, ref):
                    rows.append(
                        dict(
                            temperatureC=temp,
                            humidityPercent=rh,
                            pressurePa=pressure,
                            frequencyHz=hz,
                            appDbM=float(a),
                            referenceDbM=float(b),
                            errorDbM=float(a - b),
                            passed=bool(
                                abs(a - b)
                                <= TOL["airAbsoluteDbM"] + TOL["airRelative"] * abs(b)
                            ),
                        )
                    )
    with (OUT / "atmosphere.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    return dict(
        samples=len(rows),
        maxAbsoluteErrorDbM=max(abs(r["errorDbM"]) for r in rows),
        passed=all(r["passed"] for r in rows),
    )


def plot_results():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {"font.size": 10, "axes.spines.top": False, "axes.spines.right": False}
    )
    names = [
        "2ms-delay-comb-192000",
        "captured-ideal-pair-with-2-ms-delay-192000",
        "captured-laboratori-2-192000",
    ]
    for name in names:
        p = OUT / "arrays" / (name + ".npz")
        if not p.exists():
            continue
        d = np.load(p)
        f = d["frequencies"]
        a = d["actual"][0, 0]
        b = d["reference"][0, 0]
        mask = (abs(a) > 0.002) & (abs(b) > 0.002)
        fig, ax = plt.subplots(3, 1, figsize=(10, 8), sharex=True, layout="constrained")
        for values, label, color, style in [
            (a, "I-Simpa point field", "#246fb0", "-"),
            (b, "Pyroomacoustics 0.11 RIR", "#c5742b", "--"),
        ]:
            mag = np.where(
                abs(values) > 0.002,
                20 * np.log10(np.maximum(abs(values), 1e-300) / 20e-6),
                np.nan,
            )
            phase = np.where(mask, np.angle(values, deg=True), np.nan)
            # Wrapped jumps remain visual gaps, not vertical artificial paths.
            phase[1:][abs(np.diff(phase)) > 180] = np.nan
            ax[0].plot(f, mag, style, color=color, label=label, lw=1.6)
            ax[1].plot(f, phase, style, color=color, lw=1.2)
        delta = np.full(len(f), np.nan)
        delta[mask] = 20 * np.log10(abs(a[mask]) / abs(b[mask]))
        ax[2].plot(f, delta, color="#306c5d")
        ax[0].set_ylabel("RMS SPL · dB re 20 µPa")
        ax[1].set_ylabel("Wrapped phase · °")
        ax[2].set_ylabel("I-Simpa − reference · dB")
        ax[2].set_xlabel("Discrete frequency · Hz")
        ax[2].set_ylim(-TOL["levelDb"], TOL["levelDb"])
        ax[2].axhline(0, color="#9aa8ad", lw=0.8)
        for item in ax:
            item.grid(alpha=0.22)
            item.set_xscale("log")
        ax[0].legend(loc="best")
        fig.suptitle(name.replace("-192000", "").replace("-", " "))
        fig.savefig(OUT / (name + ".png"), dpi=150)
        fig.savefig(OUT / (name + ".svg"))
        plt.close(fig)
    # Map comparison uses frozen sample coordinates only; no spatial interpolation.
    p = OUT / "arrays/captured-laboratori-2-192000.npz"
    if p.exists():
        d = np.load(p)
        k = int(np.flatnonzero(d["frequencies"] == 250)[0])
        xy = d["positions"][:, :2]
        eligible = np.all(d["actualVisible"].astype(bool), axis=0)
        a = d["actualTotal"][:, k]
        b = d["referenceTotal"][:, k]
        mask = eligible & (a > 4e-6) & (b > 4e-6)
        levels = [10 * np.log10(x[mask] / 4e-10) for x in (a, b)]
        low = min(np.min(x) for x in levels)
        high = max(np.max(x) for x in levels)
        fig, ax = plt.subplots(1, 3, figsize=(13, 5), layout="constrained")
        for i, title in enumerate(
            ["I-Simpa · captured", "PRA + independent ISO", "Difference · dB"]
        ):
            values = levels[i] if i < 2 else levels[0] - levels[1]
            m = ax[i].scatter(
                xy[mask, 0],
                xy[mask, 1],
                c=values,
                s=8,
                cmap="viridis" if i < 2 else "coolwarm",
                vmin=low if i < 2 else -0.05,
                vmax=high if i < 2 else 0.05,
            )
            ax[i].set_title(title)
            ax[i].set_aspect("equal")
            ax[i].set_xlabel("X · m")
            ax[i].set_ylabel("Y · m")
            fig.colorbar(m, ax=ax[i], shrink=0.7)
        fig.suptitle(
            "Laboratori · 250 Hz · retained unoccluded point samples; visibility excluded"
        )
        fig.savefig(OUT / "laboratori-point-comparison.png", dpi=150)
        fig.savefig(OUT / "laboratori-point-comparison.svg")
        plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    (OUT / "arrays").mkdir(exist_ok=True)
    kernel = ROOT / "src/workbench/isimpa_workbench/direct_kernel.py"
    before = sha(kernel)
    cases = fixtures()
    write(OUT / "frozen-cases.json", cases)
    manifest = dict(
        benchmarkScriptSha256=sha(Path(__file__)),
        python=sys.version,
        versions={
            p: importlib.metadata.version(p)
            for p in ["pyroomacoustics", "numpy", "scipy", "matplotlib"]
        },
        productionKernelSha256=before,
        profileSha256=sha(
            ROOT / "Docs/redesign/acceptance/free-reference-direct-v1.md"
        ),
        fixtureSha256=sha(OUT / "frozen-cases.json"),
        referenceFiles={
            str(p.relative_to(OUT)): sha(p)
            for p in [
                AIR_PATH,
                Path(pra.__file__).parent / "simulation/ism.py",
                Path(pra.__file__).parent / "room.py",
            ]
        },
        rirHighpassEnabled=False,
        normalization="PRA direct RIR is attenuation/r. Fixed source impulse strength = declared RMS reference pressure × reference distance; no output normalization.",
        clock="Only the documented common fractional-delay-filter latency is removed; actual length and sample rate are retained per case.",
        referenceFilterLength=pra.constants.get("frac_delay_length"),
        referenceLutGranularity=pra.constants.get("sinc_lut_granularity"),
        air="Unmodified Acoustic-Toolbox ISO standards module: Kelvin, kPa and RH percent in low-level ISO equations.",
        tolerances=TOL,
    )
    write(OUT / "manifest.json", manifest)
    results = []
    for c in cases:
        results.append(run_case(c))
        write(OUT / "results-partial.json", results)
    convergence = []
    for fs in [96000, 384000]:
        for c in cases[:1] + [cases[5]]:
            convergence.append(run_case(c, fs))
    air = atmosphere_cases()
    plot_results()
    result = dict(
        passed=all(r["passed"] for r in results + convergence)
        and air["passed"]
        and before == sha(kernel),
        cases=results,
        discretizationControls=convergence,
        atmosphere=air,
        productionUnmodified=before == sha(kernel),
        manifest=manifest,
        limitations=[
            "Direct point model only; not full-room SPPS or manufacturer-source validation.",
            "Laboratori comparison excludes theatre visibility and checks captured unoccluded paths only.",
            "Independent input power is an expected mean-square quantity; no total phase is defined.",
        ],
    )
    write(OUT / "results.json", result)
    print(
        "OVERALL",
        result["passed"],
        "cases",
        len(results),
        "air samples",
        air["samples"],
        flush=True,
    )


if __name__ == "__main__":
    main()
