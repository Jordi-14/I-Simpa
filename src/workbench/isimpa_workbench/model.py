"""Loss-preserving project authority and validated application edits.

The XML tree is the model. Entity and property objects are fresh projections;
commands hold deltas to that tree, never another editable project representation.
Unknown XML and archive members are retained. Imported archives are never edited
in place; upgraded saves stage and verify a complete ZIP before atomic replace.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
from io import BytesIO
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
import threading
from typing import Any, Iterable
import uuid
import xml.etree.ElementTree as ET
from xml.sax.saxutils import quoteattr
import zipfile

from .contracts import (CommandStack, EditCommand, Entity, EntityKind, EntityRef,
                        PropertySpec, PropertyValue, SelectionModel,
                        SharedValue, ValidationError, shared_value)
from .legacy_geometry import (Geometry, associate_face_groups, read_face_group,
                              read_scene_mesh)

SCHEMA_VERSION = 1
NS = "urn:isimpa:workbench:1"
ET.register_namespace("wb", NS)
_SCHEMA = f"{{{NS}}}schema_version"
_PROJECT = f"{{{NS}}}project_id"
_SCENARIO = f"{{{NS}}}scenario_id"
_ENTITY = f"{{{NS}}}entity_id"
_MAX_ARCHIVE = 2 * 1024 ** 3
_MAX_MEMBER = 512 * 1024 ** 2
_MAX_XML = 64 * 1024 ** 2
_NAMESPACE_LOCK = threading.RLock()


def _tag(node: ET.Element) -> str:
    return node.tag.rsplit("}", 1)[-1] if isinstance(node.tag, str) else ""


def _number(text: str) -> float:
    """Read the decimal-comma spelling used by historical French projects."""
    text = text.strip()
    if "," in text and "." not in text and text.count(",") == 1:
        text = text.replace(",", ".")
    return float(text)


def _parse_xml(data: bytes) -> ET.Element:
    if len(data) > _MAX_XML:
        raise ValidationError("Project XML exceeds the supported size limit")
    if b"<!doctype" in data.replace(b"\x00", b"").lower():
        raise ValidationError("Project XML must not contain a document type declaration")
    try:
        return ET.fromstring(data, parser=ET.XMLParser(
            target=ET.TreeBuilder(insert_comments=True, insert_pis=True)))
    except ET.ParseError as exc:
        raise ValidationError(f"Invalid project XML: {exc}") from exc


def _namespace_context(data: bytes) -> tuple[dict[str, str], list[str]]:
    """Retain declarations that ElementTree otherwise discards from QName values.

    Root declarations are safe to restore at their original scope. New or rebound
    nested declarations need exact lexical scope preservation; this adapter opens
    those documents read-only rather than promoting a binding into other scopes.
    """
    declarations: dict[str, str] = {}
    reasons: list[str] = []
    depth = 0
    for event, value in ET.iterparse(BytesIO(data), events=("start-ns", "start", "end")):
        if event == "start-ns":
            prefix, uri = value
            prefix = prefix or ""
            if depth == 0:
                declarations[prefix] = uri
            elif declarations.get(prefix, "" if prefix == "" else None) != uri:
                reasons.append(f"Namespace prefix '{prefix or '(default)'}' has a nested declaration or rebinding; writable migration cannot preserve its QName scope")
        elif event == "start":
            depth += 1
        else:
            depth -= 1
    if "wb" in declarations and declarations["wb"] != NS:
        reasons.append("The project's 'wb' namespace prefix is reserved by an extension; writable migration is disabled to preserve its QName meaning")
    return declarations, list(dict.fromkeys(reasons))


def _serialize_with_namespaces(root: ET.Element, declarations: dict[str, str]) -> bytes:
    """Use ElementTree's serializer while preserving root QName prefix bindings."""
    uris = set()
    for node in root.iter():
        names = [node.tag, *node.attrib]
        for name in names:
            if isinstance(name, str) and name.startswith("{"):
                uris.add(name[1:].split("}", 1)[0])
    occupied = set(declarations) | {"xml", "xmlns"}
    prefixes = {}
    for index, uri in enumerate(sorted(uris)):
        candidates = [prefix for prefix, bound in declarations.items()
                      if bound == uri and prefix and not re.fullmatch(r"ns\d+", prefix)]
        if uri == "http://www.w3.org/XML/1998/namespace":
            prefix = "xml"
        elif candidates:
            prefix = candidates[0]
        elif uri == NS and "wb" not in occupied:
            prefix = "wb"
        else:
            prefix = f"isimpa_ns{index}"
            while prefix in occupied:
                prefix += "_"
        occupied.add(prefix)
        prefixes[uri] = prefix
    # register_namespace is process-global. Scope its effect to this serialization
    # and restore the exact standard-library registry, including other adapters'
    # registrations. No second XML model or serializer is introduced.
    with _NAMESPACE_LOCK:
        registry = ET._namespace_map.copy()
        try:
            for uri, prefix in prefixes.items():
                ET.register_namespace(prefix, uri)
            data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        finally:
            ET._namespace_map.clear()
            ET._namespace_map.update(registry)
    root_tag = re.search(rb"<(?![!?])[^>]*>", data)
    if root_tag is None:
        raise ValidationError("Cannot locate serialized project root")
    head = root_tag.group(0)
    emitted = {match.group(1).decode("utf-8") if match.group(1) else ""
               for match in re.finditer(rb"\sxmlns(?::([^\s=]+))?=", head)}
    additions = []
    for prefix, uri in declarations.items():
        if prefix not in emitted:
            name = "xmlns:" + prefix if prefix else "xmlns"
            additions.append(" " + name + "=" + quoteattr(uri))
    if additions:
        insert_at = root_tag.end() - (2 if head.endswith(b"/>") else 1)
        data = data[:insert_at] + "".join(additions).encode("utf-8") + data[insert_at:]
    return data


