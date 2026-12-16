#!/usr/bin/env python3
"""Publish the scoped compact-shell review after packaged and native acceptance."""

from pathlib import Path
import hashlib, html, json, plistlib, shutil, subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/compact-chrome-20261216"
APP = ROOT / "build/desktop-compact-alpha/I-Simpa Alpha.app"
REVIEW = ROOT.parent / "Native workflow review/Compact UI 2026-12-16"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(name):
    value = json.loads((OUT / name).read_text())
    assert value.get("passed"), name
    return value


browser = read("browser-checks-packaged.json")
native = read("native-host-checks.json")
menus = read("menu-contracts.json")
assert (OUT / "document-regressions.log").read_text().rstrip().endswith("OK")
subprocess.run(["codesign", "--verify", "--deep", "--strict", str(APP)], check=True)
front = sha(APP / "Contents/Resources/frontend/index.html")
assert front == browser["frontendSha256"]
assert not list(APP.rglob("__pycache__"))
assert b"ISIMPA_DESKTOP_QA" not in (APP / "Contents/MacOS/I-Simpa").read_bytes()
info = plistlib.loads((APP / "Contents/Info.plist").read_bytes())
commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
identities = {}
for path in (ROOT / "src/workbench-web/src").iterdir():
    active = ROOT.parent / "web-prototype-v2/src" / path.name
    if path.is_file() and active.is_file():
        assert sha(path) == sha(active), path.name
        identities[path.name] = sha(path)
old = ROOT / "build/desktop-first-order-alpha/I-Simpa Alpha.app/Contents/Resources"
for path in [
    "engines/spps/spps",
    "service/isimpa_workbench/direct_kernel.py",
    "service/isimpa_workbench/early_kernel.py",
]:
    assert sha(APP / "Contents/Resources" / path) == sha(old / path), path
captions = {
    "browser-model-wide": "Two application rows with the existing Model workspace",
    "browser-model-narrow": "Compact project/scenario context at a narrower desktop width",
    "browser-model-overflow": "Labelled overflow preserves commands at browser widths",
    "browser-detached-source": "Detached source editor retains its unapplied draft",
    "browser-detached-viewport": "Viewport tools and menus stay with the detached model",
    "browser-calculate": "Calculate uses the same compact shell",
    "browser-results-wide": "Results keeps its captured-run context",
    "browser-results-overflow": "Lower-frequency result actions remain in More",
    "browser-calculation-progress": "A real calculation retains visible progress",
    "browser-laboratori-model": "The theatre retains its groups and geometry with the compact shell",
    "browser-laboratori-results": "Captured theatre reflection inspection remains accessible",
    "native-model-two-rows": "Native menus replace the duplicated application menu row",
    "native-detached-source": "Native source editor uses its requested size and project title",
    "native-detached-viewport": "Independent native 3D window with its local Display menu",
}
REVIEW.mkdir(parents=True, exist_ok=True)
for name in captions:
    shutil.copy2(OUT / (name + ".png"), REVIEW / (name + ".png"))
public = ROOT / "Docs/redesign/reviews/assets/compact-20261216"
public.mkdir(parents=True, exist_ok=True)
for name in [
    "browser-model-wide",
    "browser-results-overflow",
    "native-detached-source",
    "native-detached-viewport",
]:
    shutil.copy2(OUT / (name + ".png"), public / (name + ".png"))
ci = json.loads((OUT / "github-ui-checks.json").read_text())
gate = dict(
    date="2026-12-16",
    status="bounded_compact_shell_intel_acceptance_passed",
    issue="https://github.com/Jordi-14/I-Simpa/issues/3",
    pullRequest="https://github.com/Jordi-14/I-Simpa/pull/4",
    decision="Docs/redesign/decisions/0060-compact-native-shell.md",
    implementationCommit=commit,
    frontendSha256=front,
    sourceIdentities=identities,
    build=info["CFBundleVersion"],
    browser=dict(
        passed=True, checks=browser["checks"], measurements=browser["measurements"]
    ),
    native=dict(
        passed=True,
        checks=native["checks"],
        connectedScreenCount=len(native["screens"]),
        savedPanelRestored=native["restoredPanel"]["frame"]
        == native["savedPanel"]["frame"],
    ),
    menuContractGroups=len(menus["checks"]),
    documentRegressionTests=2,
    scientificKernelsUnchanged=True,
    signatureVerifiedAfterRuntimeTests=True,
    shippingTestChannel=False,
    githubChecks=dict(
        name=ci["name"],
        commit=ci["headSha"],
        conclusion=ci["conclusion"],
        url=ci["url"],
        jobs=[dict(name=j["name"], conclusion=j["conclusion"]) for j in ci["jobs"]],
    ),
    limitations=[
        "Only one physical display was connected. Window moves and off-screen recovery were tested on the available logical screen; actual dual-monitor unplug/reconnect and cross-DPI hardware behavior remain human acceptance.",
        "Headless emulation changes density without a media-query event. The emulated test supplies the same resize notification as the native backing-scale fallback; this is not physical-monitor validation.",
        "Source integration #1 remains open. Tracked affected UI snapshots match the active sibling frontend, but the complete frontend/backend/build layout must be integrated before merge or a source-based release tag.",
        "The GitHub UI jobs check menu contracts and Swift types. They do not build or qualify the complete application. Wider platform/scientific/A06/A07 gates remain separate.",
    ],
)
gatepath = ROOT / "Docs/redesign/gates/compact-chrome-20261216.json"
latest_path = OUT / "github-ui-checks-latest.json"
if latest_path.exists():
    latest = json.loads(latest_path.read_text())
    gate["githubChecks"]["latestRevision"] = dict(
        commit=latest["headSha"],
        status=latest["status"],
        conclusion=latest["conclusion"],
        url=latest["url"],
    )
