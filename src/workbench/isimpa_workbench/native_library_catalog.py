"""Reusable native definitions, immutable application library and project copies.

Library identities belong to definitions, independently of source identities.
Updating a user spectrum updates each explicit reference in the same Undo step.
Source attenuation and, by default, global power are preserved on assignment.
"""
import copy
import csv
import io
import json
import math
import uuid
import xml.etree.ElementTree as ET
from .contracts import EditCommand, EntityKind, ValidationError
from .authoring import additions, allocator, label, register, unregister, template
from .model import NS
from .referenced_directivity import balloon_bands

WB = '{' + NS + '}'


def definitions(doc):
    result = []
    roots = [(doc.root, False)]
    if doc.application_library_xml():
        roots.append((ET.fromstring(doc.application_library_xml()), True))
    for root, application in roots:
        for node in root.iter():
            kind = 'spectrum' if node.tag == 'frequences' and node.get('idspectre') is not None else 'directivity' if node.tag == 'directivities' and node.get('iddirectivity') is not None else None
            if not kind:
                continue
            native = node.get('idspectre' if kind == 'spectrum' else 'iddirectivity')
            identity = node.get(WB+'entity_id') or str(uuid.uuid5(uuid.UUID(doc.project_id), f'library:{kind}:{application}:{native}'))
            result.append(dict(id=identity, name=node.get('name', kind), kind=kind, native=native, node=node, application=application))
    return result


def find(doc, identity):
    found = [r for r in definitions(doc) if r['id'] == identity]
    if len(found) != 1:
        raise ValidationError('The selected library definition is missing or ambiguous')
    return found[0]


def levels(node):
    return {int(row.get('name')): float(row.find("p[@name='db']").get('value')) for row in node.findall('p') if row.get('name', '').isdigit() and row.find("p[@name='db']") is not None}


def logarithmic(values):
    values = list(values)
    peak = max(values)
    return peak + 10*math.log10(sum(10**((v-peak)/10) for v in values))


def parse_levels(doc, text):
    if text.lstrip().startswith('{'):
        raw = json.loads(text)
        raw = raw.get('levels', raw)
    else:
        reader = csv.DictReader(io.StringIO(text))
        if not {'frequency_hz', 'lw_db'} <= set(reader.fieldnames or []):
            raise ValidationError('Use frequency_hz,lw_db CSV columns')
        raw = {}
        for row in reader:
            if not any(row.values()):
                continue
            if row['frequency_hz'] in raw:
                raise ValidationError('Duplicate spectrum frequency')
            raw[row['frequency_hz']] = row['lw_db']
    allowed = {int(n.get('name')) for n in doc.root.findall('Core/spps/core_conf_bfreq/p') if n.get('name', '').isdigit()}
    result = {}
    for f, value in raw.items():
        frequency = float(f)
        value = float(value)
        if not frequency.is_integer() or int(frequency) not in allowed or int(frequency) in result or not math.isfinite(value) or not -300 <= value <= 200:
            raise ValidationError('Use distinct supported native bands and finite levels between −300 and 200 dB')
        result[int(frequency)] = value
    if not result or logarithmic(result.values()) > 200:
        raise ValidationError('Spectrum is empty or its total level exceeds 200 dB')
    return result


def references(doc, record):
    result = []
    for entity in [*doc.entities(EntityKind.SOURCE), *doc.entities(EntityKind.POINT_RECEIVER)]:
        if entity.ref.kind not in (EntityKind.SOURCE, EntityKind.POINT_RECEIVER):
            continue
        node = doc.node_for(entity.ref.entity_id)
        if record['kind'] == 'spectrum':
            spectrum = node.find('spectre')
            expected = '45' if record['application'] else '46'
            if spectrum is not None and spectrum.get('idspectre') == record['native'] and spectrum.get('typespectre') == expected:
                result.append(entity.ref.entity_id)
        elif entity.ref.kind == EntityKind.SOURCE:
            ref = node.find("prop/p[@name='iddirectivity']")
            mode = node.find("prop/p[@name='directivite']")
            if ref is not None and ref.get('value') == record['native'] and mode is not None and mode.get('choice') == '5':
                result.append(entity.ref.entity_id)
    return result