def _member_name(name: str) -> str:
    if not name or "\\" in name or "\x00" in name:
        raise ValidationError("Invalid archive member path")
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or (path.parts and ":" in path.parts[0]):
        raise ValidationError("Archive member escapes the project")
    normalized = str(path)
    if normalized in ("", "."):
        raise ValidationError("Invalid archive member path")
    return normalized + ("/" if name.endswith("/") else "")


@dataclass(frozen=True)
class _Binding:
    node: ET.Element
    attribute: str
    spec: PropertySpec


def _value(binding: _Binding) -> Any:
    text = binding.node.get(binding.attribute)
    if text is None:
        return None
    try:
        kind = binding.spec.value_type
        if kind == "float":
            result = _number(text)
            return result if math.isfinite(result) else None
        if kind == "int":
            result = _number(text)
            return int(result) if math.isfinite(result) and result.is_integer() else None
        if kind == "bool":
            return {"1": True, "0": False, "true": True, "false": False}.get(text.lower())
        return text
    except (TypeError, ValueError, OverflowError):
        return None


def _validated_text(spec: PropertySpec, value: Any) -> str:
    if spec.read_only:
        raise ValidationError(f"{spec.label} is read-only")
    if spec.value_type in ("float", "int"):
        if isinstance(value, bool):
            raise ValidationError(f"{spec.label} requires a number")
        try:
            number = _number(str(value))
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValidationError(f"{spec.label} requires a number") from exc
        if not math.isfinite(number):
            raise ValidationError(f"{spec.label} requires a finite number")
        if spec.value_type == "int" and not number.is_integer():
            raise ValidationError(f"{spec.label} requires an integer")
        if spec.minimum is not None and number < spec.minimum:
            raise ValidationError(f"{spec.label} must be at least {spec.minimum:g} {spec.unit}".strip())
        if spec.maximum is not None and number > spec.maximum:
            raise ValidationError(f"{spec.label} must be at most {spec.maximum:g} {spec.unit}".strip())
        return str(int(number)) if spec.value_type == "int" else repr(number)
    if spec.value_type == "bool":
        if isinstance(value, bool):
            return "1" if value else "0"
        mapped = {"1": "1", "0": "0", "true": "1", "false": "0"}.get(str(value).lower())
        if mapped is None:
            raise ValidationError(f"{spec.label} requires true or false")
        return mapped
    if value is None:
        raise ValidationError(f"{spec.label} cannot be missing")
    text = str(value)
    if spec.choices and text not in {item[0] for item in spec.choices}:
        raise ValidationError(f"Unsupported choice for {spec.label}")
    return text