legacy_path = OUT / "github-legacy-checks.json"
if legacy_path.exists():
    legacy = json.loads(legacy_path.read_text())
    gate["inheritedLegacyCI"] = dict(
        issue="https://github.com/Jordi-14/I-Simpa/issues/5",
        name=legacy["name"],
        conclusion=legacy["conclusion"],
        url=legacy["url"],
        failedJobs=[j["name"] for j in legacy["jobs"] if j["conclusion"] == "failure"],
    )
gatepath.write_text(json.dumps(gate, indent=2) + "\n")
e = html.escape


def link(p, label):
    return '<a href="' + e(p.as_uri(), quote=True) + '">' + e(label) + "</a>"


parts = [
    '<!doctype html><meta charset="utf-8"><meta name="viewport"content="width=device-width,initial-scale=1"><title>Compact UI review</title><style>body{font:15px/1.5 system-ui;color:#263e50;max-width:1450px;margin:32px auto;padding:0 24px}h1{font-size:30px}h2{font-size:21px;margin-top:30px}.figures{display:grid;grid-template-columns:1fr 1fr;gap:20px}figure{margin:0}img{width:100%;border:1px solid #dce5eb}a{color:#176eb4}li{margin:7px 0}.note{background:#f0f5f8;padding:14px 18px}@media(max-width:900px){.figures{display:block}figure{margin:20px 0}}</style><h1>Compact workbench and native panel windows</h1><p>Intel Alpha '
    + e(info["CFBundleVersion"])
    + " · 16 December 2026</p>",
    "<p>The main window uses a 42 px workspace row and 40 px contextual row. Native menus provide full command access; the browser has a compact application menu. Project/scenario/save context and calculation progress remain visible.</p>",
    "<p>"
    + link(APP, "Open updated Intel app")
    + " · "
    + link(Path(browser["savedStudy"]), "Open the accepted test study")
    + ' · <a href="https://github.com/Jordi-14/I-Simpa/pull/4">Draft PR #4</a> · '
    + link(gatepath, "Scoped evidence register")
    + "</p>",
    "<h2>Try it</h2><ol><li>Quit the previous Alpha, open this app and use native File → Open for a study.</li><li>Switch Model / Calculate / Results. Resize the window and use More/Tools where lower-frequency actions move into overflow.</li><li>Open the source editor in a separate window. Edit a coordinate, redock or close the panel, and verify that the unapplied value stays available.</li><li>Detach the 3D model using its viewport control. Its view tools and Display menu travel with it; the native Window menu lists named panels.</li><li>Move panels to another connected screen, save the study and restart. Named detached panels restore their frames. View → Restore panel layout provides a recovery route.</li><li>Use View/Help → Controls and shortcuts. Dialogs belong to the focused panel window; an open dialog recovers when its owner closes.</li><li>Run a calculation and inspect the captured results. The compact header does not change calculation methods or original project data.</li></ol>",
    "<p>"
    + str(len(browser["checks"]))
    + " packaged browser groups, "
    + str(len(native["checks"]))
    + " native groups, "
    + str(len(menus["checks"]))
    + " menu-contract groups and two document regressions pass. GitHub UI contract/type jobs are "
    + e(ci["conclusion"])
    + " for their recorded commit.</p>",
    '<p class="note">One physical display was available. Synthetic off-screen recovery, frame restoration and emulated pixel-density notifications are tested; a real dual-monitor unplug/reconnect test remains separate. Source integration #1 remains a prerequisite for merging the draft PR. No acoustic kernel or estimator changed.</p><h2>Screenshots</h2><div class="figures">',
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
parts.append(
    "<p>Latest UI rerun status: "
    + e(gate["githubChecks"].get("latestRevision", {}).get("status", "not recorded"))
    + '. The inherited Windows packaging failure is tracked in <a href="https://github.com/Jordi-14/I-Simpa/issues/5">issue #5</a>; it is separate from the passed local UI checks.</p>'
)
parts.append("</div>")
(REVIEW / "review.html").write_text("\n".join(parts))
shortcut = ROOT.parent / "I-Simpa Alpha.app"
assert not shortcut.exists() or shortcut.is_symlink()
shortcut.unlink(missing_ok=True)
shortcut.symlink_to(APP, target_is_directory=True)
print(REVIEW / "review.html")
