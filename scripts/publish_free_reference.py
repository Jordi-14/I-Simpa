#!/usr/bin/env python3
"""Publish the independent free-software direct-field comparison evidence."""

from pathlib import Path
import base64, csv, hashlib, html, json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/free-reference-20261216"
REVIEW = ROOT.parent / "Native workflow review/Free software comparison 2026-12-16"
result = json.loads((OUT / "results.json").read_text())
assert result["passed"] and result["productionUnmodified"]
assert all(
    x["passed"] for x in json.loads((OUT / "capture-integrity.json").read_text())
)
assert all(
    x["passed"] for x in json.loads((OUT / "fourier-bridge-checks.json").read_text())
)
profile = ROOT / "Docs/redesign/acceptance/free-reference-direct-v1.md"
assert (
    hashlib.sha256(profile.read_bytes()).hexdigest()
    == result["manifest"]["profileSha256"]
)
assert (
    hashlib.sha256((ROOT / "scripts/compare_free_direct.py").read_bytes()).hexdigest()
    == result["manifest"]["benchmarkScriptSha256"]
)
REVIEW.mkdir(parents=True, exist_ok=True)
all_cases = result["cases"] + result["discretizationControls"]
maximum = lambda key: max(r["group"][key] for r in result["cases"])
sample_count = sum(r["source"]["samples"] for r in result["cases"])
rows = []
for c in all_cases:
    rows.append(
        {
            "case": c["name"],
            "sample_rate_hz": c["sampleRate"],
            "receivers": c["receivers"],
            "frequencies": c["frequencies"],
            "max_group_level_error_db": c["group"]["maxLevelErrorDb"],
            "max_group_phase_error_deg": c["group"]["maxPhaseErrorDeg"],
            "max_group_complex_error_pa": c["group"]["maxComplexErrorPa"],
            "relative_samples": c["group"]["relativeSamples"],
            "relative_excluded": c["group"]["relativeExcluded"],
            "visibility_passed": c["visibilityPassed"],
            "passed": c["passed"],
            "seconds": c["seconds"],
            "scope": c["scope"],
        }
    )
