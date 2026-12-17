"""Reversible boundary activation, distinct from viewport visibility."""
from dataclasses import replace
from .contracts import EntityKind, ValidationError
from .model import NS
WB = '{' + NS + '}'


def active_geometry(doc, disabled=()):
    geometry = doc.geometry()
    excluded = set(disabled) | {e.ref.entity_id for e in doc.entities(EntityKind.SURFACE) if doc.node_for(e.ref.entity_id).get(WB+'surface_enabled') == '0'}
    return replace(geometry, faces=tuple(f for f in geometry.faces if f.entity_id not in excluded))


def set_enabled(doc, ids, enabled, confirm_open=False):
    if not ids or any(doc.entity(eid).ref.kind != EntityKind.SURFACE for eid in ids):
        raise ValidationError('Select acoustic surfaces')
    if not enabled:
        from .native_room import spaces
        before = spaces(doc)[1]
        after = spaces(doc, active_geometry(doc, ids))[1]
        if sum(p['volume'] for p in after) < sum(p['volume'] for p in before) - 1e-5 and not confirm_open:
            raise ValidationError('Disabling this boundary opens an enclosed air volume. Confirm the open volume to apply; calculation requires the active enclosure to be closed again.')
    key = WB+'surface_enabled'
    doc._execute_deltas('Enable acoustic surfaces' if enabled else 'Disable acoustic surfaces', [(doc.node_for(eid), key, doc.node_for(eid).get(key), '1' if enabled else '0') for eid in ids])


def validate_physical_enclosure(doc):
    """Require every physical room shell to be closed before tetrahedral work.

    Use the same rule as the Model/Room overview, without adding fitting or
    acoustic-volume constraints: those regions cannot close an opened room.
    No source is required for standalone meshing, and source scope cannot hide
    a different opened room.
    """
    from .native_air import preparation_metadata
    preparation_metadata(doc)
    from .native_project_overview import physical_enclosure
    geometry, enclosed, status, issue_ids = physical_enclosure(doc)
    if status != 'closed':
        names = [doc.entity(eid).label for eid in sorted(issue_ids) if eid]
        detail = (' Review open boundary surfaces: ' + ', '.join(names[:5]) + '.') if names else ''
        raise ValidationError('Close the active physical enclosure before calculating or generating a tetrahedral mesh.'
                              + detail + ' Fitting regions and volume markers do not close room openings.')
    return geometry, enclosed


def validate_enclosure(doc, source_ids=None, receiver_ids=None):
    geometry, enclosed = validate_physical_enclosure(doc)
    from .native_model_checks import validate_objects
    validate_objects(doc, enclosed, source_ids, receiver_ids)
