#!/usr/bin/env python3
"""Read-only evidence for the I-Simpa redesign's original project corpus.

This is a fixture oracle, not a production importer or serializer. It uses only
Python's standard library and never extracts or rewrites a project archive.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile


REPOSITORY = Path(__file__).resolve().parents[1]
CORPUS = Path("src/isimpa/resources/doc")
EXPECTED = Path("tests/redesign_baseline/original-corpus.json")
RESULT_SUFFIXES = {".gabe", ".recp", ".gap", ".csbin", ".rpi", ".pbin"}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def xml_value(element: ET.Element, *, omit_working_directory: bool = False) -> list:
    """Retain ordered children, unknown elements, identities, and all properties.

    Attribute order and formatting-only whitespace have no XML meaning here.
    Real text, including meaningful whitespace within it, is retained verbatim.
    Only the separate portable engine-input fingerprint omits workingdirectory.
    """
    attributes = dict(element.attrib)
    if omit_working_directory and element.tag == "configuration":
        attributes.pop("workingdirectory", None)
    return [
        element.tag,
        sorted(attributes.items()),
        element.text if element.text and element.text.strip() else None,
        [xml_value(child, omit_working_directory=omit_working_directory)
         for child in element],
        element.tail if element.tail and element.tail.strip() else None,
    ]


def xml_fingerprint(data: bytes, *, portable_engine_input: bool = False) -> str:
    root = ET.fromstring(data)
    return sha256(json.dumps(
        xml_value(root, omit_working_directory=portable_engine_input),
        ensure_ascii=False, separators=(",", ":"),
    ).encode("utf-8"))


def number_evidence(value: float | int | str) -> float | int | str | dict:
    if isinstance(value, float) and not math.isfinite(value):
        return {"validity": "nonfinite", "raw": repr(value)}
    return value


def fixture_gabe(data: bytes) -> dict:
    """Decode the bundled little-endian GABE v2 regression fixtures.

    Layout evidence: src/lib_interface/input_output/gabe/gabe.cpp. Historic v2
    files write zero header-length fields; the native reader uses 20/280 anyway.
    Unknown column types are retained by hash, not guessed or coerced to zero.
    """
    if len(data) < 20:
        raise ValueError("Truncated GABE file header")
    version, file_header, column_header, count, read_only = struct.unpack_from(
        "<iiiiB", data)
    if version != 2 or file_header not in (0, 20) or column_header not in (0, 280):
        raise ValueError("This oracle only supports the bundled GABE v2 layout")
    if count < 0 or count > (len(data) - 20) // 280:
        raise ValueError("Invalid GABE column count")
    columns = []
    offset = 20
    for _ in range(count):
        if offset + 280 > len(data):
            raise ValueError("Truncated GABE column header")
        kind, rows, byte_count, header_bytes = struct.unpack_from(
            "<H2xiqq", data, offset)
        label_bytes = data[offset + 24:offset + 279].split(b"\0", 1)[0]
        try:
            label = label_bytes.decode("utf-8")
        except UnicodeDecodeError:
            label = label_bytes.decode("cp1252")
        offset += 280
        if min(rows, byte_count, header_bytes) < 0:
            raise ValueError("Negative GABE column size")
        start = offset + header_bytes
        end = start + byte_count
        if end > len(data):
            raise ValueError("Truncated GABE column payload")
        raw = data[start:end]
        values = None
        if kind in (50, 51):
            if byte_count != rows * 4:
                raise ValueError("Inconsistent GABE numeric row count")
            values = [number_evidence(value) for value in struct.unpack(
                "<" + str(rows) + ("f" if kind == 50 else "i"), raw)]
        elif kind == 52:
            if byte_count != rows * 50:
                raise ValueError("Inconsistent GABE text row count")
            values = []
            for index in range(rows):
                value = raw[index * 50:(index + 1) * 50].split(b"\0", 1)[0]
                try:
                    values.append(value.decode("utf-8"))
                except UnicodeDecodeError:
                    values.append(value.decode("cp1252"))
        columns.append({"type": kind, "rows": rows, "label": label,
                        "payload_sha256": sha256(raw), "values": values})
        offset = end
    if offset != len(data):
        raise ValueError("Unaccounted trailing data in GABE fixture")
    return {"format_version": version, "read_only": bool(read_only),
            "columns": columns}


def project_evidence(path: Path) -> dict:
    with zipfile.ZipFile(path) as archive:
        names = [entry.filename for entry in archive.infolist() if not entry.is_dir()]
        if len(names) != len(set(names)):
            raise ValueError(f"Duplicate archive members: {path}")
        roots = [name for name in names if len(PurePosixPath(name).parts) == 2
                 and PurePosixPath(name).name == "projet_config.xml"]
        if len(roots) != 1:
            raise ValueError(f"Expected one project document: {path}")
        project_root = ET.fromstring(archive.read(roots[0]))
        counts = {tag: sum(1 for _ in project_root.iter(tag)) for tag in
                  ("source", "recepteurp", "recepteurscoupe", "recepteurss",
                   "encombrement", "volume", "materiau", "gr")}
        properties = []
        for element in project_root.iter():
            if "wxid" in element.attrib:
                properties.append((element.tag, element.attrib["wxid"]))
        members = {}
        engine_runs = []
        result_counts: dict[str, int] = {}
        selected_tables = {}
        for name in sorted(names):
            data = archive.read(name)  # zipfile also verifies each member's CRC.
            suffix = PurePosixPath(name).suffix.lower()
            member = {"bytes": len(data), "sha256": sha256(data)}
            if suffix == ".xml":
                member["xml_sha256"] = xml_fingerprint(data)
                root = ET.fromstring(data)
                if root.tag == "configuration" and root.find("simulation") is not None:
                    member["portable_input_sha256"] = xml_fingerprint(
                        data, portable_engine_input=True)
                    sim = root.find("simulation")
                    engine_runs.append({
                        "configuration": name,
                        "bands_hz": [int(band.attrib["freq"]) for band in
                                     sim.findall("freq_enum/bfreq")
                                     if band.attrib.get("docalc") == "1"],
                        "sources": len(root.findall("sources/source")),
                        "point_receivers": len(root.findall("recepteursp/recepteur_ponctuel")),
                        "model": sim.attrib.get("modelName"),
                        "tetramesh": sim.attrib.get("tetrameshFileName"),
                    })
            if suffix in RESULT_SUFFIXES:
                result_counts[suffix] = result_counts.get(suffix, 0) + 1
            if "Classical theory of reverberation" in name and name.endswith(
                    ("Main results.gabe", "Receiver 1.gabe", "Receiver 2.gabe")):
                selected_tables[name] = fixture_gabe(data)
            members[name] = member
        return {
            "archive_sha256": sha256(path.read_bytes()),
            "project_document": roots[0],
            "application_version": project_root.attrib.get("appversion"),
            "object_tag_counts": counts,
            "xml_id_count": len(properties),
            "identity_sha256": sha256(json.dumps(properties, separators=(",", ":")).encode()),
            "engine_runs": engine_runs, "result_counts": result_counts,
            "selected_historical_tables": selected_tables, "members": members,
        }


def corpus_evidence(repository: Path = REPOSITORY) -> dict:
    projects = sorted((repository / CORPUS).rglob("*.proj"))
    if not projects:
        raise ValueError(f"No project fixtures under {repository / CORPUS}")
    binary_paths = [
        "src/python_bindings/tests/retrocompat_test.gabe",
        "src/python_bindings/tests/rs_cut.csbin",
        "src/python_bindings/tests/mesh.cbin",
        "src/python_bindings/tests/tetramesh.mbin",
        "src/spps/tests/config.xml", "src/spps/tests/speaker-test3.txt",
    ]
    files = {name: {"bytes": len((repository / name).read_bytes()),
                    "sha256": sha256((repository / name).read_bytes())}
             for name in binary_paths}
    return {
        "evidence_schema": 1,
        "source_commit": "929a5c8e5f590b189f29155faeff8670f3699479",
        "projects": {str(path.relative_to(repository)): project_evidence(path)
                     for path in projects},
        "standalone_fixtures": files,
        "legacy_gabe": fixture_gabe((repository / binary_paths[0]).read_bytes()),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--write", type=Path, help="Write a new evidence manifest; never modifies inputs")
    group.add_argument("--verify", type=Path, nargs="?", const=REPOSITORY / EXPECTED,
                       help="Verify current fixtures against the committed baseline")
    args = parser.parse_args(argv)
    try:
        evidence = corpus_evidence()
        if args.write:
            args.write.parent.mkdir(parents=True, exist_ok=True)
            args.write.write_text(json.dumps(evidence, indent=2, ensure_ascii=False,
                                            allow_nan=False) + "\n", encoding="utf-8")
        elif args.verify:
            expected = json.loads(args.verify.read_text(encoding="utf-8"))
            if evidence != expected:
                changed = [key for key in sorted(set(evidence["projects"]) |
                                                set(expected["projects"]))
                           if evidence["projects"].get(key) != expected["projects"].get(key)]
                print("FAIL: corpus differs from baseline", file=sys.stderr)
                for key in changed:
                    print(f"  {key}", file=sys.stderr)
                if not changed:
                    print("  standalone fixtures or evidence schema changed", file=sys.stderr)
                return 1
        else:
            print(json.dumps(evidence, indent=2, ensure_ascii=False, allow_nan=False))
        if args.write or args.verify:
            project_count = len(evidence["projects"])
            member_count = sum(len(p["members"]) for p in evidence["projects"].values())
            print(f"PASS: {project_count} original projects, {member_count} file members, "
                  f"{len(evidence['standalone_fixtures'])} standalone fixtures")
        return 0
    except (OSError, ValueError, zipfile.BadZipFile, ET.ParseError, struct.error) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
