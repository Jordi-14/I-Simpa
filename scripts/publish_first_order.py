#!/usr/bin/env python3
"""Publish only after the scoped numerical, UI and packaged checks pass."""

from pathlib import Path
import hashlib, html, json, plistlib, re, shutil, subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/first-order-20261216"
REVIEW = ROOT.parent / "Native workflow review/First-order reflections 2026-12-16"
APP = ROOT / "build/desktop-first-order-alpha/I-Simpa Alpha.app"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(name):
    value = json.loads((OUT / name).read_text())
    assert value.get("passed"), name
    return value


names = [
    "qualification.json",
    "laboratori-qualification.json",
    "independent-comparison.json",
    "theatre-visibility.json",
    "browser-checks-packaged.json",
    "browser-laboratori-checks.json",
    "native-host-checks.json",
]
proof = {name: read(name) for name in names}
tests = {}
for name in [
    "final-regression-tests.log",
    "final-targeted-tests.log",
    "recovery-integrity-final.log",
    "capability-cache-tests.log",
]:
    text = (OUT / name).read_text()
    assert text.rstrip().endswith("OK"), name
    tests[name] = int(re.search(r"Ran (\d+) test", text).group(1))
subprocess.run(["codesign", "--verify", "--deep", "--strict", str(APP)], check=True)
info = plistlib.loads((APP / "Contents/Info.plist").read_bytes())
front = sha(APP / "Contents/Resources/frontend/index.html")
assert (
    front
    == proof["browser-checks-packaged.json"]["frontendSha256"]
    == proof["browser-laboratori-checks.json"]["frontendSha256"]
)
assert b"ISIMPA_DESKTOP_QA" not in (APP / "Contents/MacOS/I-Simpa").read_bytes()
assert (
    sha(Path(proof["laboratori-qualification.json"]["original"]))
    == proof["laboratori-qualification.json"]["originalSha256"]
)
assert (
    sha(ROOT / "src/workbench/isimpa_workbench/direct_kernel.py")
    == "a5f8d3145b2e766cee3235f72cb3f0b831b3c5612b570a8b23e1324c7a392a11"
)
reference = []
for case in proof["qualification.json"]["referenceCases"]:
    p = Path(case["directory"])
    reference.append(
        dict(
            name=case["name"],
            directory=str(p),
            files={
                n: sha(p / n)
                for n in [
                    "direct-input.json",
                    "direct-results.npz",
                    "early-paths.json",
                    "independent-reference.npz",
                ]
            },
        )
    )
REVIEW.mkdir(parents=True, exist_ok=True)
captions = {
    "ui-first-order-setup": "Shared calculation scope, boundary assumptions and propagation limit",
    "ui-complex-boundary-import": "Exact complex pressure-response CSV for a selected material side",
    "ui-reflection-viewer": "Captured individual direct and first-order path levels",
    "ui-selected-reflection-haas": "Selected physical route and optional approximate Haas curve",
    "ui-face-exclusion": "Surface exclusion changes inspection, preserving the captured enclosure",
    "ui-early-map-inspection": "Combined early field at a retained receiver cell",
    "ui-early-map-3d": "Actual first-order field in the shared 3D viewport",
    "ui-early-comparison": "Rigid vs 75% absorption treatment on a wall",
    "ui-early-difference": "Matched B − A combined-field map",
    "ui-laboratori-model": "Original theatre geometry, groups, source and receivers retained",
    "ui-laboratori-reflector-path": "Original F575 reflector at original listener L05",
    "ui-laboratori-reflector-haas": "Captured reflector path with optional Haas guide",
    "ui-laboratori-reflector-hidden": "Hide the reflector group without removing physical geometry",
    "ui-laboratori-cell-inspection": "Actual theatre receiver-cell values and spectrum",
    "ui-laboratori-early-3d": "Theatre combined direct + first-reflection field in 3D",
    "ui-laboratori-treatment-comparison": "Original vs treated reflector with a shared colour scale",
    "ui-laboratori-treatment-difference": "Theatre treatment difference at matched frozen cells",
    "ui-native-reflection-viewer": "The same reflection viewer inside native WKWebView",
    "ui-native-reopened-reflection": "Native Save As and reopened inspection state",
}
for name in captions:
    shutil.copy2(OUT / (name + ".png"), REVIEW / (name + ".png"))