class ProjectDocument:
    """A single project document; open and edits never execute project scripts."""

    def __init__(self, path: Path, members: dict[str, bytes], infos: dict[str, zipfile.ZipInfo],
                 xml_member: str, *, resource_path: Path | None = None) -> None:
        self.source_path = path.resolve()
        self.saved_path: Path | None = None
        self.project_xml_member = xml_member
        self.base_prefix = xml_member.rsplit("/", 1)[0] + "/" if "/" in xml_member else ""
        self.container_format = "legacy_proj"
        self._original_imports = []
        self._container_opaque = {}
        self._container_manifest_extra = {}
        self._container_member_extra = {}
        self._members = members
        self._infos = infos
        self._original_xml = members[xml_member]
        self.root = _parse_xml(self._original_xml)
        self._namespace_declarations, namespace_reasons = _namespace_context(self._original_xml)
        if _tag(self.root).lower() not in ("projet", "project", "configuration"):
            raise ValidationError("The archive does not contain an I-Simpa project document")
        self.original_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
        schema_text = self.root.get(_SCHEMA)
        if schema_text is None:
            schema_text = self.root.get("workbench_schema_version")
        for key, text in self.root.attrib.items():
            if key.startswith("{urn:isimpa:workbench:") and key.endswith("}schema_version"):
                schema_text = text
        try:
            schema = int(schema_text) if schema_text is not None else 0
        except ValueError:
            schema = SCHEMA_VERSION + 1
        unsupported_schema = schema > SCHEMA_VERSION or schema < 0
        # The legacy container has no independent schema field. A newer major
        # or minor application version is not evidence of writable compatibility.
        legacy_version = re.match(r"^(\d+)\.(\d+)", self.root.get("appversion", ""))
        if schema == 0 and legacy_version and tuple(map(int, legacy_version.groups())) > (1, 4):
            namespace_reasons.append("Legacy application version is newer than the verified 1.4 format")
        self.read_only = unsupported_schema or bool(namespace_reasons)
        self.read_only_reason = ("This project uses an unsupported future schema" if unsupported_schema
                                 else "; ".join(namespace_reasons))
        self.imported = schema == 0
        self._protected_paths = {self.source_path} if self.imported else set()
        previous_report = {}
        try:
            previous_report = json.loads(members.get(self.base_prefix + "workbench/migration-report.json", b"{}"))
            if not isinstance(previous_report, dict):
                previous_report = {}
        except (ValueError, UnicodeError):
            pass
        self._previous_report = previous_report
        self.warnings: list[str] = list(namespace_reasons)
        original_source = previous_report.get("original_source", str(self.source_path))
        if isinstance(original_source, str) and original_source:
            self._protected_paths.add(Path(original_source).resolve())
        self._recovered = self.base_prefix + "workbench/recovery.json" in members
        digest = hashlib.sha256(self._original_xml).hexdigest()
        generated_id = str(uuid.uuid5(uuid.NAMESPACE_URL, "urn:isimpa:project:" + digest))
        self.project_id = self._valid_uuid(self.root.get(_PROJECT, generated_id), "project")
        default_scenario = str(uuid.uuid5(uuid.UUID(self.project_id), "scenario:baseline"))
        self.scenario_id = self._valid_uuid(self.root.get(_SCENARIO, default_scenario), "scenario")
        if not self.read_only:
            self.root.set(_SCHEMA, str(SCHEMA_VERSION))
            self.root.set(_PROJECT, self.project_id)
            self.root.set(_SCENARIO, self.scenario_id)
        self.selection = SelectionModel(self.project_id, self.scenario_id,
                                        validator=self._validate_selection_ref)
        self.commands = CommandStack()
        self.changed = self.commands.changed
        self._extension_assets: dict[str, bytes] = {}
        self._nodes: dict[str, tuple[ET.Element, EntityKind, str]] = {}
        self._parents = {child: parent for parent in self.root.iter() for child in parent}
        self._node_ids: dict[ET.Element, str] = {}
        self._geometry: Geometry | None = None
        self._index_entities()
        self._load_library(resource_path)
        self.migration_report = {
            "schema_version": SCHEMA_VERSION,
            "source": str(self.source_path),
            "source_sha256": self.original_sha256,
            "original_source": original_source,
            "original_source_sha256": previous_report.get("original_source_sha256", self.original_sha256),
            "original_appversion": self.root.get("appversion", "unknown"),
            "project_id": self.project_id,
            "scenario_id": self.scenario_id,
            "application_library": self._library_metadata,
            "changes": (["Added persistent project, scenario and entity UUIDs",
                         "Preserved legacy XML values, unknown extension data and archive assets"]
                        if self.imported else []),
            "scientific_parameters_changed_by_migration": False,
            "read_only": self.read_only,
            "read_only_reason": self.read_only_reason,
            "limitations": ["Historical engine/runtime provenance remains unknown unless separately captured"],
            "warnings": list(self.warnings),
        }

    @staticmethod
    def _valid_uuid(value: str, label: str) -> str:
        try:
            return str(uuid.UUID(value))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValidationError(f"Invalid persistent {label} identity") from exc

    @classmethod
    def open(cls, path: str | Path, *, resource_path: str | Path | None = None) -> ProjectDocument:
        path = Path(path)
        members: dict[str, bytes] = {}
        infos: dict[str, zipfile.ZipInfo] = {}
        try:
            with zipfile.ZipFile(path) as archive:
                total = 0
                for info in archive.infolist():
                    name = _member_name(info.filename)
                    if name in members:
                        raise ValidationError(f"Duplicate archive member: {name}")
                    if (info.external_attr >> 16) & 0o170000 == 0o120000:
                        raise ValidationError("Project archives cannot contain symbolic links")
                    total += info.file_size
                    if total > _MAX_ARCHIVE or info.file_size > _MAX_MEMBER:
                        raise ValidationError("Project archive exceeds the supported size limit")
                    members[name] = archive.read(info)
                    infos[name] = info
        except (zipfile.BadZipFile, OSError, RuntimeError) as exc:
            raise ValidationError(f"Cannot read project archive: {exc}") from exc
        modern=False
        if "manifest.json" in members:
            try:modern=json.loads(members['manifest.json']).get('format')=='org.isimpa.project'
            except (ValueError,AttributeError):pass
        if modern or path.suffix.lower()=='.isimpa':
            from .project_format import decode
            logical,xml_member,originals,opaque,manifest=decode(members)
            document=cls(path,logical,{},xml_member,resource_path=Path(resource_path) if resource_path is not None else None)
            if manifest.get('projectId')!=document.project_id or manifest.get('scenarioId')!=document.scenario_id:raise ValidationError('Project manifest/document identities disagree')
            document.container_format='isimpa';document._original_imports=originals;document._container_opaque=opaque
            known={'format','schemaVersion','requiredFeatures','documentMember','projectId','scenarioId','name','members','originals'}
            document._container_manifest_extra={k:v for k,v in manifest.items() if k not in known}
            document._container_member_extra={r['name']:{k:v for k,v in r.items() if k not in ('name','sha256','bytes','object')} for r in manifest['members']}
            return document
        if path.suffix.lower()=='.isimpa':raise ValidationError('An .isimpa project requires a versioned manifest; renaming a .proj file is not conversion')
        candidates = [name for name in members if PurePosixPath(name).name == "projet_config.xml"]
        if not candidates:
            raise ValidationError("Project archive has no projet_config.xml")
        depth = min(name.count("/") for name in candidates)
        candidates = [name for name in candidates if name.count("/") == depth]
        if len(candidates) != 1:
            raise ValidationError("Project archive contains ambiguous root documents")
        return cls(path, members, infos, candidates[0],
                   resource_path=Path(resource_path) if resource_path is not None else None)

    @property
    def dirty(self) -> bool:
        return self.commands.dirty or self._recovered

    @property
    def title(self) -> str:
        for node in self.root.iter():
            if node.get("name") == "projectname":
                return node.get("textValue", node.get("value", self.source_path.stem))
        return self.source_path.stem

    def _kind(self, node: ET.Element) -> EntityKind | None:
        eid = node.get("eid")
        if eid == "5":
            return EntityKind.SURFACE if "pointer" not in node.attrib else None
        if eid == "44" and node.get("idmateriau") is not None:
            return EntityKind.MATERIAL
        found = {"16": EntityKind.SOURCE, "8": EntityKind.POINT_RECEIVER,
                 "12": EntityKind.SURFACE_RECEIVER, "97": EntityKind.SURFACE_RECEIVER,
                 "54": EntityKind.FITTING_ZONE, "56": EntityKind.FITTING_ZONE,
                 "86": EntityKind.VOLUME, "66": EntityKind.OTHER,
                 "62": EntityKind.OTHER}.get(eid)
        if found:
            return found
        parent = self._parents.get(node)
        if parent is not None and _tag(parent) == "Core" and eid is not None:
            return EntityKind.METHOD
        return None

    def _index_entities(self) -> None:
        def visit(node: ET.Element, path: str) -> None:
            kind = self._kind(node)
            if kind:
                generated = str(uuid.uuid5(uuid.UUID(self.project_id), "entity:" + path))
                entity_id = self._valid_uuid(node.get(_ENTITY, generated), "entity")
                if entity_id in self._nodes:
                    raise ValidationError("Duplicate persistent entity identity")
                if not self.read_only:
                    node.set(_ENTITY, entity_id)
                self._nodes[entity_id] = (node, kind, "project")
                self._node_ids[node] = entity_id
            for index, child in enumerate(node):
                visit(child, f"{path}/{_tag(child)}[{index}]")
        visit(self.root, "/" + _tag(self.root))

    def _load_library(self, resource_path: Path | None) -> None:
        if resource_path is None:
            resource_path = Path(__file__).resolve().parents[2] / "isimpa" / "resources"
        library = resource_path if resource_path.name == "appconst.xml" else resource_path / "appconst.xml"
        self.library_path = library
        self._library_bytes: bytes | None = None
        self._library_assets: dict[str, bytes] = {}
        member = self.base_prefix + "workbench/application-library.xml"
        previous = self._previous_report.get("application_library")
        if previous is not None and not isinstance(previous, dict):
            raise ValidationError("Invalid captured application-library metadata")
        if member in self._members or (previous and previous.get("status") == "captured"):
            if not previous or previous.get("status") != "captured" or previous.get("archive_member") != member:
                raise ValidationError("Captured application library has no verifiable integrity record")
            data = self._members.get(member)
            if data is None or hashlib.sha256(data).hexdigest() != previous.get("sha256"):
                raise ValidationError("Captured application library is missing or has been modified; external substitution is disabled")
            self._library_bytes = data
            self._library_metadata = json.loads(json.dumps(previous))
            for record in previous.get("assets", []):
                if not isinstance(record, dict) or not isinstance(record.get("relative_path"), str):
                    raise ValidationError("Invalid captured application-asset metadata")
                if record.get("status") != "captured":
                    self.warnings.append(f"Application asset unavailable: {record['relative_path']}")
                    continue
                relative = _member_name(record["relative_path"])
                expected_member = self.base_prefix + "workbench/application-assets/" + relative
                if record.get("archive_member") != expected_member:
                    raise ValidationError("Invalid captured application-asset path")
                asset = self._members.get(expected_member)
                if asset is None or hashlib.sha256(asset).hexdigest() != record.get("sha256"):
                    raise ValidationError(f"Captured application asset is missing or modified: {relative}")
                self._library_assets[expected_member] = asset
        elif not self.imported:
            # An upgraded archive without a captured library must not acquire
            # different material/spectrum/directivity values from this machine.
            self._library_metadata = dict(previous) if previous else {
                "status": "unavailable", "origin": "not captured in this archive", "assets": []}
            self.warnings.append("Application library was not captured; external definitions have not been substituted")
            return
        elif not library.is_file():
            self._library_metadata = {"status": "unavailable", "origin": str(library), "assets": []}
            self.warnings.append(f"Application library unavailable: {library}")
            return
        else:
            self._library_bytes = library.read_bytes()
            self._library_metadata = {
                "status": "captured", "archive_member": member,
                "sha256": hashlib.sha256(self._library_bytes).hexdigest(),
                "origin": str(library.resolve()),
                "contents": "Raw application XML: materials, spectra and directivity definitions",
                "assets": [],
            }
        library_root = _parse_xml(self._library_bytes)
        if self.imported and member not in self._members:
            # Native application directivities use the exact Directivities/
            # resource folder (appconfig.cpp), never a guessed asset location.
            references = []
            for section in library_root:
                if _tag(section) != "appdirectivities":
                    continue
                for definition in section:
                    for item in definition:
                        if item.get("name") == "file":
                            filename = item.get("value", item.get("textValue", ""))
                            references.append(filename)
            for filename in dict.fromkeys(references):
                record = {"relative_path": "Directivities/" + filename, "status": "unavailable"}
                try:
                    relative = _member_name(filename.replace("\\", "/"))
                    asset_path = library.parent / "Directivities" / relative
                    if not asset_path.resolve().is_relative_to((library.parent / "Directivities").resolve()):
                        raise ValidationError("Application asset escapes its resource folder")
                    if not asset_path.is_file():
                        self.warnings.append(f"Application directivity asset unavailable: {filename}")
                    else:
                        archive_member = self.base_prefix + "workbench/application-assets/Directivities/" + relative
                        data = asset_path.read_bytes()
                        self._library_assets[archive_member] = data
                        record.update(status="captured", relative_path="Directivities/" + relative,
                                      archive_member=archive_member,
                                      sha256=hashlib.sha256(data).hexdigest(), size=len(data),
                                      origin=str(asset_path.resolve()))
                except (ValidationError, OSError) as exc:
                    self.warnings.append(f"Application directivity asset unavailable: {filename}: {exc}")
                self._library_metadata["assets"].append(record)
        library_parents = {child: parent for parent in library_root.iter() for child in parent}
        self._parents.update(library_parents)
        used = {node.get("idmateriau") for node, kind, _ in self._nodes.values()
                if kind == EntityKind.MATERIAL}
        for node in library_root.iter():
            native_id = node.get("idmateriau")
            if _tag(node) == "materiau" and native_id is not None and native_id not in used:
                entity_id = str(uuid.uuid5(uuid.UUID(self.project_id), "library-material:" + native_id))
                self._nodes[entity_id] = (node, EntityKind.MATERIAL, "application library")
                self._node_ids[node] = entity_id
                used.add(native_id)

    def application_library_xml(self) -> bytes | None:
        """Captured raw material, spectrum and directivity definitions, or unknown."""
        return self._library_bytes

    def application_asset(self, relative_path: str) -> bytes:
        """Read captured application bytes; missing assets never use a local fallback."""
        relative = _member_name(relative_path.replace("\\", "/"))
        return self._library_assets[self.base_prefix + "workbench/application-assets/" + relative]

    def _bindings(self, entity_id: str) -> dict[str, _Binding]:
        node, kind, provenance = self._nodes[entity_id]
        bindings: dict[str, _Binding] = {}
        readonly = self.read_only or provenance != "project"

        def number_bound(item: ET.Element, attribute: str) -> float | None:
            text = item.get(attribute)
            try:
                value = _number(text) if text is not None else None
                return value if value is not None and math.isfinite(value) else None
            except ValueError:
                return None

        def add(item: ET.Element, attribute: str, key: str, *, position: bool = False,
                implicit_type: str | None = None) -> None:
            eid = item.get("eid")
            value_type = implicit_type or {"24": "int", "25": "float", "26": "bool",
                                          "69": "bool", "23": "choice"}.get(eid, "str")
            if key == "idmat":
                value_type = "str"
            choices = tuple((e.get("id", ""), e.get("value", "")) for e in item if _tag(e) == "enumeration")
            label = item.get("label") or key
            unit = "m" if position else ""
            if not unit:
                match = re.search(r"\((m3|m²|m2|m|s|Hz|dB|%|°C)\)", label)
                unit = match.group(1) if match else ""
            spec = PropertySpec(key, label, value_type, unit,
                                number_bound(item, "minValue"), number_bound(item, "maxValue"),
                                readonly or item.get("readonly") == "1" or
                                kind == EntityKind.MATERIAL or key.startswith("spectrum."), choices)
            bindings[key] = _Binding(item, attribute, spec)

        def walk(item: ET.Element, prefix: str = "", position: bool = False) -> None:
            if item is not node and item in self._node_ids:
                return
            tag, name = _tag(item), item.get("name", "")
            if item.get('eid')=='21':
                for channel in 'rgb':
                    if channel in item.attrib:add(item,channel,prefix+name+'.'+channel,implicit_type='int')
            if tag == "position":
                section = "position" if name in ("pos_source", "pos_recepteur", "volpos") else name
                prefix = f"{section}."
                position = True
            elif tag == "spectre":
                prefix += "spectrum."
            elif tag in ("core_conf_bfreq",):
                prefix += "bands."
            elif tag in ("p", "bfreq") and len([e for e in item if _tag(e) != "enumeration"]):
                prefix += name + "."
            if tag in ("p", "bfreq"):
                attribute = next((attr for attr in ("value", "textValue", "choice") if attr in item.attrib), None)
                if attribute:
                    add(item, attribute, prefix + name, position=position)
                # Old material bands carry coefficients as attributes instead of children.
                if tag == "bfreq":
                    for attr in ("absorb", "diffusion", "affaiblissement", "loi"):
                        if attr in item.attrib:
                            key = prefix + name + "." + attr
                            add(item, attr, key, implicit_type="int" if attr == "loi" else "float")
            for child in item:
                walk(child, prefix, position)
        walk(node)
        if kind == EntityKind.MATERIAL:
            parent = self.parent_for(node)
            if parent is not None:
                for child in parent:
                    if child is not node and _tag(child) in ('prop','rendu','property','matcolor'):
                        walk(child, 'metadata.' if _tag(child) in ('prop','property') else 'display.')
        for child in node.iter():
            if child.get('eid')=='21':
                prefix=('display.' if kind==EntityKind.MATERIAL else '')+child.get('name','color')
                for axis in 'rgb':
                    if axis in child.attrib:add(child,axis,prefix+'.'+axis,implicit_type='int')
        return bindings

    def entities(self, kind: EntityKind | str | None = None) -> list[Entity]:
        requested = EntityKind(kind) if kind is not None else None
        return [self.entity(entity_id) for entity_id, (_, found, _) in self._nodes.items()
                if requested is None or found == requested]

    def entity(self, entity_id: str | EntityRef) -> Entity:
        entity_id = self._checked_id(entity_id)
        node, kind, provenance = self._nodes[entity_id]
        label = node.get("name", _tag(node))
        if kind == EntityKind.MATERIAL:
            parent = self._parents.get(node)
            if parent is not None:
                label = parent.get("name", label)
        properties = {key: PropertyValue(binding.spec, _value(binding), provenance)
                      for key, binding in self._bindings(entity_id).items()}
        native = node.get("idmateriau", "") if kind == EntityKind.MATERIAL else node.get("wxid", "")
        return Entity(EntityRef(self.project_id, self.scenario_id, entity_id, kind), label, properties, native)

    def _checked_id(self, entity_id: str | EntityRef) -> str:
        if isinstance(entity_id, EntityRef):
            if entity_id.project_id != self.project_id or entity_id.scenario_id != self.scenario_id:
                raise ValidationError("Entity belongs to a different project or scenario")
            entity_id = entity_id.entity_id
        if entity_id not in self._nodes:
            raise ValidationError("Entity does not exist in this document")
        return entity_id

    def _validate_selection_ref(self, ref: EntityRef) -> None:
        entity_id = self._checked_id(ref)
        if self._nodes[entity_id][1] != ref.kind:
            raise ValidationError("Selected entity kind does not match the document")

    def node_for(self, entity_id: str | EntityRef) -> ET.Element:
        """Read-only adapter access. Supported editing must use document commands."""
        return self._nodes[self._checked_id(entity_id)][0]

    def parent_for(self, node: ET.Element) -> ET.Element | None:
        """Read-only parent lookup for adapters exporting compound legacy objects."""
        return self._parents.get(node)

    def materials(self) -> list[Entity]:
        return self.entities(EntityKind.MATERIAL)

    def mixed_value(self, entity_ids: Iterable[str | EntityRef], property_key: str) -> SharedValue:
        values = []
        for entity_id in entity_ids:
            properties = self.entity(entity_id).properties
            item = properties.get(property_key)
            values.append(item.value if item is not None else None)
        return shared_value(values)

    def _editable_ids(self, entity_ids: Iterable[str | EntityRef]) -> list[str]:
        if self.read_only:
            raise ValidationError(self.read_only_reason + "; editing is disabled")
        ids = list(dict.fromkeys(self._checked_id(entity_id) for entity_id in entity_ids))
        if not ids:
            raise ValidationError("Select at least one object")
        return ids

    def _execute_deltas(self, label: str, deltas: list[tuple[ET.Element, str, str | None, str | None]]) -> None:
        if not deltas:
            return
        for node,attribute,before,after in deltas:
            if not isinstance(attribute,str) or not attribute or after is not None and not isinstance(after,str):raise ValidationError('Invalid native XML attribute edit')
        def apply() -> None:
            for node, attribute, _, after in deltas:
                if after is None:node.attrib.pop(attribute,None)
                else:node.set(attribute, after)
        def revert() -> None:
            for node, attribute, before, _ in deltas:
                if before is None:node.attrib.pop(attribute,None)
                else:node.set(attribute, before)
        self.commands.execute(EditCommand(label, apply, revert))

    def assign_material(self, entity_ids: Iterable[str | EntityRef], material_id: str | EntityRef) -> None:
        ids = self._editable_ids(entity_ids)
        if isinstance(material_id, EntityRef):
            material_id = self._checked_id(material_id)
        materials = self.materials()
        found = next((mat for mat in materials if mat.ref.entity_id == material_id or mat.native_key == str(material_id)), None)
        if found is None:
            raise ValidationError("The requested material is missing from the project and application library")
        deltas = []
        for entity_id in ids:
            if self._nodes[entity_id][1] != EntityKind.SURFACE:
                raise ValidationError("Material assignment requires acoustic surface groups")
            binding = self._bindings(entity_id).get("idmat")
            if binding is None:
                raise ValidationError("Surface has no material assignment property")
            text = _validated_text(binding.spec, found.native_key)
            before = binding.node.get(binding.attribute, "")
            if text != before:
                deltas.append((binding.node, binding.attribute, before, text))
        self._execute_deltas(f"Assign material to {len(ids)} surface{'s' if len(ids) != 1 else ''}", deltas)

    def configure_method(self, entity_id: str | EntityRef, values: dict[str, Any]) -> None:
        """One prevalidated calculation-configuration intention, with one Undo."""
        ids = self._editable_ids([entity_id])
        if self._nodes[ids[0]][1] != EntityKind.METHOD:
            raise ValidationError("Calculation settings require a method entity")
        bindings = self._bindings(ids[0]); deltas = []
        for key, value in values.items():
            from .native_edit import METHOD_KEYS,MESH_KEYS
            if key not in METHOD_KEYS+MESH_KEYS and not key.startswith("bands."):
                raise ValidationError("Unsupported method configuration property")
            binding = bindings.get(key)
            if binding is None: raise ValidationError("Missing native configuration property: " + key)
            spec = replace(binding.spec, read_only=False) if key == 'trans_epsilon' else binding.spec
            after = _validated_text(spec, value); before = binding.node.get(binding.attribute, "")
            if before != after: deltas.append((binding.node, binding.attribute, before, after))
        self._execute_deltas("Configure native calculation", deltas)

    def set_property(self, entity_ids: Iterable[str | EntityRef], property_key: str, value: Any) -> None:
        ids = self._editable_ids(entity_ids)
        if property_key in ("idmat", "material_id"):
            self.assign_material(ids, value)
            return
        deltas = []
        for entity_id in ids:
            bindings = self._bindings(entity_id)
            binding = bindings.get(property_key)
            if binding is None:
                # Unique leaf aliases allow extensions to address existing XML property keys.
                matches = [b for key, b in bindings.items() if key.rsplit(".", 1)[-1] == property_key]
                binding = matches[0] if len(matches) == 1 else None
            if binding is None:
                raise ValidationError(f"Property {property_key} is missing or ambiguous for {self.entity(entity_id).label}")
            text = _validated_text(binding.spec, value)
            before = binding.node.get(binding.attribute, "")
            if text != before:
                deltas.append((binding.node, binding.attribute, before, text))
            if self._nodes[entity_id][1] == EntityKind.POINT_RECEIVER and (
                    binding.spec.key.startswith("position.") or binding.spec.key.startswith("direction_dot.")):
                # Same geometric relation as E_Scene_Recepteursp_Recepteur::Modified.
                # Derived u/v/w participate in the same intention and undo delta.
                coordinates = {}
                for section in ("position", "direction_dot"):
                    coordinates[section] = []
                    for axis in "xyz":
                        item = bindings.get(f"{section}.{axis}")
                        if item is None or _value(item) is None:
                            raise ValidationError("Receiver orientation requires complete position and target coordinates")
                        coordinates[section].append(_number(text) if item is binding else _value(item))
                direction = [a - b for a, b in zip(coordinates["direction_dot"], coordinates["position"])]
                if not all(abs(component) < 0.0001 for component in direction):
                    length = math.sqrt(sum(component * component for component in direction))
                    for component, key in zip(direction, ("u", "v", "w")):
                        item = bindings.get(key)
                        if item is None:
                            raise ValidationError("Receiver has no derived direction property")
                        old = item.node.get(item.attribute, "")
                        after = repr(component / length)
                        if old != after:
                            deltas.append((item.node, item.attribute, old, after))
        self._execute_deltas(f"Set {property_key} on {len(ids)} object{'s' if len(ids) != 1 else ''}", deltas)

    def member(self, name: str) -> bytes:
        """Original immutable archive bytes; current serialization is archive_members()."""
        return self._members[self.resolve_member(name)]

    def resolve_member(self, name: str) -> str:
        normalized = _member_name(name.replace("\\", "/"))
        if normalized in self._members:
            return normalized
        candidate = self.base_prefix + normalized
        if candidate in self._members:
            return candidate
        raise KeyError(name)

    def working_member(self, name: str) -> bytes:
        normalized=_member_name(name.replace("\\", "/"))
        for candidate in (normalized,self.base_prefix+normalized):
            if candidate in self._extension_assets:return self._extension_assets[candidate]
            if candidate in self._members:return self._members[candidate]
        raise KeyError(name)

    def original_project_xml(self) -> bytes:
        return self._original_xml

    def project_xml(self) -> bytes:
        if self.read_only:
            return self._original_xml
        return _serialize_with_namespaces(self.root, self._namespace_declarations)

    def archive_members(self) -> dict[str, bytes]:
        members = self._members.copy()
        members.update(self._extension_assets)
        members.pop(self.base_prefix + "workbench/recovery.json", None)
        members[self.project_xml_member] = self.project_xml()
        if not self.read_only:
            if self._library_bytes is not None:
                members[self.base_prefix + "workbench/application-library.xml"] = self._library_bytes
                members.update(self._library_assets)
            members[self.base_prefix + "workbench/migration-report.json"] = (
                json.dumps(self.migration_report, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        return members

    def geometry(self) -> Geometry:
        if self._geometry is None:
            model_name = "sceneMesh.bin"
            for node in self.root.iter():
                if node.get("name") == "urlmodel":
                    model_name = node.get("textValue", node.get("value", model_name))
                    break
            try:
                geometry = read_scene_mesh(self.working_member(model_name))
            except KeyError as exc:
                raise ValidationError(f"Missing scene geometry asset: {model_name}") from exc
            groups, issues = {}, list(geometry.issues)
            for entity_id, (node, kind, _) in self._nodes.items():
                if kind != EntityKind.SURFACE:
                    continue
                filename = node.get("facesFile")
                if filename is None:
                    issues.append(f"Surface {node.get('name', entity_id)} has no face-group asset")
                    continue
                try:
                    groups[entity_id] = read_face_group(self.working_member(filename))
                except (KeyError, ValidationError) as exc:
                    issues.append(f"Cannot read surface {node.get('name', entity_id)}: {exc}")
            from dataclasses import replace
            self._geometry = associate_face_groups(replace(geometry, issues=tuple(issues)), groups)
        return self._geometry

    def _check_destination(self, path: Path) -> None:
        if self.read_only:
            raise ValidationError(self.read_only_reason + "; saving and recovery writes are disabled")
        for original in self._protected_paths:
            same = path.resolve() == original
            if path.exists() and original.exists():
                same = same or os.path.samefile(path, original)
            if same:
                raise ValidationError("The imported original is protected; choose an upgraded copy destination")

    def _write_archive(self, path: Path, *, recovery: bool = False) -> None:
        self._check_destination(path)
        members = self.archive_members()
        if path.suffix.lower()=='.isimpa':
            if recovery:
                members[self.base_prefix+"workbench/recovery.json"]=json.dumps({'schema_version':SCHEMA_VERSION,'source':str(self.source_path),'project_id':self.project_id,'unsaved_changes':self.dirty}).encode()
            from .project_format import write
            write(path,members,self.project_xml_member,self.project_id,self.scenario_id,self.title,self._original_imports,self._container_opaque,self._container_manifest_extra,self._container_member_extra)
            return
        if recovery:
            members[self.base_prefix + "workbench/recovery.json"] = json.dumps({
                "schema_version": SCHEMA_VERSION,
                "source": str(self.source_path),
                "project_id": self.project_id,
                "unsaved_changes": self.dirty,
            }, indent=2).encode("utf-8")
        descriptor, staging_name = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=path.parent)
        os.close(descriptor)
        staging = Path(staging_name)
        try:
            with zipfile.ZipFile(staging, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
                for name, data in members.items():
                    info = self._infos.get(name)
                    archive.writestr(info if info is not None else name, data)
            with staging.open("r+b") as stream:
                os.fsync(stream.fileno())
            with zipfile.ZipFile(staging) as archive:
                if archive.testzip() is not None or set(archive.namelist()) != set(members):
                    raise OSError("Saved archive failed integrity verification")
                for name, expected in members.items():
                    if archive.read(name) != expected:
                        raise OSError(f"Saved archive member changed: {name}")
                _parse_xml(archive.read(self.project_xml_member))
            os.replace(staging, path)
            # Persist rename on file systems that support syncing a directory.
            try:
                directory = os.open(path.parent, os.O_RDONLY)
                try:
                    os.fsync(directory)
                finally:
                    os.close(directory)
            except OSError:
                pass
        finally:
            staging.unlink(missing_ok=True)

    def save_copy(self, path: str | Path) -> Path:
        destination = Path(path).expanduser().absolute()
        self._write_archive(destination)
        self.saved_path = destination
        self._recovered = False
        self.commands.mark_clean()
        return destination

    def write_recovery(self, path: str | Path) -> Path:
        destination = Path(path).expanduser().absolute()
        self._write_archive(destination, recovery=True)
        return destination
