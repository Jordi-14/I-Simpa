"""Frozen legacy-engine inputs and an asynchronous, single-job supervisor.

The foundation exporter deliberately accepts only a verified historical mesh
recipe. It binds supported live edits to that recipe and refuses changes that
would need the production geometry/meshing or coupled-spectrum adapter. Solver
math and parameter meanings remain in the existing native executables.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import platform
import queue
import shutil
import signal
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Callable
import uuid
import xml.etree.ElementTree as ET

from .contracts import (ArtifactRecord, EngineCapabilities, EntityKind, JobEvent,
                        JobState, ProcessStage, RunSnapshot, TERMINAL_STATES,
                        ValidationError)
from .legacy_geometry import read_face_group


CAPABILITIES = (
    EngineCapabilities("ctr", "Classical theory of reverberation", True,
                       ("receiver_spectra", "surface_levels")),
    EngineCapabilities("spps", "SPPS", True,
                       ("receiver_echograms", "surface_levels", "particle_statistics")),
)
_NAMESPACE = "{urn:isimpa:workbench:1}"
_COSMETIC_ATTRIBUTES = {"wxid", "exp", "hid", "label", "pr", "readonly",
                       "minValue", "maxValue", "nb"}
_PATH_ATTRIBUTES = {"recepteurss_directory", "recepteurss_filename",
                    "recepteurss_cut_filename", "receiversp_directory",
                    "receiversp_filename", "receiversp_filename_adv", "cumul_filename",
                    "direct_recepteurSOutputName", "sabine_recepteurSOutputName",
                    "eyring_recepteurSOutputName", "modelName", "tetrameshFileName",
                    "particules_directory", "particules_filename",
                    "directivities_directory", "intensity_filename", "intensity_folder",
                    "intensity_rp_filename", "stats_filename"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relative(value: str) -> str:
    value = str(value).replace("\\", "/")
    path = PurePosixPath(value)
    if not value or value.endswith("/") or path.is_absolute() or ".." in path.parts or \
            any(":" in part or "\0" in part for part in path.parts) or str(path) == ".":
        raise ValidationError(f"Run artifact must be a relative file path: {value!r}")
    return str(path)


def _inside(directory: Path, relative: str) -> Path:
    relative = _relative(relative)
    candidate = directory / relative
    try:
        candidate.resolve().relative_to(directory.resolve())
    except ValueError as exc:
        raise ValidationError(f"Run artifact escapes its context: {relative}") from exc
    if candidate.is_symlink():
        raise ValidationError(f"Run artifact is a symbolic link: {relative}")
    return candidate


def _write_json(path: Path, value: Any) -> None:
    payload = (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()
    descriptor, name = tempfile.mkstemp(prefix="." + path.name + ".", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _float(value: str) -> float:
    try:
        result = float(value.replace(",", "."))
    except (ValueError, AttributeError) as exc:
        raise ValidationError(f"Invalid numeric engine input: {value!r}") from exc
    if not math.isfinite(result):
        raise ValidationError("Engine inputs must be finite")
    return result


def _value(node: ET.Element) -> str:
    for key in ("choice", "value", "textValue"):
        if key in node.attrib:
            value = node.attrib[key]
            if key != "textValue":
                _float(value)
                value = value.replace(",", ".")
            return value
    raise ValidationError(f"Missing value for engine property {node.get('name', node.tag)}")


def _semantic(node: ET.Element | None) -> Any:
    """Order-independent legacy object signature, retaining physical properties."""
    if node is None:
        return None
    if not isinstance(node.tag, str) or node.tag in ("rendu", "enumeration"):
        return None
    attributes = []
    for key, value in node.attrib.items():
        if key in _COSMETIC_ATTRIBUTES or key.startswith(_NAMESPACE):
            continue
        if key in ("value", "choice"):
            try:
                value = format(_float(value), ".7g")
            except ValidationError:
                pass
        attributes.append((key, value))
    children = [_semantic(child) for child in node]
    children = sorted((child for child in children if child is not None), key=repr)
    return (node.tag, tuple(sorted(attributes)), tuple(children))


def _export_scalars(node: ET.Element, target: ET.Element) -> None:
    """Port the native ex=1 scalar boundary, without traversing spectra/rendering."""
    for child in node:
        if child.tag == "p" and child.get("ex") == "1":
            target.set(child.attrib["name"], _value(child))
        elif child.tag in ("position", "prop", "configuration"):
            if child.tag != "position" or child.get("ex") == "1":
                _export_scalars(child, target)


def _matches(node: ET.Element, candidates: list[ET.Element], label: str) -> ET.Element:
    signature = _semantic(node)
    matches = [candidate for candidate in candidates if _semantic(candidate) == signature]
    if len(matches) != 1:
        raise ValidationError(f"No unambiguous historical input correspondence for {label}; "
                              "a full preparation adapter is required")
    return matches[0]


def _acoustic_recipe_signature(node: ET.Element) -> Any:
    # The geometry is proved independently. Supported scalar/coordinate edits
    # are exported afresh, while the complete spectral/database configuration
    # must match before its historical effective bands can be reused. Matching
    # therefore uses type, name, spectrum and unhandled parameters together;
    # neither list order nor a display name alone establishes correspondence.
    copied = ET.fromstring(ET.tostring(node))
    for position in list(copied.findall("position")):
        copied.remove(position)
    properties = copied.find("prop")
    if properties is not None:
        for child in list(properties):
            if child.get("ex") == "1" or child.get("name") in ("enable", "description"):
                properties.remove(child)
    return _semantic(copied)


def _original_node(original: ET.Element, live: ET.Element) -> ET.Element:
    native_id = live.get("wxid")
    matches = [node for node in original.iter(live.tag) if node.get("wxid") == native_id]
    if len(matches) != 1:
        raise ValidationError("New acoustic objects require the full preparation adapter")
    return matches[0]


def _method(root: ET.Element, method_id: str) -> ET.Element:
    tag = "tc" if method_id == "ctr" else "spps"
    nodes=root.findall('Core/'+tag);active=root.get('{urn:isimpa:workbench:1}active_'+tag)
    if active:nodes=[n for n in nodes if n.get('{urn:isimpa:workbench:1}entity_id')==active]
    if len(nodes)!=1:raise ValidationError(f'Choose one configured {method_id} instance; no method was guessed')
    return nodes[0]



@dataclass(frozen=True)
class _CoreMesh:
    vertices: tuple[tuple[float, float, float], ...]
    triangles: tuple[tuple[int, int, int], ...]
    offsets: tuple[int, ...]
    receivers: tuple[int, ...]
    fitting: tuple[int, ...]


def _read_core_mesh(data: bytes) -> _CoreMesh:
    if len(data) < 8 or struct.unpack_from("<II", data) != (1, 0):
        raise ValidationError("Unsupported historical core mesh layout")
    offset, visited = 8, set()
    vertices, triangles, offsets, receivers, fitting = [], [], [], [], []
    while offset:
        if offset in visited or offset + 12 > len(data):
            raise ValidationError("Invalid historical core mesh node")
        visited.add(offset)
        kind, child, following = struct.unpack_from("<H2xII", data, offset)
        body, end = offset + 12, following or len(data)
        if end > len(data) or end < body or (following and following <= offset) or child:
            raise ValidationError("Invalid historical core mesh boundary")
        if kind == 0:
            if vertices or body + 4 > end:
                raise ValidationError("Invalid historical vertex block")
            count, = struct.unpack_from("<I", data, body)
            if body + 4 + count * 12 != end:
                raise ValidationError("Truncated historical vertices")
            vertices = list(struct.iter_unpack("<3f", data[body + 4:end]))
        elif kind == 1:
            if body + 260 > end:
                raise ValidationError("Truncated historical mesh group")
            count, = struct.unpack_from("<I", data, body + 256)
            if body + 260 + count * 24 != end:
                raise ValidationError("Truncated historical mesh faces")
            for index in range(count):
                start = body + 260 + index * 24
                a, b, c, _material, receiver, zone = struct.unpack_from("<4I2i", data, start)
                triangles.append((a, b, c))
                offsets.append(start)
                receivers.append(receiver)
                fitting.append(zone)
        else:
            raise ValidationError("Unknown historical core mesh block")
        offset = following
    if not vertices or not triangles or any(i >= len(vertices) for t in triangles for i in t):
        raise ValidationError("Invalid historical mesh topology")
    return _CoreMesh(tuple(vertices), tuple(triangles), tuple(offsets),
                     tuple(receivers), tuple(fitting))


def _recipe(document: Any, method_id: str) -> tuple[str, ET.Element, ET.Element, bytes, bytes]:
    members = document.archive_members()
    geometry = document.geometry()
    if geometry.issues:
        raise ValidationError("Geometry needs attention: " + "; ".join(geometry.issues[:5]))
    for name in sorted(members, reverse=True):
        if not name.endswith("/config.xml") or "/report/" not in name:
            continue
        try:
            config = ET.fromstring(members[name])
            simulation = config.find("simulation")
            if simulation is None:
                continue
            is_ctr = "direct_recepteurSOutputName" in simulation.attrib
            if is_ctr != (method_id == "ctr"):
                continue
            prefix = name.rsplit("/", 1)[0] + "/"
            project = ET.fromstring(members[prefix + "projet_config.xml"])
            mesh_name = _relative(simulation.attrib["modelName"])
            tetra_name = _relative(simulation.attrib["tetrameshFileName"])
            mesh, tetra = members[prefix + mesh_name], members[prefix + tetra_name]
            core = _read_core_mesh(mesh)
            if core.vertices != geometry.vertices or core.triangles != tuple(f.vertices for f in geometry.faces):
                continue
            if _semantic(_method(document.root, method_id).find("mesh_conf")) != \
                    _semantic(_method(project, method_id).find("mesh_conf")):
                continue
            return name, config, project, mesh, tetra
        except (KeyError, ET.ParseError, ValidationError):
            continue
    raise ValidationError("No verified historical mesh matches this geometry and mesh settings; "
                          "new geometry or meshing changes require the full preparation adapter")


def _safe_label(label: str) -> str:
    if not label or label in (".", "..") or any(c in label for c in ("/", "\\", ":", "\0")):
        raise ValidationError("Receiver labels must be valid, distinct file names for this engine")
    return label


def _bind_objects(document: Any, original: ET.Element, historical: ET.Element,
                  config: ET.Element, kind: EntityKind, project_tag: str,
                  container_tag: str, engine_tag: str) -> dict[str, str]:
    old_container = config.find(container_tag)
    if old_container is None:
        old_container = ET.SubElement(config, container_tag)
    old_outputs = {node.get("id"): node for node in old_container.findall(engine_tag)}
    old_container.clear()
    entities = document.entities(kind)
    labels: set[str] = set()
    mapping = {}
    for entity in entities:
        live = document.node_for(entity.ref.entity_id)
        if live.tag != project_tag:
            continue
        base = _original_node(original, live)
        candidates = [node for node in historical.iter(project_tag)
                      if _acoustic_recipe_signature(node) == _acoustic_recipe_signature(base)]
        if len(candidates) != 1:
            raise ValidationError(f"No unambiguous historical spectrum correspondence for {entity.label}")
        prior = candidates[0]
        native = old_outputs.get(prior.get("wxid"))
        if native is None:
            raise ValidationError(f"Missing historical spectrum for {entity.label}")
        # The legacy UI reloads and normalizes spectra from its database at export.
        # Preserve that verified effective spectrum until the coupled adapter exists.
        if _semantic(live.find("spectre")) != _semantic(base.find("spectre")):
            raise ValidationError(f"Spectrum changes on {entity.label} require the coupled spectrum adapter")
        allowed = {"pos_source", "pos_recepteur", "direction_dot"}
        # New/unknown exported child types must not be silently dropped.
        if any(child.tag not in ("position", "prop", "spectre", "rendu") for child in live):
            raise ValidationError(f"Unsupported acoustic extension on {entity.label}")
        if any(child.tag == "position" and child.get("name") not in allowed for child in live):
            raise ValidationError(f"Unsupported position semantics on {entity.label}")
        if kind == EntityKind.SOURCE:
            enable = live.find("prop/p[@name='enable']")
            if enable is not None and _value(enable) == "0":
                continue
            directivity = live.find("prop/p[@name='directivite']")
            if directivity is not None and _value(directivity) != "0":
                raise ValidationError("Directional sources require the directivity/asset preparation adapter")
        output = ET.fromstring(ET.tostring(native))
        _export_scalars(live, output)
        output.set("id", live.attrib["wxid"])
        output.set("name", entity.label)
        if kind == EntityKind.POINT_RECEIVER:
            label = _safe_label(entity.label)
            if label in labels:
                raise ValidationError("Duplicate receiver labels would overwrite native output files")
            labels.add(label)
            output.set("lbl", label)
        for axis in ("x", "y", "z"):
            if axis not in output.attrib:
                raise ValidationError(f"Missing {axis} coordinate for {entity.label}")
            _float(output.attrib[axis])
        old_container.append(output)
        mapping[live.attrib["wxid"]] = entity.ref.entity_id
    return mapping


def _bind_surface_receivers(document: Any, original: ET.Element, historical: ET.Element,
                            config: ET.Element, mesh: _CoreMesh) -> dict[int, int]:
    remap, matched = {}, set()
    geometry = document.geometry()
    indexes = {(face.group_index, face.face_index): index
               for index, face in enumerate(geometry.faces)}
    for entity in document.entities(EntityKind.SURFACE_RECEIVER):
        live = document.node_for(entity.ref.entity_id)
        base = _original_node(original, live)
        if _semantic(base) != _semantic(live):
            raise ValidationError("Surface/cut receiver changes require the full preparation adapter")
        prior = _matches(base, list(historical.iter(live.tag)), entity.label)
        old_id, new_id = int(prior.attrib["wxid"]), int(live.attrib["wxid"])
        matched.add(str(old_id))
        if live.tag == "recepteurs":
            selected = set()
            for group in live.iter("gr"):
                filename = group.get("facesFile")
                if filename:
                    for pair in read_face_group(document.member(filename)):
                        if pair not in indexes:
                            raise ValidationError("Surface receiver references a missing triangle")
                        selected.add(indexes[pair])
            archived = {index for index, receiver in enumerate(mesh.receivers) if receiver == old_id}
            if selected != archived:
                raise ValidationError("Surface receiver mesh correspondence is ambiguous")
            remap[old_id] = new_id
        # Keep the verified cut-grid semantics; only native identity is remapped.
        for child in config.iter():
            if child.tag in ("recepteur_surfacique", "recepteur_surfacique_coupe") and child.get("id") == str(old_id):
                child.set("id", str(new_id))
    unknown = {value for value in mesh.receivers if value >= 0} - set(remap)
    if unknown:
        raise ValidationError("Historical mesh contains unmatched surface receiver identities")
    expected_ids = {node.get("wxid") for tag in ("recepteurs", "recepteurscoupe")
                    for node in historical.iter(tag)}
    if matched != expected_ids:
        raise ValidationError("Removed surface/cut receivers require the full preparation adapter")
    return remap


def _material_definition(document: Any, entity: Any) -> ET.Element:
    material = document.node_for(entity.ref.entity_id)
    output = ET.Element("type_surface", id=entity.native_key)
    frequencies = set()
    for row in material:
        if row.tag == "bfreq":
            frequency = row.get("freq", row.get("name", ""))
            band = ET.Element("bfreq", {key: value.replace(",", ".") for key, value in row.attrib.items()
                                       if key in ("absorb", "diffusion", "loi", "affaiblissement")})
        elif row.tag == "p" and row.get("name", "").isdigit():
            frequency = row.attrib["name"]
            band = ET.Element("bfreq")
            _export_scalars(row, band)
            transmission = row.find("p[@name='transmission']")
            if transmission is not None and _value(transmission) == "0":
                band.attrib.pop("affaiblissement", None)
        else:
            continue
        if not frequency.isdigit() or int(frequency) <= 0 or frequency in frequencies:
            raise ValidationError("Material bands need unique positive frequency centres")
        frequencies.add(frequency)
        band.set("freq", frequency)
        for coefficient in ("absorb", "diffusion"):
            if coefficient not in band.attrib or not 0 <= _float(band.attrib[coefficient]) <= 1:
                raise ValidationError(f"Missing or invalid material {coefficient} at {frequency} Hz")
        law = _float(band.get("loi", "-1"))
        if not law.is_integer() or not 0 <= law <= 6:
            raise ValidationError("Unsupported material diffusion law")
        if "affaiblissement" in band.attrib:
            loss = _float(band.attrib["affaiblissement"])
            if loss < 0 or math.pow(10, -loss / 10) > _float(band.attrib["absorb"]) + 1e-7:
                raise ValidationError("Material transmission exceeds its absorption; review coupled parameters")
        output.append(band)
    parent = document.parent_for(material)
    if parent is not None:
        properties = parent.find("property")
        if properties is not None:
            _export_scalars(properties, output)
    if not frequencies:
        raise ValidationError("Material has no verified frequency data")
    return output


def _same_definition(current: ET.Element, historical: ET.Element) -> bool:
    def values(node: ET.Element) -> dict:
        result = {}
        for key, value in node.attrib.items():
            # The native legacy scalar store is float32. Compare its effective
            # values, rather than serialization precision or display rounding.
            try:
                result[key] = struct.pack("<f", _float(value))
            except (ValidationError, OverflowError):
                result[key] = value
        return result
    if values(current) != values(historical):
        return False
    old_bands = {band.get("freq"): band for band in historical.findall("bfreq")}
    return len(old_bands) == len(current) and all(
        band.get("freq") in old_bands and values(band) == values(old_bands[band.get("freq")])
        for band in current)


def _bind_materials(document: Any, config: ET.Element, data: bytes,
                    receiver_ids: dict[int, int]) -> bytes:
    mesh, geometry = _read_core_mesh(data), document.geometry()
    definitions = {node.attrib["id"]: node for node in config.findall("surface_absorption_enum/type_surface")}
    materials = {entity.native_key: entity for entity in document.materials()}
    modified, verified = bytearray(data), set()
    required_bands = {band.get("freq") for band in config.findall("simulation/freq_enum/bfreq")
                      if band.get("docalc") == "1"}
    container = config.find("surface_absorption_enum")
    if container is None:
        container = ET.SubElement(config, "surface_absorption_enum")
    for index, face in enumerate(geometry.faces):
        material_id = "0"
        if face.entity_id:
            node = document.node_for(face.entity_id).find("p[@name='idmat']")
            if node is None:
                raise ValidationError("An acoustic surface has no material assignment")
            material_id = _value(node)
        if material_id not in materials:
            raise ValidationError(f"Material {material_id} is unavailable in this project/library")
        if not _float(material_id).is_integer() or not 0 <= _float(material_id) < 2 ** 32:
            raise ValidationError("Invalid native material identifier")
        if material_id not in verified:
            current = _material_definition(document, materials[material_id])
            if not required_bands <= {band.get("freq") for band in current}:
                raise ValidationError("Material lacks data at a requested frequency; missing values stay missing")
            if material_id in definitions:
                if not _same_definition(current, definitions[material_id]):
                    raise ValidationError("Material definition differs from the verified engine recipe; "
                                          "review the material migration before calculation")
            else:
                # Native ex=1 and bfreq serialization, sourced from the same
                # authoritative material entity used by the inspector.
                container.append(current)
                definitions[material_id] = current
            verified.add(material_id)
        start = mesh.offsets[index]
        receiver = mesh.receivers[index]
        if mesh.fitting[index] >= 0:
            raise ValidationError("Fitting-zone mesh preparation is not yet supported")
        struct.pack_into("<Ii", modified, start + 12, int(material_id),
                         receiver_ids[receiver] if receiver >= 0 else receiver)
    return bytes(modified)


def _expected(config: ET.Element, method_id: str) -> tuple[str, ...]:
    sim = config.find("simulation")
    outputs = []
    receivers = config.findall("recepteursp/recepteur_ponctuel")
    if method_id == "ctr":
        outputs.append("Main results.gabe")
        outputs.extend(f"Punctual receivers/{node.attrib['name']}.gabe" for node in receivers)
    else:
        outputs.append(sim.get("stats_filename", "SPPS particle statistics.gabe"))
        outputs.append(sim.get("cumul_filename", "Total energy.recp"))
        folder = sim.get("receiversp_directory", "Punctual receivers").rstrip("/")
        filename = sim.get("receiversp_filename", "Sound level.recp")
        advanced = sim.get("receiversp_filename_adv", "Advanced sound level.gap")
        for node in receivers:
            prefix = f"{folder}/{node.attrib['name']}/"
            outputs.extend(prefix + name for name in (filename, advanced,
                           "Punctual receiver intensity.gabe", "Sound level per source.recps"))
            if sim.get("output_recp_bysource") == "1":
                names = [_safe_label(source.attrib["name"]) for source in config.findall("sources/source")]
                if len(names) != len(set(names)):
                    raise ValidationError("Duplicate source labels would overwrite source-specific outputs")
                outputs.extend(prefix + name + "/" + filename for name in names)
        if _float(sim.get("nbparticules_rendu", "0")) > 0:
            particle_folder = sim.get("particules_directory", "Particles/").rstrip("/")
            outputs.extend(particle_folder + "/" + band.attrib["freq"] + "/" +
                           sim.get("particules_filename", "particles.pbin")
                           for band in sim.findall("freq_enum/bfreq") if band.get("docalc") == "1")
    has_surface = bool(config.findall("recepteurss/recepteur_surfacique"))
    has_cut = bool(config.findall("recepteurss/recepteur_surfacique_coupe"))
    if has_surface or has_cut:
        folders = [sim.get("recepteurss_directory", "Surface receiver/").rstrip("/")]
        if method_id == "ctr":
            folders = [sim.attrib[key].rstrip("/") + "/" + folders[0] for key in
                       ("direct_recepteurSOutputName", "sabine_recepteurSOutputName", "eyring_recepteurSOutputName")]
        bands = [band.attrib["freq"] + " Hz" for band in sim.findall("freq_enum/bfreq")
                 if band.get("docalc") == "1"] if sim.get("output_recs_byfreq") == "1" else []
        for folder in folders:
            filenames = ([sim.get("recepteurss_filename", "Sound level.csbin")] if has_surface else []) + \
                ([sim.get("recepteurss_cut_filename", "rs_cut.csbin")] if has_cut else [])
            outputs.extend(folder + "/" + band + "/" + filename
                           for band in [*bands, "Global"] for filename in filenames)
    return tuple(dict.fromkeys(_relative(path) for path in outputs))


def _runtime(executable: Path) -> dict:
    dependencies = []
    command = ["otool", "-L", str(executable)] if sys.platform == "darwin" else \
        (["ldd", str(executable)] if sys.platform.startswith("linux") else None)
    if command:
        try:
            probe = subprocess.run(command, capture_output=True, text=True, timeout=10, check=False)
            for line in probe.stdout.splitlines()[1:]:
                text = line.strip().split(" (", 1)[0]
                if " => " in text:
                    text = text.split(" => ", 1)[1]
                if text.startswith("/"):
                    path = Path(text)
                    dependencies.append({"path": text, "sha256": _hash(path) if path.is_file() else None,
                                         "status": "file" if path.is_file() else "system shared cache"})
        except (OSError, subprocess.SubprocessError):
            dependencies.append({"status": "dependency inspection unavailable"})
    return {"system": platform.system(), "release": platform.release(),
            "version": platform.version(), "machine": platform.machine(),
            "dependencies": dependencies, "supervisor_python": platform.python_version(),
            "environment": {"LANG": "C", "LC_ALL": "C"}}


def prepare_run(document: Any, method_id: str, executable: Path | str,
                storage_root: Path | str, mesher: Path | str | None = None
                ) -> tuple[RunSnapshot, tuple[ProcessStage, ...]]:
    """Freeze supported live inputs; preserve imported/historical data unchanged.

    mesher is reserved for the full preparation adapter. A supplied executable
    never causes an unverified mesh recipe or shared legacy temp directory to be
    used. Changed geometry/meshing requires that later adapter and fails here.
    """
    aliases = {"tc": "ctr", "classicalTheory": "ctr", "SPPS": "spps"}
    method_id = aliases.get(method_id, method_id)
    if method_id not in {cap.method_id for cap in CAPABILITIES}:
        raise ValidationError("Unsupported calculation method")
    if document.read_only:
        raise ValidationError("Cannot prepare a calculation from an unsupported future project schema")
    executable = Path(executable).expanduser().resolve()
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise ValidationError(f"Calculation executable is missing or not executable: {executable}")
    if any(_value(node) != "0" for zone in document.root.iter("encombrement")
           for node in zone.findall("prop/p[@name='useforcalculation']")):
        raise ValidationError("Active fitting zones require the full geometry/meshing preparation adapter")
    recipe_name, config, historical, mesh_bytes, tetra_bytes = _recipe(document, method_id)
    original = ET.fromstring(document.original_project_xml())
    if list(document.root.iter("volume")) or historical.findall("Scene/donnees/volumes/volume"):
        raise ValidationError("Acoustic volume preparation requires the full geometry/meshing adapter")
    # No active fitting zones were accepted above; do not retain a historical
    # cuboid fitting definition just because it has no tagged mesh triangles.
    fitting = config.find("encombrement_enum")
    if fitting is not None:
        fitting.clear()
    method = _method(document.root, method_id)
    simulation = config.find("simulation")
    _export_scalars(method, simulation)
    frequency = simulation.find("freq_enum")
    if frequency is None:
        frequency = ET.SubElement(simulation, "freq_enum")
    frequency.clear()
    for band in method.findall("core_conf_bfreq/p"):
        ET.SubElement(frequency, "bfreq", freq=band.attrib["name"], docalc=_value(band))
    active = [b for b in frequency if b.get("docalc") == "1"]
    if not active:
        raise ValidationError("Select at least one frequency band")
    environment = document.root.find("Scene/projet/atmoconfig")
    if environment is None:
        raise ValidationError("Missing environmental conditions")
    native_environment = config.find("condition_atmospherique")
    if native_environment is None:
        native_environment = ET.SubElement(config, "condition_atmospherique")
    _export_scalars(environment, native_environment)
    source_map = _bind_objects(document, original, historical, config, EntityKind.SOURCE,
                               "source", "sources", "source")
    receiver_map = _bind_objects(document, original, historical, config, EntityKind.POINT_RECEIVER,
                                 "recepteurp", "recepteursp", "recepteur_ponctuel")
    if not source_map:
        raise ValidationError("Activate at least one source")
    if not receiver_map and not document.entities(EntityKind.SURFACE_RECEIVER):
        raise ValidationError("Create at least one receiver")
    core_mesh = _read_core_mesh(mesh_bytes)
    surface_map = _bind_surface_receivers(document, original, historical, config, core_mesh)
    mesh_bytes = _bind_materials(document, config, mesh_bytes, surface_map)
    for key in _PATH_ATTRIBUTES:
        if key in simulation.attrib:
            value = simulation.attrib[key].replace("\\", "/")
            if value:
                _relative(value.rstrip("/"))
            simulation.set(key, value)
    if config.find("sources/source[@directivite='5']") is not None:
        raise ValidationError("Directivity balloons require the referenced-asset preparation adapter")
    native_names = [_relative(simulation.attrib[key]) for key in ("modelName", "tetrameshFileName")]
    reserved = {"config.xml", "project.xml", "original-project.xml", "runtime.json", "entity-map.json",
                "snapshot.json", "job.json", "events.jsonl", "outputs.json"}
    if len(set(native_names)) != len(native_names) or any(
            name in reserved or name.split("/", 1)[0] in ("engine", "project-assets", "logs", "tmp")
            for name in native_names):
        raise ValidationError("Native model/mesh input paths overlap reserved run evidence")
    storage = Path(storage_root).expanduser().resolve()
    storage.mkdir(parents=True, exist_ok=True)
    run_id, created = str(uuid.uuid4()), _now()
    directory = storage / run_id
    directory.mkdir()
    try:
        (directory / "engine").mkdir()
        frozen_exe = directory / "engine" / executable.name
        shutil.copyfile(executable, frozen_exe)
        frozen_exe.chmod(executable.stat().st_mode | stat.S_IXUSR)
        config.set("workingdirectory", str(directory) + os.sep)
        blobs = {"config.xml": ET.tostring(config, encoding="utf-8", xml_declaration=True),
                 _relative(simulation.attrib["modelName"]): mesh_bytes,
                 _relative(simulation.attrib["tetrameshFileName"]): tetra_bytes,
                 "project.xml": document.project_xml(),
                 "original-project.xml": document.original_project_xml()}
        for name, data in blobs.items():
            path = _inside(directory, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        # Capture the active project assets, including unknown referenced data.
        # Historical report and temporary working data are not simulation inputs.
        for name, data in document.archive_members().items():
            if not name.startswith(document.base_prefix) or name.endswith("/"):
                continue
            relative = name[len(document.base_prefix):]
            if relative.startswith(("report/", "temp/")) or name == document.project_xml_member:
                continue
            path = _inside(directory, "project-assets/" + relative)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        runtime = _runtime(executable)
        _write_json(directory / "runtime.json", runtime)
        _write_json(directory / "entity-map.json", {
            "project_id": document.project_id, "scenario_id": document.scenario_id,
            "sources": source_map, "point_receivers": receiver_map,
            "surface_receivers": {entity.native_key: entity.ref.entity_id for entity in
                                  document.entities(EntityKind.SURFACE_RECEIVER)},
            "materials": {entity.native_key: entity.ref.entity_id for entity in document.materials()},
        })
        expected = _expected(config, method_id)
        artifacts = tuple(ArtifactRecord(path.relative_to(directory).as_posix(), _hash(path), path.stat().st_size)
                          for path in sorted(directory.rglob("*")) if path.is_file())
        exe_hash = _hash(frozen_exe)
        runtime_identity = hashlib.sha256(json.dumps(runtime, sort_keys=True).encode()).hexdigest()
        snapshot = RunSnapshot(run_id, document.project_id, document.scenario_id,
                               directory, method_id, frozen_exe, exe_hash, artifacts,
                               expected, created, "captured; verified historical mesh", runtime_identity)
        _write_json(directory / "snapshot.json", {
            "schema_version": 1, "run_id": run_id, "project_id": snapshot.project_id,
            "scenario_id": snapshot.scenario_id, "method_id": method_id, "created_at": created,
            "executable": frozen_exe.relative_to(directory).as_posix(), "executable_sha256": exe_hash,
            "original_executable": str(executable), "runtime_identity": runtime_identity,
            "artifacts": [asdict(record) for record in artifacts],
            "expected_outputs": expected, "recipe": recipe_name,
            "preparation_scope": "verified historical mesh with supported live bindings",
            "limitations": ["Geometry, meshing, surface/cut receiver and fitting-zone changes require full preparation",
                            "Spectrum/directivity and changed material coefficients require coupled adapters",
                            "Native runtime libraries are identified and checked; full portable runtime packaging is pending"],
        })
        manifest = directory / "snapshot.json"
        snapshot = RunSnapshot(**{**snapshot.__dict__, "artifacts": artifacts + (
            ArtifactRecord("snapshot.json", _hash(manifest), manifest.stat().st_size),)})
        for record in snapshot.artifacts:
            path = directory / record.relative_path
            path.chmod(path.stat().st_mode & ~0o222)
        stage = ProcessStage(JobState.RUNNING, (str(frozen_exe), str(directory / "config.xml")), expected)
        return snapshot, (stage,)
    except BaseException:
        shutil.rmtree(directory, ignore_errors=True)
        raise


def verify_snapshot(snapshot: RunSnapshot) -> None:
    for record in snapshot.artifacts:
        path = _inside(snapshot.directory, record.relative_path)
        if not path.is_file() or path.stat().st_size != record.size or _hash(path) != record.sha256:
            raise ValidationError(f"Frozen input changed or is unavailable: {record.relative_path}")
    if not snapshot.executable.is_file() or _hash(snapshot.executable) != snapshot.executable_sha256:
        raise ValidationError("Frozen calculation executable changed or is unavailable")
    runtime_path = snapshot.directory / "runtime.json"
    if runtime_path.is_file():
        runtime = json.loads(runtime_path.read_text())
        if runtime["system"] != platform.system() or runtime["version"] != platform.version() or \
                runtime["machine"] != platform.machine():
            raise ValidationError("The captured native runtime differs from this machine")
        for dependency in runtime.get("dependencies", []):
            if dependency.get("sha256"):
                path = Path(dependency["path"])
                if not path.is_file() or _hash(path) != dependency["sha256"]:
                    raise ValidationError(f"Captured native runtime dependency changed: {path}")


def original_engine_status(snapshot: RunSnapshot) -> str:
    """Disclose changes to the original executable without altering frozen inputs."""
    manifest = json.loads((snapshot.directory / "snapshot.json").read_text())
    original = Path(manifest["original_executable"])
    if not original.is_file():
        return "unavailable"
    return "unchanged" if _hash(original) == snapshot.executable_sha256 else "changed"


def _validate_output(path: Path) -> None:
    if not path.is_file() or path.stat().st_size == 0:
        raise ValidationError(f"Expected output is missing or empty: {path.name}")
    if path.suffix.lower() == ".recps":
        from .results import read_gabe
        read_gabe(path)
    elif path.suffix.lower() in (".gabe", ".recp", ".gap", ".csbin"):
        from .results import validate_result_file
        validate_result_file(path)


def process_command_matches(observed,expected):
    if observed==expected:return True
    # macOS can replace a Python symlink path with its framework executable
    # after exec. Require identical arguments and the same executable file;
    # never accept merely matching basenames or a different command suffix.
    actual,separator,args=observed.partition(' ')
    wanted,wanted_separator,wanted_args=expected.partition(' ')
    if not separator or not wanted_separator or args!=wanted_args:return False
    try:return os.path.samefile(actual,wanted)
    except (OSError,ValueError):return False


def process_matches(pid,expected_command):
    if os.name!='posix':return False
    try:
        result=subprocess.run(['ps','-p',str(int(pid)),'-o','command='],capture_output=True,text=True,timeout=3)
        return result.returncode==0 and process_command_matches(result.stdout.strip(),expected_command)
    except (OSError,ValueError,subprocess.SubprocessError):return False


@dataclass
class _Job:
    snapshot: RunSnapshot
    stages: tuple[ProcessStage, ...]
    state: JobState = JobState.QUEUED
    cancelled: threading.Event = field(default_factory=threading.Event)
    process: subprocess.Popen | None = None
    external_pid: int | None = None


class JobSupervisor:
    """Observed process states, frozen inputs, one active job, no GUI callbacks."""
    def __init__(self, storage_root: Path | str | None = None,
                 output_validator: Callable[[Path], None] = _validate_output, *, recover: bool = True) -> None:
        self._jobs: dict[str, _Job] = {}
        self._recovered: dict[str, JobState] = {}
        self._queue: queue.Queue[str | None] = queue.Queue()
        self._events: queue.Queue[JobEvent] = queue.Queue()
        self._condition = threading.Condition(threading.RLock())
        self._closed = False
        self._validate_output = output_validator
        if storage_root is not None and recover:
            self._recover(Path(storage_root))
        self._worker = threading.Thread(target=self._work, name="isimpa-job-supervisor", daemon=True)
        self._worker.start()

    def _recover(self, storage: Path) -> None:
        if not storage.exists():
            return
        for path in storage.glob("*/job.json"):
            if path.is_symlink() or path.parent.is_symlink():
                continue
            try:
                record = json.loads(path.read_text())
                state = JobState(record["state"])
                if state not in TERMINAL_STATES:
                    state = JobState.INTERRUPTED
                    record.update(state=state.value, timestamp=_now(),
                                  message="Application ended before an observed terminal state; partial output retained")
                    _write_json(path, record)
                self._recovered[record["run_id"]] = state
                self._events.put(JobEvent(record["run_id"], state, record.get("message", ""), timestamp=_now()))
            except (OSError, ValueError, KeyError):
                continue

    def submit(self, snapshot: RunSnapshot, stages: tuple[ProcessStage, ...]) -> str:
        with self._condition:
            if self._closed:
                raise RuntimeError("Job supervisor is closed")
            if snapshot.run_id in self._jobs or snapshot.run_id in self._recovered:
                raise ValidationError("A run identity may only be executed once; prepare a new snapshot to rerun")
            if not stages:
                raise ValidationError("A calculation needs at least one observed process stage")
            if any(stage.state not in (JobState.PREPARING, JobState.MESHING, JobState.RUNNING,
                                       JobState.POSTPROCESSING) or not stage.argv for stage in stages):
                raise ValidationError("Invalid calculation process stage")
            self._jobs[snapshot.run_id] = _Job(snapshot, tuple(stages))
            self._emit(snapshot.run_id, JobState.QUEUED, "Frozen calculation queued")
            self._queue.put(snapshot.run_id)
            return snapshot.run_id

    def _emit(self, run_id: str, state: JobState, message: str) -> None:
        with self._condition:
            job = self._jobs[run_id]
            if job.state in TERMINAL_STATES:
                return
            if job.cancelled.is_set() and state not in (JobState.CANCELLING, JobState.CANCELLED,
                                                        JobState.FAILED, JobState.INTERRUPTED):
                return
            event = JobEvent(run_id, state, message, timestamp=_now())
            record = {"run_id": run_id, "state": state.value, "message": message,
                      "timestamp": event.timestamp}
            try:
                _write_json(job.snapshot.directory / "job.json", record)
                with (job.snapshot.directory / "events.jsonl").open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(record, ensure_ascii=False) + "\n")
            except OSError:
                if state not in (JobState.FAILED, JobState.CANCELLED, JobState.INTERRUPTED):
                    raise
            job.state = state
            self._events.put(event)
            self._condition.notify_all()

    def drain_events(self) -> tuple[JobEvent, ...]:
        events = []
        while True:
            try:
                events.append(self._events.get_nowait())
            except queue.Empty:
                return tuple(events)

    def state(self, run_id: str) -> JobState:
        with self._condition:
            if run_id in self._jobs:
                return self._jobs[run_id].state
            return self._recovered[run_id]

    def wait(self, run_id: str, timeout: float | None = None) -> JobState | None:
        deadline = None if timeout is None else time.monotonic() + timeout
        with self._condition:
            while self.state(run_id) not in TERMINAL_STATES:
                remaining = None if deadline is None else deadline - time.monotonic()
                if remaining is not None and remaining <= 0:
                    return None
                self._condition.wait(remaining)
            return self.state(run_id)

    def cancel(self, run_id: str) -> None:
        with self._condition:
            job = self._jobs[run_id]
            if job.state in TERMINAL_STATES:
                return
            job.cancelled.set()
            self._emit(run_id, JobState.CANCELLED if job.state == JobState.QUEUED else JobState.CANCELLING,
                       "Cancelled before execution" if job.state == JobState.QUEUED else "Cancellation requested")

    @staticmethod
    def _terminate(process: subprocess.Popen) -> None:
        if process.poll() is not None:
            return
        try:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGTERM)
            else:
                process.terminate()
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
            process.wait(timeout=2)
        except ProcessLookupError:
            pass

    def _work(self) -> None:
        while True:
            run_id = self._queue.get()
            if run_id is None:
                return
            job = self._jobs[run_id]
            if job.cancelled.is_set():
                continue
            try:
                with self._condition:
                    while any(j.external_pid and j.state not in TERMINAL_STATES for j in self._jobs.values()) and not job.cancelled.is_set():
                        self._condition.wait(.5)
                self._run(run_id, job)
            except BaseException as error:
                if job.process is not None:
                    self._terminate(job.process)
                state = JobState.CANCELLED if job.cancelled.is_set() else JobState.FAILED
                self._emit(run_id, state, str(error) or type(error).__name__)

    def _run(self, run_id: str, job: _Job) -> None:
        snapshot = job.snapshot
        with self._condition:
            if job.cancelled.is_set() or job.state in TERMINAL_STATES:
                return
        self._emit(run_id, JobState.VALIDATING, "Checking frozen inputs, executable and native runtime")
        verify_snapshot(snapshot)
        artifact_names = {record.relative_path for record in snapshot.artifacts}
        for relative in snapshot.expected_outputs:
            if _relative(relative) in artifact_names or _inside(snapshot.directory, relative).exists():
                raise ValidationError("Output context contains previous data; prepare a new isolated run")
        self._emit(run_id, JobState.PREPARING, "Using this run's captured inputs and verified mesh context")
        log_dir = snapshot.directory / "logs"
        log_dir.mkdir(exist_ok=True)
        temporary = snapshot.directory / "tmp"
        temporary.mkdir(exist_ok=True)
        environment = {"PATH": os.defpath, "LANG": "C", "LC_ALL": "C", "TMPDIR": str(temporary)}
        if os.name == "nt" and "SystemRoot" in os.environ:
            environment["SystemRoot"] = os.environ["SystemRoot"]
        for index, stage in enumerate(job.stages):
            if job.cancelled.is_set():
                self._emit(run_id, JobState.CANCELLED, "Calculation cancelled; partial outputs retained")
                return
            verify_snapshot(snapshot)
            executable = Path(stage.argv[0]).resolve()
            try:
                relative_executable = executable.relative_to(snapshot.directory.resolve()).as_posix()
            except ValueError as exc:
                raise ValidationError("Process executable is outside the frozen run") from exc
            if relative_executable not in artifact_names:
                raise ValidationError("Process executable was not captured with this run")
            for relative in stage.expected_outputs:
                if _relative(relative) in artifact_names or _inside(snapshot.directory, relative).exists():
                    raise ValidationError("Process stage would reuse an existing output")
            self._emit(run_id, stage.state, "Starting " + executable.name)
            runner = snapshot.directory / 'process_runner.py'
            if runner.is_file() and 'process_runner.py' in artifact_names:
                request_path = log_dir / f'{index:02d}-runner.json'
                nonce = str(uuid.uuid4())
                argv=[sys.executable,'-B',*stage.argv] if stage.python else list(stage.argv)
                if stage.python:
                    import numpy
                    for key in ('PYTHONHOME','PYTHONPATH'):
                        if key in os.environ:environment[key]=os.environ[key]
                    environment['PYTHONPATH']=str(Path(numpy.__file__).resolve().parent.parent)+os.pathsep+environment.get('PYTHONPATH','')
                    environment.update(PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
                request = {'nonce':nonce,'argv':argv,'directory':str(snapshot.directory),
                           'environment':environment,'stdout':str(log_dir/f'{index:02d}-{stage.state.value}.stdout.log'),
                           'stderr':str(log_dir/f'{index:02d}-{stage.state.value}.stderr.log')}
                _write_json(request_path,request)
                with (log_dir/f'{index:02d}-runner.log').open('wb') as runner_log:
                    job.process = subprocess.Popen([sys.executable,'-B',str(runner),str(request_path)],cwd=snapshot.directory,
                        env=environment,stdin=subprocess.DEVNULL,stdout=runner_log,stderr=subprocess.STDOUT,
                        start_new_session=(os.name=='posix'))
                    if os.name=='posix':
                        try:identity=subprocess.run(['ps','-p',str(job.process.pid),'-o','command='],capture_output=True,text=True,timeout=3).stdout.strip()
                        except (OSError,subprocess.SubprocessError):identity=''

                        _write_json(log_dir/f'{index:02d}-process.json',{'pid':job.process.pid,'command':identity,'nonce':nonce,'statusFile':request_path.with_suffix('.status.json').name})
                    while job.process.poll() is None:
                        if job.cancelled.wait(.05):self._terminate(job.process);break
                    wrapper_code=job.process.wait();job.process=None
                if job.cancelled.is_set():return_code=-15
                else:
                    result=json.loads(request_path.with_suffix('.status.json').read_text())
                    if wrapper_code!=0 or result.get('nonce')!=nonce or result.get('returnCode') is None:
                        raise ValidationError('Native runner did not record a verified exit status')
                    return_code=result['returnCode']
            else:
                with (log_dir / f"{index:02d}-{stage.state.value}.stdout.log").open("wb") as stdout, \
                        (log_dir / f"{index:02d}-{stage.state.value}.stderr.log").open("wb") as stderr:
                    job.process = subprocess.Popen(stage.argv, cwd=snapshot.directory, env=environment,
                                                   stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                                   start_new_session=(os.name == "posix"))
                    while job.process.poll() is None:
                        if job.cancelled.wait(0.05):
                            self._terminate(job.process)
                            break
                    return_code = job.process.wait()
                    job.process = None
            if job.cancelled.is_set():
                self._emit(run_id, JobState.CANCELLED, "Calculation cancelled; logs and partial outputs retained")
                return
            if return_code != 0:
                raise ValidationError(f"{stage.state.value.capitalize()} process exited with status {return_code}; see logs")
            for relative in stage.expected_outputs:
                self._validate_output(_inside(snapshot.directory, relative))
        self._finish(run_id,job)

    def _finish(self,run_id,job,verified_exit=True):
        snapshot=job.snapshot
        artifact_names={record.relative_path for record in snapshot.artifacts}
        self._emit(run_id, JobState.POSTPROCESSING, "Validating requested outputs and recording their integrity")
        verify_snapshot(snapshot)
        outputs = []
        for relative in snapshot.expected_outputs:
            path = _inside(snapshot.directory, relative)
            self._validate_output(path)
            outputs.append(asdict(ArtifactRecord(relative, _hash(path), path.stat().st_size)))
        recorded = {record["relative_path"] for record in outputs}
        for path in sorted(snapshot.directory.rglob("*")):
            if not path.is_file() or path.is_symlink():
                continue
            relative = path.relative_to(snapshot.directory).as_posix()
            if relative in artifact_names or relative in recorded or relative.startswith(("logs/", "tmp/")) \
                    or relative in ("job.json", "events.jsonl", "outputs.json", "native-job.json"):
                continue
            # All raw outputs receive integrity records, including formats that
            # the initial workbench cannot yet display (e.g. particle animation).
            if path.suffix.lower() in (".gabe", ".recp", ".gap", ".recps", ".csbin"):
                self._validate_output(path)
            outputs.append(asdict(ArtifactRecord(relative, _hash(path), path.stat().st_size)))
        if job.cancelled.is_set():
            self._emit(run_id, JobState.CANCELLED, "Calculation cancelled during output validation")
            return
        if not verified_exit:
            tail=''.join(p.read_text(errors='replace')[-16000:] for p in (snapshot.directory/'logs').glob('*-running.stdout.log'))
            if 'End of calculation.' not in tail or 'Output results files.' not in tail:
                raise ValidationError('The disconnected process did not leave complete native output markers; partial output retained')
        _write_json(snapshot.directory / "outputs.json", {"run_id": run_id, "artifacts": outputs,
                    "completion_evidence":"observed_zero_exit" if verified_exit else "unverified_native_exit"})
        with self._condition:
            if job.cancelled.is_set():
                self._emit(run_id, JobState.CANCELLED, "Calculation cancelled during output recording")
            else:
                self._emit(run_id, JobState.SUCCEEDED if verified_exit else JobState.INTERRUPTED,
                           "Process completed and every requested output passed validation" if verified_exit else
                           "Complete output files recovered; original native exit status was not observed.")

    def adopt_completed(self,snapshot,return_code):
        job=_Job(snapshot,(),state=JobState.POSTPROCESSING)
        with self._condition:self._jobs[snapshot.run_id]=job;self._recovered.pop(snapshot.run_id,None)
        try:
            if return_code!=0:raise ValidationError('Native process exited with status '+str(return_code))
            self._finish(snapshot.run_id,job)
        except BaseException as error:self._emit(snapshot.run_id,JobState.FAILED,str(error))

    def attach(self,snapshot,pid,expected_command,status_path=None,nonce=None):
        """Observe an existing process without relaunching it. Only a durable runner
        receipt can prove its exit status; legacy orphans remain unverified."""
        verify_snapshot(snapshot)
        if not process_matches(pid,expected_command):raise ValidationError('Captured process is no longer running')
        job=_Job(snapshot,(),state=JobState.RUNNING,external_pid=pid)
        with self._condition:
            self._jobs[snapshot.run_id]=job;self._recovered.pop(snapshot.run_id,None)
            self._emit(snapshot.run_id,JobState.RUNNING,'Reconnected to the existing native process.'+(' The older controller did not retain an exit receipt; outputs will be kept if completion cannot be verified.' if not status_path else ''))
        def observe():
            try:
                while process_matches(pid,expected_command):
                    if job.cancelled.wait(.5):
                        if process_matches(pid,expected_command):
                            try:os.killpg(pid,signal.SIGTERM)
                            except ProcessLookupError:pass
                        self._emit(snapshot.run_id,JobState.CANCELLED,'Cancelled; native logs and partial outputs retained');return
                result=json.loads(Path(status_path).read_text()) if status_path and Path(status_path).is_file() else {}
                if nonce and result.get('nonce')==nonce and type(result.get('returnCode')) is int:
                    if result['returnCode']!=0:raise ValidationError('Native process exited with status '+str(result['returnCode']))
                    self._finish(snapshot.run_id,job)
                else:
                    try:self._finish(snapshot.run_id,job,verified_exit=False)
                    except ValidationError as error:self._emit(snapshot.run_id,JobState.INTERRUPTED,str(error))
            except BaseException as error:self._emit(snapshot.run_id,JobState.FAILED,str(error))
        threading.Thread(target=observe,name='isimpa-attached-'+snapshot.run_id,daemon=True).start()

    def close(self) -> None:
        with self._condition:
            if self._closed:
                return
            self._closed = True
            for run_id, job in self._jobs.items():
                if job.state not in TERMINAL_STATES:
                    self.cancel(run_id)
            self._queue.put(None)
        self._worker.join(timeout=6)

    def __enter__(self) -> "JobSupervisor":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()
