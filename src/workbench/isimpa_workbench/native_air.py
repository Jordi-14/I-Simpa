"""Read-only closed-boundary classification shared by room data and preparation.

A closed nested shell is a solid obstacle by default. An explicit air override
represents a separately enclosed room/cavity. Both retain their acoustic faces.
No volume marker, face name or size is used to invent an air region.
"""
from collections import defaultdict
import hashlib
import json
import math

from .contracts import ValidationError


def shell_triangles(geometry, shell):
    return [[geometry.vertices[j] for j in geometry.faces[i].vertices]
            for i in sorted(shell['shellFaces'])]


def _inside(point, shell):
    from .native_regions import contains
    if not all(a-1e-8 <= point[k] <= b+1e-8 for k, (a, b) in enumerate(shell['bounds'])):
        return False
    if len(shell['triangles']) < 128:
        return contains(point, shell['triangles'])
    # The same ray/edge tolerances as native_regions.contains, with cached
    # triangle terms. Do not repeat Python triangle traversal for every source
    # and every corner of every nested obstacle in a large CAD model.
    import numpy as np
    terms = shell.get('_rayTerms')
    if terms is None:
        triangles = np.asarray(shell['triangles'], dtype=np.float64)
        origin = triangles[:,0]
        e1, e2 = triangles[:,1]-origin, triangles[:,2]-origin
        direction = np.array([1.,.371390676,.217341])
        h = np.cross(direction,e2)
        determinant = np.einsum('ij,ij->i',e1,h)
        mask = np.abs(determinant) >= 1e-10
        terms = shell['_rayTerms'] = (origin[mask],e1[mask],e2[mask],h[mask],determinant[mask],direction)
    origin,e1,e2,h,determinant,direction = terms
    q = np.asarray(point)-origin
    u = np.einsum('ij,ij->i',q,h)/determinant
    product = np.cross(q,e1)
    v = product@direction/determinant
    t = np.einsum('ij,ij->i',e2,product)/determinant
    candidates = t[(u >= -1e-8)&(u <= 1+1e-8)&(v >= -1e-8)&(u+v <= 1+1e-8)&(t > 1e-8)]
    hits = []
    for value in candidates:
        if not any(abs(value-old) < 1e-7 for old in hits):
            hits.append(value)
    return len(hits)%2 == 1