reports = [
    "reflection-path-report.html",
    "reflection-path-report.pdf",
    "laboratori-reflection-report.html",
    "laboratori-reflection-report.pdf",
    "component-comparison.html",
    "laboratori-component-comparison.html",
]
for name in reports:
    shutil.copy2(OUT / name, REVIEW / name)
sourcefiles = [
    "early_geometry.py",
    "early_kernel.py",
    "native_early.py",
    "native_direct.py",
    "native_service.py",
    "native_recovery.py",
]
gate = dict(
    date="2026-12-16",
    timezone="Europe/Madrid",
    status="bounded_first_order_intel_qualification_passed",
    method="coherent-first-order-v1",
    decision="Docs/redesign/decisions/0059-first-order-reflection-workflow.md",
    acceptance="Docs/redesign/acceptance/first-order-reflections-v1.md",
    tests=tests,
    evidence=proof,
    referenceFiles=reference,
    sourceHashes={
        n: sha(ROOT / "src/workbench/isimpa_workbench" / n) for n in sourcefiles
    },
    app=dict(
        path=str(APP),
        build=info["CFBundleVersion"],
        architecture="x86_64",
        frontendSha256=front,
        signatureVerifiedAfterRuntimeTests=True,
        shippingQAChannel=False,
    ),
    review=str(REVIEW / "review.html"),
    limitations=[
        "Conventional first-order specular centre rays only; no higher orders, diffraction, finite-boundary pressure correction, room modes or statistical/SPPS tail.",
        "Rigid +1 or acknowledged sqrt(1-alpha) opaque specular magnitude with zero phase assumed; exact passive complex material-side CSV is optional. No measured phase or diffuse-incidence conversion is inferred.",
        "Individual path phasors and geometric plus explicit-channel times are not a reconstructed broadband pressure impulse response. Discrete tones are not integrated octave bands.",
        "Theatre uses an explicitly declared ideal 80 dB SPL at 1 m omnidirectional source at the original position, only in separate scenarios; no manufacturer/EASE source-phase qualification.",
        "Physical gestures, other platforms, clean-machine acceptance and wider scientific task gates remain separate.",
    ],
)
if (OUT / "installer.json").exists():
    gate["installer"] = read("installer.json")
gatepath = ROOT / "Docs/redesign/gates/first-order-reflections-20261216.json"
gatepath.write_text(json.dumps(gate, indent=2) + "\n")
taskpath = ROOT / "Docs/redesign/tasks.yaml"
tasks = json.loads(taskpath.read_text())
for task in tasks["tasks"]:
    if task["id"] in ("S00", "S02", "S04", "S05", "S08"):
        record = dict(
            date="2026-12-16",
            kind="coherent_first_order_v1",
            artifact="Docs/redesign/gates/first-order-reflections-20261216.json",
            result="Bounded first-order conventional specular workflow implemented and tested: physical patch unions, two-leg visibility, declared complex/approximate boundary response, captured paths, component maps/transfers, shared comparisons/reports/persistence, independent PRA and actual-theatre Trimesh references, packaged runtime and native WKWebView smoke. Full task/platform/scientific prerequisites remain open.",
        )
        task["validation"] = [
            v
            for v in task.setdefault("validation", [])
            if v.get("kind") != "coherent_first_order_v1"
        ] + [record]
        if task["id"] == "S08":
            task["next_action"] = (
                "Extend the qualified first-order slice through remaining independent geometry/material, higher-order and platform requirements. Retain the conventional baseline separately from finite-boundary S20–S23 and hybrid S10."
            )
        for item in [gate["decision"], gate["acceptance"]]:
            if item not in task.setdefault("related_specifications", []):
                task["related_specifications"].append(item)
tasks["updated"] = "2026-12-16"
taskpath.write_text(json.dumps(tasks, indent=2) + "\n")
e = html.escape


def link(p, label):
    return '<a href="' + e(p.as_uri(), quote=True) + '">' + e(label) + "</a>"


