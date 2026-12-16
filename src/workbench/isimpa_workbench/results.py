"""Bounded legacy result readers and one catalog for every analysis view.

Binary layouts are preserved from lib_interface/input_output/{gabe,
exportRecepteurSurf}. Parsing does not launch calculations or infer missing
provenance. Exact export always writes the underlying samples.
"""
from __future__ import annotations

import csv
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import shutil
import struct
import tempfile
from typing import Mapping, TYPE_CHECKING
import xml.etree.ElementTree as ET

from .contracts import Quantity, ResultColumn, ResultDataset, ValidationError

if TYPE_CHECKING:
    from .model import ProjectDocument


def file_hash(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dataset_identity(path: Path | str, run_id: str) -> str:
    return hashlib.sha256((run_id + "\0" + str(Path(path).resolve())).encode()).hexdigest()


def _decode(raw: bytes) -> str:
    raw = raw.split(b"\0", 1)[0]
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


def _quantity(label: str, domain: str = "unknown") -> Quantity:
    """Recognize explicit native labels, keeping everything else unknown."""
    normalized = label.replace("\r", " ").replace("\n", " ").strip()
    low = normalized.casefold()
    unit, reference = "unknown", None
    weighting = "unknown"
    if "db spl" in low:
        unit, reference = "dB SPL", "20 µPa"
    elif "db(a)" in low:
        unit, weighting = "dB(A)", "A"
    elif "db" in low:
        unit = "dB"
    elif low.endswith((" m²", " m2")):
        unit = "m²"
    elif low.endswith(" s"):
        unit = "s"
    elif low.endswith(" hz"):
        unit = "Hz"
    key = hashlib.sha256(normalized.encode()).hexdigest()[:16]
    return Quantity(key, normalized, unit, reference, weighting=weighting,
                    receiver_domain=domain)


def read_gabe(path: Path | str, run_id: str = "historical", *,
              receiver_id: str | None = None,
              position: tuple[float, float, float] | None = None,
              quantity_overrides: Mapping[str, Quantity] | None = None) -> ResultDataset:
    path = Path(path)
    data = path.read_bytes()
    if len(data) < 20:
        raise ValidationError("Truncated GABE file header")
    version, header, column_header, count, _ = struct.unpack_from("<iiiiB", data)
    if version != 2 or header not in (0, 20) or column_header not in (0, 280):
        raise ValidationError(f"Unsupported GABE layout/version {version}")
    if count < 0 or count > (len(data) - 20) // 280:
        raise ValidationError("Invalid GABE column count")
    offset, unavailable = 20, False
    columns = []
    for _ in range(count):
        if offset + 280 > len(data):
            raise ValidationError("Truncated GABE column header")
        kind, rows, size, extra = struct.unpack_from("<H2xiqq", data, offset)
        label = _decode(data[offset + 24:offset + 279])
        offset += 280
        if min(rows, size, extra) < 0 or extra > len(data) - offset:
            raise ValidationError("Invalid GABE column size")
        start, end = offset + extra, offset + extra + size
        if end > len(data):
            raise ValidationError("Truncated GABE column payload")
        raw = data[start:end]
        if kind in (50, 51):
            if size != rows * 4:
                raise ValidationError("Inconsistent GABE numeric row count")
            values = struct.unpack("<" + str(rows) + ("f" if kind == 50 else "i"), raw)
            values = tuple(value if not isinstance(value, float) or math.isfinite(value)
                           else None for value in values)
            unavailable |= None in values
            domain = "point" if receiver_id is not None else "unknown"
            quantity = (quantity_overrides or {}).get(label, _quantity(label, domain))
        elif kind == 52:
            if size != rows * 50:
                raise ValidationError("Inconsistent GABE text row count")
            values = tuple(_decode(raw[i * 50:(i + 1) * 50]) for i in range(rows))
            quantity = None
        else:
            raise ValidationError(f"Unsupported GABE column type {kind}; raw file is preserved")
        axis = "row" if kind == 52 and not columns else None
        if not columns and label.strip().casefold() in ("time", "time (s)", "temps", "temps (s)", "t (s)"):
            axis = "time"
        columns.append(ResultColumn(label, values, quantity, axis))
        offset = end
    if offset != len(data):
        raise ValidationError("Unaccounted trailing bytes in GABE output")
    identity = dataset_identity(path, run_id)
    return ResultDataset(identity, run_id, path, tuple(columns),
                         hashlib.sha256(data).hexdigest(), receiver_id=receiver_id,
                         position=position,
                         validity="contains unavailable values" if unavailable else "valid")


def export_csv(dataset: ResultDataset, destination: Path | str) -> Path:
    """Export native samples with lossless float text and a semantic sidecar."""
    destination = Path(destination)
    if not dataset.path.is_file() or file_hash(dataset.path) != dataset.integrity_sha256:
        raise ValidationError("The numerical source changed or disappeared after loading; reload and review before export")
    sidecar = destination.with_suffix(destination.suffix + ".metadata.json")
    for target in (destination, sidecar):
        same = target.resolve() == dataset.path.resolve()
        if target.exists() and dataset.path.exists():
            same = same or os.path.samefile(target, dataset.path)
        if same:
            raise ValidationError("An exact export cannot replace its raw numerical evidence")
    if not destination.parent.is_dir():
        raise ValidationError("Export destination directory does not exist")
    rows = max((len(column.values) for column in dataset.columns), default=0)
    fd, temporary = tempfile.mkstemp(prefix=".isimpa-export-", dir=destination.parent)
    metadata_temporary: Path | None = None
    backups: dict[Path, Path | None] = {}
    csv_committed = False
    cleanup_backups = True
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(column.label for column in dataset.columns)
            for index in range(rows):
                writer.writerow(column.values[index] if index < len(column.values) and
                                column.values[index] is not None else ""
                                for column in dataset.columns)
            stream.flush()
            os.fsync(stream.fileno())
        metadata = {
            "schema": 1, "run_id": dataset.run_id, "dataset_id": dataset.dataset_id,
            "csv_sha256": file_hash(Path(temporary)),
            "source_sha256": dataset.integrity_sha256, "provenance": dataset.provenance,
            "receiver_id": dataset.receiver_id, "position_m": dataset.position,
            "validity": dataset.validity, "interpolation": "none",
            "missing_value_representation": "empty field",
            "columns": [{"label": col.label,
                         "axis": col.axis,
                         "quantity": asdict(col.quantity) if col.quantity else None,
                         "unavailable_rows": [i for i, v in enumerate(col.values) if v is None]}
                        for col in dataset.columns],
        }
        metadata_fd, metadata_name = tempfile.mkstemp(prefix=".isimpa-metadata-", dir=destination.parent)
        metadata_temporary = Path(metadata_name)
        with os.fdopen(metadata_fd, "w", encoding="utf-8") as stream:
            stream.write(json.dumps(metadata, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        for target in (destination, sidecar):
            if target.exists():
                backup_fd, backup_name = tempfile.mkstemp(prefix=".isimpa-export-backup-", dir=destination.parent)
                os.close(backup_fd)
                backup = Path(backup_name)
                shutil.copyfile(target, backup)
                backups[target] = backup
            else:
                backups[target] = None
        # A CSV replacement failure leaves both previous files intact. A power
        # interruption between the two renames is detected by the CSV checksum;
        # an unmatched sidecar must never be treated as that CSV's provenance.
        os.replace(temporary, destination)
        csv_committed = True
        os.replace(metadata_temporary, sidecar)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        if metadata_temporary is not None:
            metadata_temporary.unlink(missing_ok=True)
        if csv_committed:
            cleanup_backups = False
            for target, backup in backups.items():
                if backup is None:
                    target.unlink(missing_ok=True)
                else:
                    os.replace(backup, target)
            cleanup_backups = True
        raise
    finally:
        if cleanup_backups:
            for backup in backups.values():
                if backup is not None:
                    backup.unlink(missing_ok=True)
    return destination


def validate_csv_export(destination: Path | str) -> dict:
    destination = Path(destination)
    try:
        metadata = json.loads(destination.with_suffix(destination.suffix + ".metadata.json").read_text(encoding="utf-8"))
        if metadata.get("csv_sha256") != file_hash(destination):
            raise ValidationError("CSV and semantics sidecar do not match; export may have been interrupted or modified")
        return metadata
    except (OSError, ValueError) as exc:
        raise ValidationError(f"CSV export integrity is unavailable: {exc}") from exc


@dataclass(frozen=True)
class SurfaceFace:
    receiver_id: str
    receiver_name: str
    vertices: tuple[int, int, int]
    records: tuple[tuple[int, float | None], ...]


@dataclass(frozen=True)
class SurfaceDataset:
    path: Path
    run_id: str
    nodes: tuple[tuple[float, float, float], ...]
    faces: tuple[SurfaceFace, ...]
    time_step_s: float
    time_count: int
    record_type: int
    integrity_sha256: str


def read_csbin(path: Path | str, run_id: str = "historical") -> SurfaceDataset:
    """Read exact v3 samples; raw receiver energy is not relabeled as dB."""
    path = Path(path)
    data = path.read_bytes()
    if len(data) < 44:
        raise ValidationError("Truncated surface-receiver header")
    version, header, node_size, receiver_size, face_size, value_size, nodes, receivers, times, step, kind = \
        struct.unpack_from("<9ifi", data)
    if version != 3 or (header, node_size, receiver_size, face_size, value_size) != (44, 12, 264, 16, 8):
        raise ValidationError("Unsupported surface-receiver version or structure sizes")
    if min(nodes, receivers, times) < 0 or not math.isfinite(step) or step <= 0:
        raise ValidationError("Invalid surface-receiver dimensions")
    if nodes > (len(data) - header) // node_size:
        raise ValidationError("Truncated surface-receiver nodes")
    offset = header
    positions = []
    for _ in range(nodes):
        point = struct.unpack_from("<3f", data, offset)
        if not all(math.isfinite(v) for v in point):
            raise ValidationError("Invalid surface-receiver position")
        positions.append(point)
        offset += node_size
    faces = []
    for _ in range(receivers):
        if offset + receiver_size > len(data):
            raise ValidationError("Truncated surface-receiver definition")
        receiver_id, count = struct.unpack_from("<ii", data, offset)
        name = _decode(data[offset + 8:offset + 263])
        offset += receiver_size
        if count < 0 or count > (len(data) - offset) // face_size:
            raise ValidationError("Invalid surface-receiver face count")
        for _ in range(count):
            if offset + face_size > len(data):
                raise ValidationError("Truncated surface-receiver face")
            a, b, c, records = struct.unpack_from("<4i", data, offset)
            offset += face_size
            if any(i < 0 or i >= nodes for i in (a, b, c)) or records < 0 or records > (len(data) - offset) // value_size:
                raise ValidationError("Invalid surface-receiver face or records")
            samples = []
            for _ in range(records):
                index, value = struct.unpack_from("<H2xf", data, offset)
                offset += value_size
                if index >= times:
                    raise ValidationError("Surface-receiver time index outside declared axis")
                samples.append((index, value if math.isfinite(value) else None))
            faces.append(SurfaceFace(str(receiver_id), name, (a, b, c), tuple(samples)))
    if offset != len(data):
        raise ValidationError("Unaccounted trailing surface-receiver data")
    return SurfaceDataset(path, run_id, tuple(positions), tuple(faces), step, times,
                          kind, hashlib.sha256(data).hexdigest())


def validate_result_file(path: Path | str) -> None:
    """Process completion must be followed by actual expected-output parsing."""
    path = Path(path)
    if not path.is_file() or path.stat().st_size == 0:
        raise ValidationError(f"Expected output is missing or empty: {path.name}")
    if path.suffix.casefold() in (".gabe", ".recp", ".gap"):
        read_gabe(path)
    elif path.suffix.casefold() == ".csbin":
        read_csbin(path)


@dataclass(frozen=True)
class CatalogEntry:
    dataset_id: str
    run_id: str
    path: Path
    label: str
    run_label: str
    kind: str
    integrity: str
    sha256: str
    receiver_id: str | None = None
    position: tuple[float, float, float] | None = None
    provenance: str = "unknown"
    context_path: Path | None = None
    context_sha256: str | None = None
    evidence: tuple[tuple[Path, str], ...] = ()


class ResultCatalog:
    def __init__(self, root: Path | str) -> None:
        self.root = Path(root)
        self._entries: dict[str, CatalogEntry] = {}
        if self.root.is_dir():
            self.add_run(self.root)

    @property
    def entries(self) -> tuple[CatalogEntry, ...]:
        return tuple(self._entries.values())

    @classmethod
    def from_document(cls, document: ProjectDocument, cache_dir: Path | str) -> ResultCatalog:
        members = document.archive_members()
        historical = {name: value for name, value in members.items()
                      if "/report/" in name.replace("\\", "/") and not name.endswith("/")}
        digest = hashlib.sha256()
        for name, value in sorted(historical.items()):
            digest.update(name.encode())
            digest.update(hashlib.sha256(value).digest())
        root = Path(cache_dir) / digest.hexdigest()
        root.mkdir(parents=True, exist_ok=True)
        for name, value in historical.items():
            parts = PurePosixPath(name.replace("\\", "/"))
            if parts.is_absolute() or ".." in parts.parts:
                raise ValidationError("Unsafe historical-result archive path")
            target = root.joinpath(*parts.parts)
            if target.is_symlink() or not target.resolve().is_relative_to(root.resolve()):
                raise ValidationError("Historical-result path escapes cache")
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                target.write_bytes(value)
            elif not target.is_file():
                raise ValidationError("Historical-result cache path is not a regular file")
        catalog = cls(root)
        # Compare against source archive, not whatever was left in the cache.
        for key, entry in tuple(catalog._entries.items()):
            relative = entry.path.relative_to(root).as_posix()
            if relative not in historical:
                del catalog._entries[key]
                continue
            expected = hashlib.sha256(historical[relative]).hexdigest()
            config_relative = entry.context_path.relative_to(root).as_posix() if entry.context_path else None
            config_data = historical.get(config_relative) if config_relative else None
            context_hash = hashlib.sha256(config_data).hexdigest() if config_data is not None else None
            receiver_id, position = cls._receiver_context_bytes(config_data, entry.path.stem)
            catalog._entries[key] = replace(entry, sha256=expected,
                receiver_id=receiver_id, position=position, context_sha256=context_hash,
                integrity="verified" if entry.sha256 == expected and
                entry.context_sha256 == context_hash else "modified")
        return catalog

    def add_run(self, directory: Path | str, run_id: str | None = None) -> None:
        directory = Path(directory)
        for path in sorted(directory.rglob("*")):
            if path.is_symlink() or not path.is_file() or path.suffix.casefold() not in (".gabe", ".recp", ".gap", ".csbin"):
                continue
            config_dir = next((parent for parent in (path.parent, *path.parents)
                               if parent.is_relative_to(directory) and (parent / "config.xml").is_file()), directory)
            snapshot, output_records, evidence = self._run_evidence(config_dir)
            captured_run = snapshot.get("run_id")
            rid = run_id or captured_run or hashlib.sha256(str(config_dir.resolve()).encode()).hexdigest()[:24]
            identity = dataset_identity(path, rid)
            receiver_id, position = self._receiver_context(config_dir, path.stem)
            context_path = config_dir / "config.xml" if (config_dir / "config.xml").is_file() else None
            context_hash = file_hash(context_path) if context_path else None
            checksum = file_hash(path)
            provenance = "unknown"
            recorded_output = output_records.get(path.relative_to(config_dir).as_posix())
            if captured_run == rid and recorded_output is not None:
                captured_inputs = {record.get("relative_path"): record.get("sha256")
                                   for record in snapshot.get("artifacts", []) if isinstance(record, dict)}
                checksum = recorded_output
                context_hash = captured_inputs.get("config.xml")
                provenance = "captured"
            previous = self._entries.get(identity)
            if previous:
                checksum = previous.sha256
                receiver_id, position = previous.receiver_id, previous.position
                context_path, context_hash = previous.context_path, previous.context_sha256
                evidence, provenance = previous.evidence, previous.provenance
            integrity = "verified" if file_hash(path) == checksum else "modified"
            if context_path is not None and file_hash(context_path) != context_hash:
                integrity = "modified"
            self._entries[identity] = CatalogEntry(identity, rid, path, path.name,
                config_dir.name, "surface" if path.suffix.casefold() == ".csbin" else "table",
                integrity, checksum, receiver_id, position, provenance,
                context_path, context_hash, evidence)

    @staticmethod
    def _run_evidence(directory: Path) -> tuple[dict, dict[str, str], tuple[tuple[Path, str], ...]]:
        snapshot_path, outputs_path = directory / "snapshot.json", directory / "outputs.json"
        try:
            snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
            outputs = json.loads(outputs_path.read_text(encoding="utf-8"))
            if not isinstance(snapshot, dict) or not isinstance(outputs, dict) or \
                    snapshot.get("schema_version") != 1 or \
                    not isinstance(snapshot.get("run_id"), str) or \
                    snapshot.get("run_id") != outputs.get("run_id") or \
                    not isinstance(snapshot.get("artifacts"), list) or \
                    not isinstance(outputs.get("artifacts"), list):
                return {}, {}, ()
            records = {}
            for record in outputs["artifacts"]:
                if not isinstance(record, dict):
                    return {}, {}, ()
                name, checksum = record.get("relative_path"), record.get("sha256")
                if not isinstance(name, str) or not isinstance(checksum, str) or \
                        len(checksum) != 64 or any(c not in "0123456789abcdef" for c in checksum):
                    return {}, {}, ()
                records[name] = checksum
            evidence = ((snapshot_path, file_hash(snapshot_path)), (outputs_path, file_hash(outputs_path)))
            return snapshot, records, evidence
        except (OSError, ValueError, TypeError):
            return {}, {}, ()

    @staticmethod
    def _receiver_context(config_dir: Path, name: str) -> tuple[str | None, tuple[float, float, float] | None]:
        try:
            return ResultCatalog._receiver_context_bytes((config_dir / "config.xml").read_bytes(), name)
        except OSError:
            return None, None

    @staticmethod
    def _receiver_context_bytes(data: bytes | None, name: str) -> tuple[str | None, tuple[float, float, float] | None]:
        try:
            if data is None:
                return None, None
            root = ET.fromstring(data)
            matches = [node for node in root.findall("recepteursp/recepteur_ponctuel")
                       if node.get("name") == name]
            if len(matches) == 1:
                match = matches[0]
                position = tuple(float(match.attrib[axis]) for axis in "xyz")
                if all(math.isfinite(v) for v in position):
                    return match.get("id"), position
        except (OSError, ET.ParseError, ValueError, KeyError):
            pass
        return None, None

    def refresh(self) -> None:
        for key, entry in tuple(self._entries.items()):
            integrity = "unavailable" if not entry.path.is_file() else \
                "verified" if file_hash(entry.path) == entry.sha256 else "modified"
            if entry.context_path is not None and (not entry.context_path.is_file() or
                    file_hash(entry.context_path) != entry.context_sha256):
                integrity = "modified" if entry.context_path.is_file() else "unverifiable"
            if any(not path.is_file() or file_hash(path) != checksum for path, checksum in entry.evidence):
                integrity = "unverifiable"
            self._entries[key] = replace(entry, integrity=integrity)

    def load(self, dataset_id: str) -> ResultDataset:
        self.refresh()
        entry = self._entries[dataset_id]
        if entry.integrity == "unavailable":
            raise ValidationError("Result file is unavailable")
        if entry.kind != "table":
            raise ValidationError("Use read_csbin for exact surface-receiver samples")
        result = read_gabe(entry.path, entry.run_id, receiver_id=entry.receiver_id,
                           position=entry.position)
        return replace(result, dataset_id=entry.dataset_id, provenance=entry.provenance,
                       validity=entry.integrity if entry.integrity != "verified" else result.validity)


def comparison_issues(left: ResultDataset, right: ResultDataset,
                      correspondence: Mapping[str, str] | None = None) -> tuple[str, ...]:
    """Conservative prerequisites before any pointwise result differences."""
    issues = []
    if left.validity in ("modified", "unverifiable", "unavailable") or right.validity in ("modified", "unverifiable", "unavailable"):
        issues.append("A result file has changed since it was cataloged")
    if left.position is None or right.position is None:
        issues.append("Receiver positions are unknown")
    elif left.position != right.position:
        issues.append("Receiver positions differ")
    if not left.receiver_id or not right.receiver_id or not correspondence or \
            correspondence.get(left.receiver_id) != right.receiver_id:
        issues.append("Explicit receiver correspondence is required")
    if len(left.columns) != len(right.columns):
        issues.append("Result column counts differ")
    for lcol, rcol in zip(left.columns, right.columns):
        if len(lcol.values) != len(rcol.values):
            issues.append("Result axes have different lengths")
        axis = lcol.axis or rcol.axis
        legacy_axis = lcol.quantity and lcol.quantity.quantity_id in ("time", "frequency", "receiver")
        if axis or legacy_axis:
            if lcol.axis != rcol.axis:
                issues.append("Result axis roles differ")
            if lcol.values != rcol.values:
                issues.append("Frequency, temporal or spatial axis samples differ")
        if lcol.quantity is None or rcol.quantity is None:
            if lcol.values != rcol.values:
                issues.append("Frequency or row axes differ")
            continue
        lq, rq = lcol.quantity, rcol.quantity
        for key in ("quantity_id", "unit", "reference", "weighting", "bandwidth",
                    "source_basis", "receiver_domain", "temporal_convention",
                    "derivation", "aggregation"):
            lv, rv = getattr(lq, key), getattr(rq, key)
            if lv is None or rv is None or lv == "unknown" or rv == "unknown":
                issues.append(f"Unknown {key.replace('_', ' ')} for {lcol.label}")
            elif lv != rv:
                issues.append(f"Incompatible {key.replace('_', ' ')} for {lcol.label}")
    return tuple(dict.fromkeys(issues))