def classify(doc, geometry=None):
    from .native_surface_state import active_geometry
    from .native_workspace import retained
    from .native_room import area
    g = geometry if geometry is not None else active_geometry(doc)
    roles = retained(doc, 'boundary-roles', {})
    key = (g.vertices, g.faces, json.dumps(roles, sort_keys=True))
    cache = getattr(doc, '_air_classification_cache', None)
    if cache and cache[0] == key:
        return g, cache[1]
    coordinates = [tuple(round(x, 6) for x in p) for p in g.vertices]
    edges = defaultdict(list)
    face_edges = defaultdict(list)
    adjacent = defaultdict(set)
    for i, face in enumerate(g.faces):
        points = [coordinates[j] for j in face.vertices]
        for a, b in zip(points, points[1:]+points[:1]):
            edge = tuple(sorted((a,b)))
            edges[edge].append((i, 1 if a < b else -1))
            face_edges[i].append(edge)
    for owners in edges.values():
        for i, _ in owners:
            adjacent[i].update(j for j, _ in owners if i != j)
    remaining = set(range(len(g.faces)))
    shells = []
    while remaining:
        todo = [min(remaining)]
        component = set()
        while todo:
            i = todo.pop()
            if i not in remaining:
                continue
            remaining.remove(i)
            component.add(i)
            todo.extend(adjacent[i] & remaining)
        boundary = {edge: edges[edge] for i in component for edge in face_edges[i]}
        if not boundary or any(len(owners) != 2 for owners in boundary.values()):
            continue
        # Reconstruct a coherent winding for volume integration only. The live
        # normals remain untouched and inconsistent originals are reported.
        links = defaultdict(list)
        for owners in boundary.values():
            (a, da), (b, db) = owners
            links[a].append((b, -da*db))
            links[b].append((a, -da*db))
        sign = {min(component): 1}
        todo = [min(component)]
        consistent = True
        while todo:
            a = todo.pop()
            for b, relation in links[a]:
                expected = sign[a]*relation
                if b in sign:
                    consistent &= sign[b] == expected
                else:
                    sign[b] = expected
                    todo.append(b)
        if not consistent:
            continue
        triangles = [[g.vertices[j] for j in g.faces[i].vertices] for i in sorted(component)]
        origin = triangles[0][0]
        volume = 0.
        for i in component:
            a, b, c = [[g.vertices[j][k]-origin[k] for k in range(3)] for j in g.faces[i].vertices]
            volume += sign[i]*sum(a[k]*(b[(k+1)%3]*c[(k+2)%3]-b[(k+2)%3]*c[(k+1)%3]) for k in range(3))/6
        if abs(volume) < 1e-8:
            continue
        floor_area = 0.
        for i in component:
            a, b, c = [g.vertices[j] for j in g.faces[i].vertices]
            projected = ((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
            if projected*sign[i]*(1 if volume > 0 else -1) < -1e-8:
                floor_area += abs(projected)
        shells.append({'shellFaces': component, 'triangles': triangles, 'floorArea': floor_area,
                       'shellVolume': abs(volume), 'shellArea': sum(area(t) for t in triangles),
                       'bounds': [(min(p[k] for t in triangles for p in t), max(p[k] for t in triangles for p in t)) for k in range(3)],
                       'inconsistentFaces': {i for i in component if sign[i] < 0},
                       'parent': None, 'children': []})
    grouped = defaultdict(list)
    for shell in shells:
        owners = tuple(sorted({g.faces[i].entity_id for i in shell['shellFaces']}))
        grouped[owners].append(shell)
    for owners, group in grouped.items():
        for shell in group:
            support = owners if len(group) == 1 else (owners, sorted(tuple(sorted(coordinates[j] for j in g.faces[i].vertices)) for i in shell['shellFaces']))
            shell['id'] = 'space-'+hashlib.sha256(json.dumps(support).encode()).hexdigest()[:24]
    for shell in shells:
        vertices = set(p for t in shell['triangles'] for p in t)
        candidates = [other for other in shells if other['shellVolume'] > shell['shellVolume']+1e-8
                      and all(other['bounds'][k][0]+1e-7 < shell['bounds'][k][0] and shell['bounds'][k][1] < other['bounds'][k][1]-1e-7 for k in range(3))
                      and all(_inside(p, other) for p in vertices)]
        parent = min(candidates, key=lambda p: p['shellVolume'], default=None)
        if parent:
            shell['parent'] = parent['id']
            parent['children'].append(shell['id'])
    lookup = {s['id']: s for s in shells}
    # Disabling an enclosing wall must not turn its surviving closed reflector
    # into a new room. Keep automatic solid roles from the retained full scene.
    full = doc.geometry()
    reference_roles = {s['id']:s['role'] for s in classify(doc,full)[1]} if g.faces != full.faces else {}
    for shell in sorted(shells, key=lambda s: -s['shellVolume']):
        parent = lookup.get(shell['parent'])
        shell['depth'] = parent['depth']+1 if parent else 0
        shell['override'] = roles.get(shell['id'], 'auto')
        shell['role'] = shell['override'] if shell['override'] != 'auto' else ('solid' if (parent and parent['role'] == 'air') or (not parent and reference_roles.get(shell['id']) == 'solid') else 'air')
        shell['volume'] = shell['shellVolume']-sum(lookup[c]['shellVolume'] for c in shell['children'])
    doc._air_classification_cache = (key, shells)
    return g, shells


def air_spaces(doc, geometry=None):
    from .native_workspace import retained
    g, shells = classify(doc, geometry)
    lookup = {s['id']: s for s in shells}
    names = retained(doc, 'space-names', {})
    parts = []
    for shell in shells:
        if shell['role'] != 'air':
            continue
        faces = shell['shellFaces'] | set().union(*(lookup[c]['shellFaces'] for c in shell['children']))
        parts.append({**shell, 'faces': faces, 'area': shell['shellArea']+sum(lookup[c]['shellArea'] for c in shell['children']),
                      'excluded': [lookup[c] for c in shell['children']],
                      'name': names.get(shell['id'], 'Space '+str(len(parts)+1))})
    return g, parts


def point_space(point, parts):
    return next((part for part in parts if _inside(point, part)
                 and not any(_inside(point, child) for child in part['excluded'])), None)


def solid_seeds(doc):
    """Find one point in each solid cell for TetGen's existing hole mechanism."""
    from .native_regions import cross, sub
    _, shells = classify(doc)
    lookup = {s['id']: s for s in shells}
    points = []
    for shell in shells:
        if shell['role'] != 'solid':
            continue
        span = max(b-a for a, b in shell['bounds'])
        found = None
        for a, b, c in shell['triangles']:
            n = cross(sub(b, a), sub(c, a))
            length = math.sqrt(sum(x*x for x in n))
            if length < 1e-12:
                continue
            centre = [(a[k]+b[k]+c[k])/3 for k in range(3)]
            for offset in (max(1e-7, span*1e-6), max(1e-6, span*1e-4)):
                for side in (-1, 1):
                    p = [centre[k]+side*offset*n[k]/length for k in range(3)]
                    if _inside(p, shell) and not any(_inside(p, lookup[x]) for x in shell['children']):
                        found = p
                        break
                if found is not None:
                    break
            if found is not None:
                break
        if found is None:
            raise ValidationError('Cannot locate the interior of a solid boundary. Review its shape and boundary role before meshing.')
        points.append(found)
    return points


def set_role(doc, identity, role):
    from .native_workspace import retained, store
    if role not in ('auto', 'air', 'solid'):
        raise ValidationError('Choose automatic, enclosed air or solid obstacle')
    if identity not in {s['id'] for s in classify(doc)[1]} and not (role == 'auto' and identity in retained(doc, 'boundary-roles', {})):
        raise ValidationError('This closed boundary no longer exists; check the current model')
    roles = dict(retained(doc, 'boundary-roles', {}))
    if role == 'auto':
        roles.pop(identity, None)
    else:
        roles[identity] = role
    store(doc, 'boundary-roles', roles, 'Set closed-boundary role')


def preparation_metadata(doc):
    g, shells = classify(doc)
    from .native_workspace import retained
    stale = set(retained(doc, 'boundary-roles', {}))-{s['id'] for s in shells}
    if stale:
        raise ValidationError('A reviewed air/solid boundary no longer exists. Open Check model and review its retired boundary role before preparing a new mesh.')
    return [{'id': s['id'], 'role': s['role'], 'override': s['override'],
             'shellVolumeM3': s['shellVolume'], 'cellVolumeM3': s['volume'], 'parentId': s['parent']}
            for s in shells]
