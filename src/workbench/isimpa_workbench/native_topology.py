"""Read-only triangle diagnostics with selectable original surface identities."""
from collections import defaultdict


def diagnostics(geometry):
    supports = defaultdict(list)
    degenerate = defaultdict(int)
    for face in geometry.faces:
        points = [geometry.vertices[index] for index in face.vertices]
        a, b, c = points
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        normal = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
        if not any(normal):
            degenerate[face.entity_id] += 1
        # Exact support is independent of indices/winding. Near faces are not
        # welded, deleted or treated as identical by this diagnostic.
        supports[tuple(sorted(points))].append(face.entity_id)
    coincident = defaultdict(int)
    for owners in supports.values():
        if len(owners) > 1:
            for owner in set(owners):
                coincident[owner] += len(owners) - 1
    result = []
    for entity, count in sorted(degenerate.items(), key=lambda item: str(item[0])):
        if entity:
            result.append((entity, f'{count} zero-area triangle(s); review their corner coordinates.'))
    for entity, count in sorted(coincident.items(), key=lambda item: str(item[0])):
        if entity:
            result.append((entity, f'{count} coincident triangle support(s); review duplicate or opposing faces. Geometry has not been repaired or removed.'))
    return result