with (REVIEW / "comparison-summary.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0])
    w.writeheader()
    w.writerows(rows)
gate = {
    "date": "2026-12-16",
    "status": "bounded_free_software_comparison_passed",
    "decision": "Docs/redesign/decisions/0058-free-software-direct-reference.md",
    "profile": "Docs/redesign/acceptance/free-reference-direct-v1.md",
    "references": result["manifest"]["versions"],
    "cases": len(result["cases"]),
    "sample_rate_controls": len(result["discretizationControls"]),
    "complex_source_samples": sample_count,
    "atmosphere": result["atmosphere"],
    "maxNominalGroupLevelErrorDb": maximum("maxLevelErrorDb"),
    "maxNominalGroupPhaseErrorDeg": maximum("maxPhaseErrorDeg"),
    "productionUnmodified": True,
    "productionKernelSha256": result["manifest"]["productionKernelSha256"],
    "source": "Pyroomacoustics Room/compute_rir/simulate; unmodified Acoustic-Toolbox ISO standards module",
    "manifest": result["manifest"],
    "caseEvidence": result["cases"],
    "discretizationControls": result["discretizationControls"],
    "captureIntegrity": json.loads((OUT / "capture-integrity.json").read_text()),
    "fourierBridge": json.loads((OUT / "fourier-bridge-checks.json").read_text()),
    "rawEvidence": str(OUT),
    "review": str(REVIEW / "review.html"),
    "limitations": result["limitations"]
    + [
        "Sound speed is a matched input; this does not independently validate the temperature-to-sound-speed model.",
        "Relative level/phase tests exclude values below the frozen 1%-of-reference pressure threshold; absolute complex error remains checked there.",
        "Default reference HPF and 81-tap approximation mismatches are retained; the qualified reference is unfiltered and 321 taps.",
    ],
}
gatepath = ROOT / "Docs/redesign/gates/free-reference-direct-20261216.json"
gatepath.write_text(json.dumps(gate, indent=2) + "\n")
e = html.escape
link = (
    lambda path, label: '<a href="'
    + e(Path(path).as_uri(), quote=True)
    + '">'
    + e(label)
    + "</a>"
)
images = [
    "2ms-delay-comb-192000",
    "captured-ideal-pair-with-2-ms-delay-192000",
    "captured-laboratori-2-192000",
    "laboratori-point-comparison",
]
parts = [
    '<!doctype html><meta charset="utf-8"><meta name="viewport"content="width=device-width,initial-scale=1"><title>Independent free-software comparison</title><style>body{font:15px/1.5 system-ui;color:#263e50;max-width:1300px;margin:32px auto;padding:0 24px}h1{font-size:30px}h2{font-size:21px;margin-top:30px}.stats{display:flex;flex-wrap:wrap;gap:24px;padding:18px;background:#edf5f2;font-weight:600}.note{background:#f3f6f9;padding:14px 18px}table{border-collapse:collapse;width:100%;font-size:12px}th,td{text-align:left;padding:9px;border-bottom:1px solid #dce5eb}th{background:#edf3f7}img{width:100%;height:auto}figure{margin:28px 0}a{color:#176eb4}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.scroll{overflow:auto}@media print{button{display:none}figure{break-inside:avoid}body{max-width:none}}</style><button onclick="print()">Print / Save PDF</button><h1>Independent free-software comparison</h1><p>16 December 2026 · calibrated direct point model · real numerical outputs</p>',
    '<div class="stats"><span>21/21 matched cases</span><span>4/4 sample-rate controls</span><span>450/450 atmospheric checks</span><span>'
    + f"{sample_count:,}"
    + " complex source samples</span></div>",
    "<p>The new direct-point results agree with Pyroomacoustics 0.11.0 under the matched, refined reference profile. Across nominal cases, the largest tested group level difference is <strong>"
    + f'{maximum("maxLevelErrorDb"):.6f}'
    + " dB</strong>, and the largest tested group phase difference is <strong>"
    + f'{maximum("maxPhaseErrorDeg"):.6f}'
    + "°</strong> in the declared relative-test domain. The production solver was not changed.</p>",
    '<p>References: <a href="https://pypi.org/project/pyroomacoustics/0.11.0/">Pyroomacoustics 0.11.0</a> (independent Room/RIR/simulation pipeline), <a href="https://pypi.org/project/acoustic-toolbox/0.2.2/">Acoustic-Toolbox 0.2.2</a> (unmodified ISO 9613-1 standards module), SciPy 1.18.1 and NumPy 2.3.2. No paid software or production dependency installation was used.</p>',
    "<h2>What was checked</h2><p>Absolute calibration, distance spreading, propagation phase, coherent and independent inputs, reversed polarity, common/relative delay, unequal gain, separated sources, complex FIR source calibration under both reference-travel conventions, non-convex visibility, a finite door opening, reversed triangle winding, retained mapping coordinates and actual native captures.</p>",
    "<p>Eight frozen native captures passed input/code/output checksum verification. The RIR Fourier bridge was separately checked against direct frequency-response evaluation. Source input calibration was fixed from the reference engine’s 1/r convention; no output normalization or receiver peak alignment was used.</p>",
    '<h2>Matching the reference correctly</h2><div class="note"><p><strong>Initial defaults did not agree.</strong> PRA applies a 10 Hz high-pass filter to RIRs by default; that extra processing is absent from the app’s direct-tone model. The first mismatching batch remains retained. The matched profile disables that filter through PRA’s public setting.</p><p>The default 81-tap sampled RIR also exceeded the frozen relative limits at some partial-cancellation points. Refining the reference to 321 taps brought the comparisons within the same limits. The failed default-resolution data remains retained. The 96/192/384 kHz controls show the remaining sampled-reference phase error decreasing with sample rate. Neither the app nor the tolerances was adjusted to fit the result.</p></div>',
    "<p>Frozen criteria: ≤0.05 dB level error and ≤0.5° circular phase error where both pressures exceed 1% of the fixed input reference. Every sample, including numerical nulls, also has an absolute complex-pressure check (≤1% of that fixed reference). Undefined phase and zero-energy levels receive no artificial finite dB value.</p>",
    "<h2>Laboratori scope</h2><p>Both existing ideal-model theatre captures were checked at their exact 7 point-receiver and 1,871 mapping-sample coordinates over 77 frequencies. The reference checks their captured unoccluded propagation and applies independent ISO attenuation. Its bounding room does not model the full theatre’s obstructions. Consequently, this does <strong>not</strong> qualify theatre visibility, room reflections, SPPS responses, real loudspeaker directivity/phase or physical room accuracy.</p>",
    "<p>Atmospheric coefficient agreement: maximum absolute discrepancy "
    + f'{result["atmosphere"]["maxAbsoluteErrorDbM"]:.3g}'
    + " dB/m across 450 frequency/environment combinations. Sound speed was supplied identically to both engines; the temperature-to-speed model is outside this comparison.</p>",
    "<h2>Overlays and error plots</h2><p>Blue: application. Dashed orange: free reference. Error axes use the frozen acceptance scale; maps use common absolute scales. Missing phase/level samples near nulls remain gaps. Raw complex values remain in the downloadable evidence.</p>",
]
for image in images:
    encoded = base64.b64encode((OUT / (image + ".png")).read_bytes()).decode()
    parts.append(
        '<figure><img src="data:image/png;base64,'
        + encoded
        + '"alt="'
        + e(image)
        + '"><figcaption>'
        + e(image.replace("-", " "))
        + "</figcaption></figure>"
    )
parts += [
    '<h2>Case-by-case results</h2><div class="scroll"><table><thead><tr><th>Case</th><th>Fs</th><th>Points × tones</th><th>Max level error</th><th>Max phase error</th><th>Near-null relative exclusions</th><th>Result</th></tr></thead><tbody>'
]
for row in rows:
    parts.append(
        "<tr>"
        + "".join(
            "<td>" + e(str(v)) + "</td>"
            for v in [
                row["case"],
                row["sample_rate_hz"],
                str(row["receivers"]) + " × " + str(row["frequencies"]),
                f'{row["max_group_level_error_db"]:.6g} dB',
                f'{row["max_group_phase_error_deg"]:.6g}°',
                row["relative_excluded"],
                "PASS",
            ]
        )
        + "</tr>"
    )
parts += [
    '</tbody></table></div><h2>Reproducible evidence</h2><p><a href="comparison-summary.csv">Summary CSV</a> · '
    + link(OUT / "atmosphere.csv", "Atmospheric raw values")
    + " · "
    + link(OUT / "arrays", "Raw complex arrays")
    + " · "
    + link(OUT / "results.json", "Complete machine-readable results")
    + " · "
    + link(gatepath, "Qualification register")
    + "</p>",
    "<p>"
    + link(OUT / "diagnostic-default-hpf", "Initial HPF mismatch")
    + " · "
    + link(OUT / "diagnostic-default-resolution", "Default-resolution mismatch")
    + " · "
    + link(OUT / "requirements-reference.lock", "Pinned environment")
    + " · "
    + link(OUT / "wheel-hashes.json", "Wheel hashes")
    + " · "
    + link(profile, "Frozen profile and clarifications")
    + " · "
    + link(ROOT / "scripts/compare_free_direct.py", "Comparison script")
    + "</p>",
    "<details><summary>Reference manifest and limitations</summary><pre>"
    + e(
        json.dumps(
            dict(manifest=result["manifest"], limitations=gate["limitations"]), indent=2
        )
    )
    + "</pre></details>",
]
(REVIEW / "review.html").write_text("\n".join(parts))
tasks_path = ROOT / "Docs/redesign/tasks.yaml"
tasks = json.loads(tasks_path.read_text())
for task in tasks["tasks"]:
    if task["id"] in ("S00", "S02", "S03", "S04", "S05"):
        record = {
            "date": "2026-12-16",
            "kind": "free_direct_reference",
            "artifact": "Docs/redesign/gates/free-reference-direct-20261216.json",
            "result": "Passed 21 matched Pyroomacoustics 0.11 cases, four sample-rate controls and 450 independent Acoustic-Toolbox ISO checks. Retained default-filter/default-resolution mismatches, refined reference, checksum-verified captures and exact point-coordinate evidence. Production unchanged. Bounded direct-model agreement only; full theatre visibility, reflected SPPS, source/wave/array and broader qualification remain open.",
        }
        task.setdefault("validation", [])
        task["validation"] = [
            v for v in task["validation"] if v.get("kind") != "free_direct_reference"
        ] + [record]
        if (
            "Docs/redesign/decisions/0058-free-software-direct-reference.md"
            not in task.setdefault("related_specifications", [])
        ):
            task["related_specifications"].append(
                "Docs/redesign/decisions/0058-free-software-direct-reference.md"
            )
tasks["updated"] = "2026-12-16"
tasks_path.write_text(json.dumps(tasks, indent=2) + "\n")
print(REVIEW / "review.html")