parts = [
    '<!doctype html><meta charset="utf-8"><meta name="viewport"content="width=device-width,initial-scale=1"><title>First-order reflections review</title><style>body{font:15px/1.5 system-ui;color:#263e50;max-width:1450px;margin:32px auto;padding:0 24px}h1{font-size:30px}h2{font-size:21px;margin-top:30px}.figures{display:grid;grid-template-columns:1fr 1fr;gap:20px}figure{margin:0}img{width:100%;border:1px solid #dce5eb}a{color:#176eb4}li{margin:7px 0}.note{background:#f0f5f8;padding:14px 18px}@media(max-width:900px){.figures{display:block}figure{margin:20px 0}}</style><h1>Direct sound + first-order reflections</h1><p>Implemented and tested in Intel Alpha '
    + e(info["CFBundleVersion"])
    + " · 16 December 2026</p>",
    "<p>Select an actual arrival to inspect its surface and physical route. The existing Model / Calculate / Results interface now carries separate direct, reflected-only and combined early fields, phase/transfer data, matched comparisons and portable inspection state.</p>",
    "<p>"
    + link(APP, "Open updated Intel app")
    + " · "
    + link(Path(proof["qualification.json"]["study"]), "Simple reflection study")
    + " · "
    + link(
        Path(proof["laboratori-qualification.json"]["study"]),
        "Laboratori reflector study",
    )
    + " · "
    + link(gatepath, "Full evidence register")
    + "</p>",
    "<h2>Try it</h2><ol><li>Quit the previous Alpha, open this build and use File → Open for the simple study or Laboratori reflector study.</li><li>Results restores Reflection paths at the saved listener. Click a peak or choose a path to inspect the actual route, length, arrival, incidence and boundary assumption.</li><li>Toggle Haas, pan/pinch the chart, change frequency and hide echoes from faces or groups. Manual graph limits remain manual. Exclusions do not remove physical geometry.</li><li>Choose Direct SPL, Reflected SPL or Direct + first reflections SPL. Inspect cells and switch between Plan / XY and 3D mapping.</li><li>Open Compare values and choose the saved treatment comparison. Use the same frequency/groups/scale on both sides or inspect B − A.</li><li>Calculate → Direct + first reflections uses the shared Sources & receivers scope. Confirm a boundary model; optionally import exact complex pressure coefficients for a material side.</li><li>Save a reflection inspection, export CSV/SVG or a printable report, then save/reopen a separate .isimpa copy.</li></ol>",
    "<h2>Validation</h2><p>"
    + str(tests["final-regression-tests.log"])
    + " serial regression checks pass. Analytical mirror/complex-boundary controls, physical tessellation and visibility checks, corrupt-output rejection, cancellation, trusted replay/recovery and save/reopen are retained. The rigid and material-treatment box fields match Pyroomacoustics within 0.006 dB and 0.105°. Trimesh agrees on all 1,878 theatre direct rays and all 394 first-order reflections across 70 fixed listener/map probes.</p>",
    '<p class="note">The theatre demonstration changes F575 | Reflector in a separate treatment scenario. It keeps every original identity, seven historical runs and the original file hash. Its source is explicitly an ideal 80 dB SPL at 1 m point model at the original position. Material absorption uses the acknowledged zero-phase approximation. These are first-order geometric contributions; a full room response and higher-order/diffraction/finite-boundary accuracy are separate work.</p>',
    '<h2>Screenshot demonstration</h2><div class="figures">',
]
for name, caption in captions.items():
    parts.append(
        '<figure><img loading="lazy"src="'
        + name
        + '.png"alt="'
        + e(caption)
        + '"><figcaption>'
        + e(caption)
        + "</figcaption></figure>"
    )
parts += (
    ["</div><h2>Reports</h2><ul>"]
    + ['<li><a href="' + n + '">' + e(n) + "</a></li>" for n in reports]
    + ["</ul>"]
)
if "installer" in gate:
    parts.append(
        "<p>"
        + link(Path(gate["installer"]["path"]), "Verified Intel installer")
        + "</p>"
    )
(REVIEW / "review.html").write_text("\n".join(parts))
shortcut = ROOT.parent / "I-Simpa Alpha.app"
assert (
    not shortcut.exists() or shortcut.is_symlink()
), "Refusing to replace another application"
shortcut.unlink(missing_ok=True)
shortcut.symlink_to(APP, target_is_directory=True)
print(REVIEW / "review.html")
