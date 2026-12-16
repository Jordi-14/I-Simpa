"""Constrained planar operations with coverage checks and no automatic repair.

GEOS handles holes and intersections. Invalid rings are rejected, never silently
buffered into a different acoustic boundary. Original 3D coordinates set the
plane; GEOS only operates in its orthonormal local frame.
"""
import math
import sys
from pathlib import Path
from .contracts import ValidationError
from .mapping_polygon import basis, local, world


def geometry_library():
    try:
        import shapely
    except ImportError:
        # Source-checkout builds install into the workspace, never user Python.
        directory = Path(__file__).resolve().parents[3] / 'build/native-python-deps'
        if directory.is_dir() and str(directory) not in sys.path:
            sys.path.insert(0, str(directory))
        try:
            import shapely
        except ImportError as exc:
            raise ValidationError('Install the workbench geometry dependency (Shapely 2.1.2) before using polygon holes or partial rebindings') from exc
    return shapely


def polygon(points, holes=(), frame=None):
    s = geometry_library()
    frame = frame or basis(points)
    from .mapping_polygon import dot, sub, cross
    normal = cross(frame[1], frame[2])
    for ring in [points, *holes]:
        if len(ring) < 3 or any(len(p) != 3 or any(not math.isfinite(v) for v in p) for p in ring):
            raise ValidationError('Each polygon ring requires at least three finite XYZ points')
        if any(abs(dot(normal, sub(p, frame[0]))) > 1e-5 for p in ring):
            raise ValidationError('Every polygon ring must lie in the same plane')
    result = s.Polygon([local(p, frame) for p in points], [[local(p, frame) for p in ring] for ring in holes])
    if not result.is_valid or result.area <= 1e-10:
        raise ValidationError('Polygon rings intersect, touch, lie outside the boundary, or have zero area')
    return result, frame


def triangles(shape, frame):
    s = geometry_library()
    result = []
    for part in s.get_parts(shape):
        if part.geom_type != 'Polygon' or part.area <= 1e-10:
            continue
        for triangle in s.get_parts(s.constrained_delaunay_triangles(part)):
            if not part.covers(triangle):
                raise ValidationError('Constrained triangulation crossed a polygon boundary')
            result.append(tuple(world(q, frame) for q in list(triangle.exterior.coords)[:3]))
    area = sum(s.Polygon([local(p, frame) for p in t]).area for t in result)
    if abs(area - shape.area) > max(1e-8, shape.area * 1e-8):
        raise ValidationError('Constrained triangles do not preserve polygon area')
    return result


def triangulate(points, holes=()):
    shape, frame = polygon(points, holes)
    return triangles(shape, frame)


def clip(native_triangles, points, holes=()):
    domain, frame = polygon(points, holes)
    s = geometry_library()
    result = []
    for index, triangle in enumerate(native_triangles):
        subject = s.Polygon([local(p, frame) for p in triangle])
        if not subject.is_valid or subject.area <= 1e-12:
            continue
        result.extend((index, t) for t in triangles(subject.intersection(domain), frame))
    return result