def spectrum_assignment(doc, identity, actor_ids, keep_power=True):
    record = find(doc, identity)
    if record['kind'] != 'spectrum' or not actor_ids:
        raise ValidationError('Choose a spectrum and at least one source or point receiver')
    values = levels(record['node'])
    total = logarithmic(values.values())
    with doc.commands.transaction('Assign reusable spectrum'):
        for eid in actor_ids:
            entity = doc.entity(eid)
            if entity.ref.kind not in (EntityKind.SOURCE, EntityKind.POINT_RECEIVER):
                raise ValidationError('Spectra can be assigned to sources or point-receiver background noise')
            owner = doc.node_for(eid)
            old = owner.find('spectre')
            new = copy.deepcopy(old)
            power = float(entity.properties['spectrum.cumul.lw'].value) if keep_power else total
            weighted, attenuated, attenuation = [], [], {}
            for row in old.findall('p'):
                if row.get('name', '').isdigit():
                    attenuation[int(row.get('name'))] = float(row.find("p[@name='att']").get('value'))
            for row in list(new):
                if row.get('name', '').isdigit():
                    new.remove(row)
            for f, value in sorted(values.items()):
                base = old.find(f"p[@name='{f}']")
                if base is None:
                    base = template('source').find(f"spectre/p[@name='{f}']")
                if base is None:
                    raise ValidationError('Native spectrum row is unavailable for '+str(f)+' Hz')
                row = copy.deepcopy(base)
                a = float(row.find("p[@name='dba']").get('value')) - float(row.find("p[@name='db']").get('value'))
                lw = value + power - total
                att = attenuation.get(f, 0)
                db = lw-att
                for key, v in [('lw', lw), ('db', db), ('att', att), ('dba', db+a)]:
                    row.find(f"p[@name='{key}']").set('value', repr(v))
                new.append(row)
                attenuated.append(db)
                weighted.append(db+a)
            new.set('idspectre', record['native'])
            new.set('typespectre', '45' if record['application'] else '46')
            selector = new.find("p[@name='idspectre']")
            if selector is not None:
                new.remove(selector)
            db_total = logarithmic(attenuated)
            for key, v in [('lw', power), ('db', db_total), ('dba', logarithmic(weighted)), ('att', power-db_total)]:
                new.find(f"p[@name='cumul']/p[@name='{key}']").set('value', repr(v))
            allocator(doc)(new, False)
            index = list(owner).index(old)
            def replace(before, after, owner=owner, index=index):
                owner.remove(before); unregister(doc, before)
                owner.insert(index, after); register(doc, after, owner)
            doc.commands.execute(EditCommand('Assign spectrum to '+entity.label, lambda old=old, new=new, replace=replace: replace(old, new), lambda old=old, new=new, replace=replace: replace(new, old)))


def create(doc, kind, name, text='', data=None, source=None):
    name = label(name)
    if kind not in ('spectrum', 'directivity'):
        raise ValidationError('Choose spectrum or directivity')
    if any(r['kind'] == kind and r['name'].casefold() == name.casefold() for r in definitions(doc)):
        raise ValidationError('Choose a unique library name')
    if source:
        record = find(doc, source)
        if record['kind'] != kind:
            raise ValidationError('Library copy has a different type')
        text = json.dumps(levels(record['node'])) if kind == 'spectrum' else ''
        if kind == 'directivity':
            data = directivity_bytes(doc, record)
    attr = 'idspectre' if kind == 'spectrum' else 'iddirectivity'
    native = str(max([int(r['native']) for r in definitions(doc) if r['kind'] == kind] + [1000]) + 1)
    node = ET.Element('frequences' if kind == 'spectrum' else 'directivities', name=name, eid='46' if kind == 'spectrum' else '108', **{attr: native})
    assets = {}
    if kind == 'spectrum':
        values = parse_levels(doc, text)
        for f, value in sorted(values.items()):
            row = ET.SubElement(node, 'p', name=str(f), eid='51', label=str(f)+' Hz')
            ET.SubElement(row, 'p', name='db', eid='25', label='dB', value=repr(value))
        parent = doc.root.find('Scene/projet/bdd/spectrums/userspectre')
    else:
        import hashlib
        if data is None:
            raise ValidationError('Import a native XHN directivity file')
        balloon_bands(data)
        filename = hashlib.sha256(data).hexdigest()+'.txt'
        assets[doc.base_prefix+'loudspeaker/'+filename] = data
        ET.SubElement(node, 'p', name='file', eid='20', label='File', textValue=filename)
        parent = doc.root.find('Scene/projet/bdd/directivities/userdirectivities')
    if parent is None:
        raise ValidationError('Native user library container is missing')
    allocator(doc)(node)
    # Definitions are deliberately not current object selection: the entity tree
    # selects scene objects; the library browser owns definition selection.
    identity = node.get(WB+'entity_id')
    previous_assets = {k: doc._extension_assets.get(k) for k in assets}
    def restore_assets():
        for k, value in previous_assets.items():
            if value is None: doc._extension_assets.pop(k, None)
            else: doc._extension_assets[k] = value
    doc.commands.execute(EditCommand('Create reusable '+kind, lambda: (parent.append(node), register(doc, node, parent), doc._extension_assets.update(assets)), lambda: (parent.remove(node), unregister(doc, node), restore_assets())))
    return identity


