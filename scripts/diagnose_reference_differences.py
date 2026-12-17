#!/usr/bin/env python3
"""Isolate documented native fixes using diagnostic upstream-source variants."""

from pathlib import Path
import hashlib
import importlib.util
import json
import shlex
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build/loading-upstream-reference/build"
SOURCE = ROOT / "build/loading-upstream-reference/source"
OUT = ROOT / "build/loading-reference-diagnostics"
OUT.mkdir(exist_ok=True)
commands = subprocess.check_output(
    ["ninja", "-C", str(BUILD), "-t", "commands", "spps"], text=True
).splitlines()


def compile_variant(relative, text, label):
    path = OUT / (label + "-" + Path(relative).name)
    path.write_text(text)
    original = str(SOURCE / relative)
    command = shlex.split(next(c for c in commands if " -c " + original in c))
    output = OUT / (label + "-" + Path(relative).stem + ".o")
    command[command.index("-c") + 1] = str(path)
    command[command.index("-o") + 1] = str(output)
    command[command.index("-MF") + 1] = str(output.with_suffix(".d"))
    command.insert(1, "-I" + str((SOURCE / relative).parent))
    subprocess.run(command, cwd=BUILD, check=True, capture_output=True)
    return output


core_path = "src/lib_interface/coreinitialisation.cpp"
core = (SOURCE / core_path).read_text(errors="surrogateescape")
core = core.replace(
    "pSrcA.dot(currentFace->normal)>0", "pSrcA.dot(currentFace->normal)>EPSILON"
).replace("pRcpA.dot(currentFace->normal)>0", "pRcpA.dot(currentFace->normal)>EPSILON")
core_object = compile_variant(core_path, core, "tolerance")
library = OUT / "liblib_interface.a"
shutil.copy2(BUILD / "src/lib_interface/liblib_interface.a", library)
# Preserve the original archive member name when replacing one object.
member = OUT / "coreinitialisation.cpp.o"
shutil.copy2(core_object, member)
subprocess.run(["ar", "r", str(library), str(member)], check=True)
report_path = "src/spps/input_output/reportmanager.cpp"
report = (
    (SOURCE / report_path)
    .read_text(errors="surrogateescape")
    .replace("abs(a)", "std::fabs(a)")
    .replace("abs(mu2-mu1)", "std::fabs(mu2-mu1)")
)
report_object = compile_variant(report_path, report, "float-abs")
balloon_library = OUT / "lib-balloon.a"
combined_library = OUT / "lib-combined.a"
shutil.copy2(BUILD / "src/lib_interface/liblib_interface.a", balloon_library)
shutil.copy2(library, combined_library)
for relative in [
    "src/lib_interface/input_output/directivity/directivityBalloon.cpp",
    "src/lib_interface/input_output/directivity/directivityParser.cpp",
]:
    compiled = compile_variant(
        relative, (ROOT / relative).read_text(errors="surrogateescape"), "balloon"
    )
    replacement = OUT / (Path(relative).name + ".o")
    shutil.copy2(compiled, replacement)
    for destination in [balloon_library, combined_library]:
        subprocess.run(["ar", "r", str(destination), str(replacement)], check=True)

link = shlex.split(next(c for c in commands if " -o src/spps/spps " in c))[2:-2]
reference_library = "src/lib_interface/liblib_interface.a"
reference_report = "src/spps/CMakeFiles/spps.dir/input_output/reportmanager.cpp.o"
proof = {
    "sourceReference": json.loads(
        (ROOT / "build/loading-upstream-reference/reference.json").read_text()
    ),
    "variants": {},
}
for label, change_tolerance, change_abs in [
    ("float-abs", False, True),
    ("tolerance", True, False),
    ("combined", True, True),
    ("balloon-poles", False, False),
    ("all-corrections", True, True),
]:
    command = list(link)
    exe = OUT / ("spps-" + label)
    command[command.index("-o") + 1] = str(exe)
    if change_tolerance:
        command[command.index(reference_library)] = str(library)
    if label in ("balloon-poles", "all-corrections"):
        command[
            command.index(str(library) if change_tolerance else reference_library)
        ] = str(combined_library if change_tolerance else balloon_library)
    if change_abs:
        command[command.index(reference_report)] = str(report_object)
    subprocess.run(command, cwd=BUILD, check=True, capture_output=True)
    subprocess.run(
        ["codesign", "--force", "--sign", "-", str(exe)],
        check=True,
        capture_output=True,
    )
    proof["variants"][label] = {
        "path": str(exe),
        "sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
    }

spec = importlib.util.spec_from_file_location(
    "comparison", ROOT / "scripts/compare_native_versions.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.OUT = OUT / "cases"
module.OUT.mkdir(exist_ok=True)
source = Path(
    json.loads((ROOT / "build/loading-closeout-profile/performance.json").read_text())[
        "frozenInput"
    ]
)
current = (
    ROOT
    / "build/dependable-beta-candidate-10/I-Simpa Beta Candidate.app/Contents/Resources/engines/spps/spps"
)
new, _ = module.clone(source, "current", 42)
module.run(current, new)
for label, variant in proof["variants"].items():
    case, _ = module.clone(source, label, 42)
    module.run(Path(variant["path"]), case)
    rows = module.compare(case, new, ".recp")
    variant["rows"] = rows
    variant["matchesCurrent"] = bool(rows) and all(
        r["status"] == "stable" for r in rows
    )
(OUT / "diagnosis.json").write_text(json.dumps(proof, indent=2) + "\n")
print(
    json.dumps({label: v["matchesCurrent"] for label, v in proof["variants"].items()})
)
