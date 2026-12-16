"""Explicit region conversion/detachment, preserving original definitions."""
import copy
import hashlib
import json
import xml.etree.ElementTree as ET
from .contracts import EditCommand,EntityKind,ValidationError
from .authoring import allocator,register,unregister,template,set_position
from .native_regions import regions
from .model import NS
WB='{'+NS+'}'


def convert(doc,eid,action):
    entity=doc.entity(eid)
    if entity.ref.kind not in (EntityKind.VOLUME,EntityKind.FITTING_ZONE):raise ValidationError('Select a fitting region or acoustic volume')
    shape=next((r for r in regions(doc) if r['entity'].ref.entity_id==eid),None)
    if shape is None:raise ValidationError('Activate and repair the region before converting it')
    old=doc.node_for(eid);old_parent=doc.parent_for(old);index=list(old_parent).index(old);original=ET.tostring(old);asset='workbench/region-conversions/'+hashlib.sha256(original).hexdigest()+'.xml';key=doc.base_prefix+asset;previous_asset=doc._extension_assets.get(key)
    target='fitting' if action=='region-to-fitting' else 'volume' if action=='region-to-volume' else 'detach'
    if target=='detach' or target=='fitting' and entity.ref.kind==EntityKind.FITTING_ZONE:new=copy.deepcopy(old)
    else:new=copy.deepcopy(template('fitting-scene' if target=='fitting' else 'volume'))
    new.set('name',entity.label);new.set(WB+'conversion_original',asset)
    if target=='detach':
        for owner in list(new.iter()):
            for child in list(owner):
                if child.tag=='gr' or child.tag=='position' and child.get('name') in ('ba','hc'):owner.remove(child)
        new.set('eid','54' if entity.ref.kind==EntityKind.FITTING_ZONE else '86');new.set(WB+'region_triangles',json.dumps(shape['triangles']))
    elif old.get(WB+'region_triangles'):
        for child in list(new):
            if child.tag=='gr':new.remove(child)
        new.set(WB+'region_triangles',old.get(WB+'region_triangles'))
    else:
        for child in list(new):
            if child.tag=='gr':new.remove(child)
        for child in old:
            if child.tag=='gr':new.append(copy.deepcopy(child))
        if old.get('eid')=='56':new.set(WB+'region_triangles',json.dumps(shape['triangles']));new.set('eid','54' if target=='fitting' else '86')
    point=[float(entity.properties['position.'+a].value) for a in 'xyz'] if 'position.x' in entity.properties else [sum(v[k] for tri in shape['triangles'] for v in tri)/(3*len(shape['triangles'])) for k in range(3)]
    for child in list(new):
        if child.tag=='position':new.remove(child)
    new.append(copy.deepcopy(template('fitting-scene').find("position[@name='volpos']")))
    set_position(new,'volpos',point);allocator(doc)(new);new.set(WB+'entity_id',eid)
    new_parent=old_parent if target=='detach' else doc.root.find('Scene/donnees/'+('encombrements' if target=='fitting' else 'volumes'))
    selection=doc.selection.items
    def apply():
        old_parent.remove(old);unregister(doc,old);new_parent.append(new);register(doc,new,new_parent);doc._extension_assets[key]=original;doc.selection.set([doc.entity(eid).ref])
    def undo():
        new_parent.remove(new);unregister(doc,new);old_parent.insert(index,old);register(doc,old,old_parent);doc.selection.set(selection)
        if previous_asset is None:doc._extension_assets.pop(key,None)
        else:doc._extension_assets[key]=previous_asset
    doc.commands.execute(EditCommand('Detach region geometry' if target=='detach' else 'Convert region to '+target,apply,undo))
