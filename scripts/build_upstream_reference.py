#!/usr/bin/env python3
"""Build upstream 1.4 native sources using the current pinned build dependencies."""

from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = "929a5c8e5f590b189f29155faeff8670f3699479"
OUT = ROOT / "build/loading-upstream-reference"
SOURCE = OUT / "source"
SOURCE.mkdir(parents=True, exist_ok=True)
archive = OUT / "source.tar"
with archive.open("wb") as stream:
    subprocess.run(
        [
            "git",
            "archive",
            REFERENCE,
            "src/lib_interface",
            "src/spps",
            "src/ctr",
            "LICENSE.md",
        ],
        cwd=ROOT,
        stdout=stream,
        check=True,
    )
with tarfile.open(archive) as stream:
    stream.extractall(SOURCE, filter="data")
shutil.copytree(ROOT / "cmake", SOURCE / "cmake", dirs_exist_ok=True)
(SOURCE / "CMakeLists.txt").write_text("""cmake_minimum_required(VERSION 3.15)
project(isimpa VERSION 1.4.0)
set(CMAKE_CXX_STANDARD 11)
set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -O3 -fPIC -Wno-error=c++11-narrowing")
include(cmake/CPM.cmake)
include(cmake/SetupBoost.cmake)
enable_testing()
macro(COPY_LIB LIBPATH DESTINATION)
 get_filename_component(UT_SHARED_FILE ${LIBPATH} NAME)
 configure_file(${LIBPATH} ${DESTINATION}/${UT_SHARED_FILE} COPYONLY)
endmacro()
add_subdirectory(src/lib_interface)
add_subdirectory(src/spps)
add_subdirectory(src/ctr)
""")
env = {**os.environ, "CPM_SOURCE_CACHE": str(ROOT / "build/deps")}
subprocess.run(
    [
        "cmake",
        "-S",
        str(SOURCE),
        "-B",
        str(OUT / "build"),
        "-G",
        "Ninja",
        "-DCMAKE_BUILD_TYPE=Release",
        "-DISIMPA_PIN_BOOST=ON",
    ],
    env=env,
    check=True,
)
subprocess.run(
    [
        "cmake",
        "--build",
        str(OUT / "build"),
        "--target",
        "spps",
        "classicalTheory",
        "--parallel",
        "1",
    ],
    check=True,
)
proof = {
    "upstreamCommit": REFERENCE,
    "tag": "v1.4.0_snapshot_14_01_2026",
    "buildAdaptation": "Minimal native-only CMake entry and existing pinned Boost setup; upstream native source files are retained exactly.",
    "files": {},
}
for path in SOURCE.joinpath("src").rglob("*"):
    if path.is_file():
        relative = path.relative_to(SOURCE).as_posix()
        expected = subprocess.check_output(
            ["git", "show", REFERENCE + ":" + relative], cwd=ROOT
        )
        assert path.read_bytes() == expected, relative
for target in ["spps/spps", "ctr/classicalTheory"]:
    path = OUT / "build/src" / target
    subprocess.run(["codesign", "--force", "--sign", "-", str(path)], check=True)
    proof["files"][target] = {
        "path": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
(OUT / "reference.json").write_text(json.dumps(proof, indent=2) + "\n")
print(json.dumps(proof, indent=2))
