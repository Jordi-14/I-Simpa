"""Strict readers for the existing sceneMesh.bin and face-group files.

Coordinates are the original model X/Y/Z in metres, as written by
formatBIN::CformatBIN::ExportBIN. The legacy wx renderer rotates these to
(x, z, -y); that display transformation must not enter scientific exports.
The binary structs use little-endian 32-bit fields and C alignment. Face group
headers historically used unsigned long: both Windows (4) and LP64 (8) are read
only when the complete byte length agrees with the declared count.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
import struct
from typing import Mapping

from .contracts import ValidationError


@dataclass(frozen=True)
class GeometryFace:
    vertices: tuple[int, int, int]
    group_index: int
    face_index: int
    entity_id: str | None = None
    render_material: int = 0
    internal: bool = False


@dataclass(frozen=True)
class GeometryGroup:
    name: str
    index: int
    faces: tuple[int, ...]


@dataclass(frozen=True)
class Geometry:
    vertices: tuple[tuple[float, float, float], ...]
    faces: tuple[GeometryFace, ...]
    groups: tuple[GeometryGroup, ...]
    issues: tuple[str, ...] = ()

    @property
    def bounds(self) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        if not self.vertices:
            return ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
        return (tuple(min(v[a] for v in self.vertices) for a in range(3)),
                tuple(max(v[a] for v in self.vertices) for a in range(3)))


def _require(data: bytes, offset: int, size: int, label: str) -> None:
    if offset < 0 or size < 0 or offset + size > len(data):
        raise ValidationError(f"Truncated {label} in legacy geometry")


def read_scene_mesh(data: bytes) -> Geometry:
    """Read versions 1.0, 1.1 and 1.2 without modifying their raw bytes."""
    _require(data, 0, 8, "header")
    major, minor = struct.unpack_from("<II", data)
    if major != 1 or minor not in (0, 1, 2):
        raise ValidationError(f"Unsupported scene mesh version {major}.{minor}")
    offset, visited = 8, set()
    vertices: list[tuple[float, float, float]] = []
    faces: list[GeometryFace] = []
    groups: list[GeometryGroup] = []
    while offset:
        if offset in visited:
            raise ValidationError("Cycle in legacy geometry nodes")
        visited.add(offset)
        _require(data, offset, 12, "node")
        node_type, first_child, next_node = struct.unpack_from("<H2xII", data, offset)
        body = offset + 12
        end = next_node or len(data)
        if end < body or end > len(data):
            raise ValidationError("Invalid legacy geometry node boundary")
        if first_child and not body <= first_child < end:
            raise ValidationError("Invalid legacy geometry child pointer")
        if node_type == 0:
            if vertices:
                raise ValidationError("Duplicate vertex block in legacy geometry")
            _require(data, body, 4, "vertex count")
            count, = struct.unpack_from("<I", data, body)
            if body + 4 + count * 12 > end:
                raise ValidationError("Invalid vertex count in legacy geometry")
            vertices = list(struct.iter_unpack("<fff", data[body + 4:body + 4 + count * 12]))
            if any(not math.isfinite(value) for vertex in vertices for value in vertex):
                raise ValidationError("Non-finite vertex in legacy geometry")
        elif node_type == 1:
            _require(data, body, 260, "group")
            name_bytes, count = struct.unpack_from("<255sxI", data, body)
            face_size = 20 if minor == 0 else 32
            if body + 260 + count * face_size > end:
                raise ValidationError("Invalid face count in legacy geometry")
            group_index = len(groups)
            group_faces = []
            for local_index in range(count):
                start = body + 260 + local_index * face_size
                a, b, c, material = struct.unpack_from("<IIIH", data, start)
                internal = bool(data[start + 17]) if minor == 2 else False
                group_faces.append(len(faces))
                faces.append(GeometryFace((a, b, c), group_index, local_index,
                                          render_material=material, internal=internal))
            name = name_bytes.split(b"\0", 1)[0].decode("utf-8", errors="replace")
            groups.append(GeometryGroup(name, group_index, tuple(group_faces)))
        elif node_type == 4:
            _require(data, body, 4, "texture count")
            count, = struct.unpack_from("<I", data, body)
            if body + 4 + count * 8 > end:
                raise ValidationError("Invalid texture count in legacy geometry")
        elif node_type not in (2, 3):
            raise ValidationError(f"Unknown legacy geometry node type {node_type}")
        if next_node and next_node <= offset:
            raise ValidationError("Backward legacy geometry node pointer")
        offset = next_node
    if any(i >= len(vertices) for face in faces for i in face.vertices):
        raise ValidationError("Legacy face refers to a nonexistent vertex")
    return Geometry(tuple(vertices), tuple(faces), tuple(groups))


def read_face_group(data: bytes) -> tuple[tuple[int, int], ...]:
    """Return (geometry group index, local face index), never display names."""
    matches = []
    for width, fmt in ((4, "<I"), (8, "<Q")):
        if len(data) >= width:
            count, = struct.unpack_from(fmt, data)
            if width + count * 8 == len(data):
                matches.append((width, count))
    if len(matches) != 1:
        raise ValidationError("Invalid legacy face-group count or byte length")
    width, _ = matches[0]
    pairs = tuple(struct.iter_unpack("<ii", data[width:]))
    if any(group < 0 or face < 0 for group, face in pairs):
        raise ValidationError("Negative legacy face-group index")
    if len(set(pairs)) != len(pairs):
        raise ValidationError("Duplicate face in legacy face-group file")
    return pairs


def associate_face_groups(geometry: Geometry,
                          groups: Mapping[str, tuple[tuple[int, int], ...]]) -> Geometry:
    """Attach only unambiguous acoustic ownership; overlaps remain unassigned."""
    by_local = {(f.group_index, f.face_index): index for index, f in enumerate(geometry.faces)}
    owners: dict[int, list[str]] = {}
    issues = list(geometry.issues)
    for entity_id, members in groups.items():
        for pair in members:
            index = by_local.get(pair)
            if index is None:
                issues.append(f"Surface {entity_id} refers to missing triangle {pair}")
            else:
                owners.setdefault(index, []).append(entity_id)
    projected = []
    for index, face in enumerate(geometry.faces):
        ownership = owners.get(index, [])
        entity_id = ownership[0] if len(ownership) == 1 else None
        if len(ownership) > 1:
            issues.append(f"Triangle ({face.group_index}, {face.face_index}) has ambiguous acoustic ownership")
        projected.append(replace(face, entity_id=entity_id))
    return replace(geometry, faces=tuple(projected), issues=tuple(issues))