def directivity_bytes(doc, record):
    from .model import _member_name
    node = record['node'].find("p[@name='file']")
    filename = _member_name(node.get('textValue', node.get('value', '')))
    return doc.application_asset('Directivities/'+filename) if record['application'] else doc.working_member('loudspeaker/'+filename)


def update(doc, identity, name, text='', data=None):
    record = find(doc, identity)
    if record['application']:
        raise ValidationError('Copy an application definition to the user library before editing it')
    node = record['node']
    name = label(name or record['name'])
    if any(r['id'] != identity and r['kind'] == record['kind'] and r['name'].casefold() == name.casefold() for r in definitions(doc)):
        raise ValidationError('Choose a unique library name')
    if record['kind'] == 'directivity':
        if data is not None:
            raise ValidationError('Import a new directivity and replace its assignments; original directivity assets are immutable')
        doc._execute_deltas('Rename directivity', [(node, 'name', node.get('name'), name)])
        return
    values = parse_levels(doc, text)
    before = list(node)
    after = []
    for f, value in sorted(values.items()):
        row = ET.Element('p', name=str(f), eid='51', label=str(f)+' Hz')
        ET.SubElement(row, 'p', name='db', eid='25', label='dB', value=repr(value))
        allocator(doc)(row, False)
        after.append(row)
    actors = references(doc, record)
    def replace(items):
        for child in list(node):
            node.remove(child); unregister(doc, child)
        for child in items:
            node.append(child); register(doc, child, node)
    with doc.commands.transaction('Update reusable spectrum and its references'):
        old_name = node.get('name')
        doc.commands.execute(EditCommand('Update spectrum definition', lambda: (replace(after), node.set('name', name)), lambda: (replace(before), node.set('name', old_name))))
        if actors:
            spectrum_assignment(doc, identity, actors)


def remove(doc, identity):
    record = find(doc, identity)
    if record['application'] or references(doc, record):
        raise ValidationError('Only unused user definitions can be removed; reassign every reference first')
    node = record['node']; parent = doc.parent_for(node); index = list(parent).index(node)
    doc.commands.execute(EditCommand('Remove unused library definition', lambda: (parent.remove(node), unregister(doc, node)), lambda: (parent.insert(index, node), register(doc, node, parent))))


def assign_directivity(doc, identity, actor_ids):
    record = find(doc, identity)
    if record['kind'] != 'directivity' or not actor_ids:
        raise ValidationError('Choose a directivity and source objects')
    balloon_bands(directivity_bytes(doc, record))
    deltas = []
    for eid in actor_ids:
        if doc.entity(eid).ref.kind != EntityKind.SOURCE:
            raise ValidationError('Directivity balloons can only be assigned to sources')
        node = doc.node_for(eid)
        for child, attr, value in [(node.find("prop/p[@name='iddirectivity']"), 'value', record['native']), (node.find("prop/p[@name='directivite']"), 'choice', '5')]:
            deltas.append((child, attr, child.get(attr), value))
    doc._execute_deltas('Assign reusable directivity', deltas)
