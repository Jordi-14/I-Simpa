"""Atomic native acoustic edits. Application library definitions stay immutable."""
from dataclasses import replace
import copy
import math
import re
import uuid
import xml.etree.ElementTree as ET

from .contracts import EditCommand, EntityKind, ValidationError
from .model import NS, _validated_text

METHOD_KEYS = ('nbparticules','duree_simulation','pasdetemps','random_seed',
               'computation_method','trans_epsilon','rayon_recepteurp','surf_receiv_method',
               'trans_calc','abs_atmo_calc','enc_calc','direct_calc','output_recs_byfreq',
               'output_recp_bysource','nbparticules_rendu')
MESH_KEYS=('maxvol','minratio','constraintrecepteurss','isareaconstraint','ismaxvol','preprocess','debugmode','appendparams','userdefineparams')

def editable_keys(document, entity):
    if document.read_only:return set()
    bindings=document._bindings(entity.ref.entity_id)
    if entity.ref.kind==EntityKind.MATERIAL:
        if document._nodes[entity.ref.entity_id][2]!='project':return set()
        return {k for k in bindings if re.fullmatch(r'\d+\.(absorb|diffusion|loi|transmission|affaiblissement)',k) or k.startswith(('metadata.','display.'))}
    if entity.ref.kind==EntityKind.SOURCE:
        return {k for k,b in bindings.items() if not b.spec.read_only or k=='spectrum.cumul.lw' or re.fullmatch(r'spectrum\.\d+\.(att|lw)',k)}
    if entity.ref.kind==EntityKind.POINT_RECEIVER:return {k for k,b in bindings.items() if not b.spec.read_only or re.fullmatch(r'spectrum\.\d+\.(db|att|lw)',k)}
    if entity.ref.kind==EntityKind.SURFACE_RECEIVER and document.node_for(entity.ref.entity_id).get('{urn:isimpa:workbench:1}mapping_polygon'):return {k for k,b in bindings.items() if not b.spec.read_only and not k.startswith(('verta.','vertb.','vertc.'))}
    if entity.ref.kind==EntityKind.METHOD:return {k for k in bindings if (k in METHOD_KEYS+MESH_KEYS or k.startswith('bands.')) and k not in ('preprocess','debugmode')}
    if entity.ref.kind in (EntityKind.POINT_RECEIVER,EntityKind.SURFACE_RECEIVER,EntityKind.FITTING_ZONE,EntityKind.VOLUME,EntityKind.OTHER):
        return {k for k,b in bindings.items() if not b.spec.read_only and k not in ('idvol','urlmodel','urlsave') or k=='absatmo' and entity.properties.get('disable_absatmo_computation') and entity.properties['disable_absatmo_computation'].value is True}
    return set()



def update_entity(document, ref, values):
    eid = document._editable_ids([ref])[0]; entity = document.entity(eid)
    if entity.ref.kind in (EntityKind.SOURCE,EntityKind.POINT_RECEIVER) and any(re.fullmatch(r'spectrum.\d+.(lw|db)',k) for k in values):
        from .authoring_import import attach_spectrum
        from .fresh_preparation import spectrum
        before=spectrum(document,entity);atten={f:float(entity.properties[f'spectrum.{f}.att'].value) for f in before}
        levels={f:float(values.get(f'spectrum.{f}.lw',float(values.get(f'spectrum.{f}.db',v))+atten[f])) for f,v in before.items()}
        other={k:v for k,v in values.items() if not re.fullmatch(r'spectrum.\d+.(lw|db)',k)}
        for f,v in atten.items():other.setdefault(f'spectrum.{f}.att',v)
        data=('frequency_hz,lw_db\n'+'\n'.join(f'{f},{v}' for f,v in sorted(levels.items()))+'\n').encode()
        with document.commands.transaction('Edit source power spectrum'):
            attach_spectrum(document,eid,data,entity.label+' spectrum')
            if other:update_entity(document,eid,other)
        return
    allowed = editable_keys(document,entity); bindings = document._bindings(eid)
    metadata={'name','group'}
    if not values or not set(values) <= allowed|metadata: raise ValidationError('Unsupported or library-only acoustic edit')
    deltas=[];values=dict(values)
    # Preserve the legacy environment preset/derived-coefficient relationship.
    if 'lst_meteoeffect' in values:
        if any(k in values for k in ('alog','blin')):raise ValidationError('Apply a meteorological preset separately from custom gradient overrides')
        presets=[(1,.12),(.4,.04),(0,0),(-.4,-.04),(-1,-.12)];index=int(values['lst_meteoeffect'])
        if not 0<=index<len(presets):raise ValidationError('Unknown meteorological profile')
        values.update(dict(zip(('alog','blin'),presets[index])))
    if 'lst_soltype' in values:
        if 'z0' in values:raise ValidationError('Apply a ground preset separately from a custom roughness')
        roughness=[.006,.02,.001,.02,.16,.6,1.8,1.2,10];index=int(values['lst_soltype'])
        if not 0<=index<len(roughness):raise ValidationError('Unknown ground profile')
        values['z0']=roughness[index]
    if entity.ref.kind==EntityKind.FITTING_ZONE:
        for column in ('alpha','lambda'):
            mean='moyenne.'+column;keys=[k for k in bindings if re.fullmatch(r'\d+\.'+column,k)]
            if mean in values:
                if any(k in values for k in keys):raise ValidationError('Apply an all-band fitting change separately from individual-band overrides')
                values.update({k:values[mean] for k in keys})
            elif any(k in values for k in keys) and mean in bindings:values[mean]=sum(float(values.get(k,entity.properties[k].value)) for k in keys)/len(keys)
    node=document.node_for(eid)
    if entity.ref.kind==EntityKind.MATERIAL:node=document.parent_for(node)
    from .authoring import label,group_name
    if 'name' in values:
        name=label(values.pop('name'))
        if any(e.ref.entity_id!=eid and e.label.casefold()==name.casefold() for e in document.entities(entity.ref.kind)):raise ValidationError('An object with that name already exists')
        if node.get('name')!=name:deltas.append((node,'name',node.get('name'),name))
    if 'group' in values:
        raw=values.pop('group');group=group_name(raw) if raw else '';key='{urn:isimpa:workbench:1}group_path'
        if node.get(key)!=group:deltas.append((node,key,node.get(key),group))
    for key,value in values.items():
        b = bindings[key]; text = _validated_text(replace(b.spec,read_only=False),value)
        if key.endswith(('.absorb','.diffusion')) and not 0 <= float(text) <= 1:
            raise ValidationError('Material coefficients must be between zero and one')
        if key=='pression' and float(text)<=0:raise ValidationError('Atmospheric pressure must be positive')
        if key=='temperature' and float(text)<=-273.15:raise ValidationError('Temperature must exceed absolute zero')
        if key.endswith(('.r','.g','.b')) and not 0<=float(text)<=255:raise ValidationError('Color channels must be between zero and 255')
        if key.endswith('.loi') and text not in [str(i) for i in range(7)]:
            raise ValidationError('Unknown native reflection law')
        if key=='directivite' and text not in ('0','1','2','3','4'):
            raise ValidationError('Directivity balloons require the referenced-asset adapter')
        old = b.node.get(b.attribute,'')
        if old!=text: deltas.append((b.node,b.attribute,old,text))
    if entity.ref.kind == EntityKind.SOURCE:
        directivity=str(values.get('directivite',entity.properties['directivite'].value))
        if directivity in ('1','5') and sum(float(values.get(k,entity.properties[k].value))**2 for k in 'uvw')<1e-12:
            raise ValidationError('A directional source needs a nonzero aiming vector')
        if any(k.startswith('spectrum.') for k in values):
            from .fresh_preparation import spectrum
            previous=spectrum(document,entity)
            power=float(values.get('spectrum.cumul.lw',entity.properties['spectrum.cumul.lw'].value))
            if not -300<=power<=200:raise ValidationError('Global source power must be between −300 and 200 dB')
            change=power-float(entity.properties['spectrum.cumul.lw'].value)
            levels={};unweighted={};att={};weighted={}
            for f,level in previous.items():
                key=f'spectrum.{f}.att';old=float(entity.properties[key].value);new=float(values.get(key,old))
                levels[f]=level+change-(new-old);att[f]=new;unweighted[f]=levels[f]+new
                a=float(entity.properties[f'spectrum.{f}.dba'].value)-float(entity.properties[f'spectrum.{f}.db'].value)
                weighted[f]=levels[f]+a
                for column,value in [('db',levels[f]),('lw',unweighted[f]),('dba',weighted[f])]:
                    b=bindings[f'spectrum.{f}.{column}'];deltas.append((b.node,b.attribute,b.node.get(b.attribute),repr(value)))
            def logarithmic_sum(items):
                peak=max(items);return peak+10*math.log10(sum(10**((v-peak)/10) for v in items))
            for column,items in [('db',levels.values()),('dba',weighted.values()),('att',[])]:
                b=bindings['spectrum.cumul.'+column];deltas.append((b.node,b.attribute,b.node.get(b.attribute),repr(power-logarithmic_sum(list(levels.values())) if column=='att' else logarithmic_sum(list(items)))))
    # Validate coupled material transmission before changing the authoritative XML.
    if entity.ref.kind == EntityKind.MATERIAL:
        for key,b in bindings.items():
            if not key.endswith('.absorb'): continue
            prefix = key.split('.')[0]
            enabled = bindings.get(prefix+'.transmission');loss = bindings.get(prefix+'.affaiblissement')
            if enabled and loss and values.get(enabled.spec.key,entity.properties[enabled.spec.key].value):
                alpha = float(values.get(key,entity.properties[key].value))
                if 10**(-float(values.get(loss.spec.key,entity.properties[loss.spec.key].value))/10)>alpha+1e-7:
                    raise ValidationError('Transmission must not exceed absorption')
    # Explicit vector/point/source modes stay consistent with legacy target scalars.
    if entity.ref.kind==EntityKind.POINT_RECEIVER:
        vector_edit=any(k in values for k in 'uvw');target_edit=any(k.startswith('direction_dot.') for k in values);position_edit=any(k.startswith('position.') for k in values)
        if vector_edit and target_edit:raise ValidationError('Edit a direction vector separately from a target point')
        if vector_edit or target_edit or position_edit:
            pos=[float(values.get('position.'+a,entity.properties['position.'+a].value)) for a in 'xyz'];mode=node.get('{urn:isimpa:workbench:1}orientation_mode','point');vector=[float(values.get(a,entity.properties[a].value)) for a in 'uvw']
            if vector_edit or mode=='vector' and position_edit and not target_edit:
                length=math.sqrt(sum(v*v for v in vector))
                if length<1e-10:raise ValidationError('A receiver direction must be nonzero')
                target=[pos[i]+vector[i]/length for i in range(3)]
                for a,v in zip('xyz',target):
                    binding=bindings['direction_dot.'+a];deltas.append((binding.node,binding.attribute,binding.node.get(binding.attribute),repr(v)))
                if vector_edit:
                    key='{urn:isimpa:workbench:1}orientation_mode';deltas.append((node,key,node.get(key),'vector'));key='{urn:isimpa:workbench:1}orientation_target';deltas.append((node,key,node.get(key),None))
            else:
                direction=[float(values.get('direction_dot.'+a,entity.properties['direction_dot.'+a].value))-pos[i] for i,a in enumerate('xyz')];length=math.sqrt(sum(v*v for v in direction))
                if length<1e-10:raise ValidationError('The receiver target must differ from its position')
                for a,v in zip('uvw',direction):
                    binding=bindings[a];deltas.append((binding.node,binding.attribute,binding.node.get(binding.attribute),repr(v/length)))
                if target_edit:
                    key='{urn:isimpa:workbench:1}orientation_mode';deltas.append((node,key,node.get(key),'point'));key='{urn:isimpa:workbench:1}orientation_target';deltas.append((node,key,node.get(key),None))
    if entity.ref.kind==EntityKind.FITTING_ZONE and all(k in entity.properties for k in ('ba.x','hc.x')):
        if any(float(values.get('ba.'+a,entity.properties['ba.'+a].value))>=float(values.get('hc.'+a,entity.properties['hc.'+a].value)) for a in 'xyz'):raise ValidationError('Fitting box corners need positive dimensions')
    if entity.ref.kind==EntityKind.SOURCE and any(k.startswith('position.') for k in values):
        target=[float(values.get('position.'+a,entity.properties['position.'+a].value)) for a in 'xyz']
        for rec in document.entities(EntityKind.POINT_RECEIVER):
            rn=document.node_for(rec.ref.entity_id)
            if rn.get('{urn:isimpa:workbench:1}orientation_target')!=eid:continue
            direction=[target[i]-float(rec.properties['position.'+a].value) for i,a in enumerate('xyz')];length=math.sqrt(sum(v*v for v in direction))
            if length<1e-10:raise ValidationError('A source cannot coincide with a receiver linked to its orientation')
            rb=document._bindings(rec.ref.entity_id)
            for k,v in zip('uvw',direction):b=rb[k];deltas.append((b.node,b.attribute,b.node.get(b.attribute),repr(v/length)))
            for i,a in enumerate('xyz'):
                b=rb.get('direction_dot.'+a)
                if b:deltas.append((b.node,b.attribute,b.node.get(b.attribute),repr(target[i])))
    document._execute_deltas('Edit '+entity.label,deltas)


def clone_material(document, ref, name):
    if document.read_only: raise ValidationError('Project is read-only')
    original = document.entity(ref)
    if original.ref.kind!=EntityKind.MATERIAL or not name.strip(): raise ValidationError('Choose a material and a name')
    next_wx = max((int(n.get('wxid','0')) for n in document.root.iter() if n.get('wxid','0').isdigit()),default=0)+1
    native = max(int(m.native_key) for m in document.materials())+1
    bdd = document.root.find('Scene/projet/bdd/materiaux')
    if bdd is None: raise ValidationError('Project has no material database container')
    folder = bdd.find('usermaterial')
    new_folder = folder is None
    if folder is None: folder=ET.Element('usermaterial',name='User',eid='38',wxid=str(next_wx),exp='1');next_wx+=1
    parent = document.parent_for(document.node_for(original.ref.entity_id))
    wrapper=copy.deepcopy(parent);wrapper.tag='usermat';wrapper.set('name',name.strip());wrapper.set('eid','40')
    for node in wrapper.iter():
        node.attrib.pop('{'+NS+'}entity_id',None)
        if node.get('wxid') is not None:node.set('wxid',str(next_wx));next_wx+=1
    mat = wrapper.find('materiau');new_id=str(uuid.uuid4());mat.set('idmateriau',str(native));mat.set('{'+NS+'}entity_id',new_id)
    def apply():
        if new_folder: bdd.append(folder)
        folder.append(wrapper)
        document._parents.update({c:p for p in wrapper.iter() for c in p});document._parents[wrapper]=folder;document._parents[folder]=bdd
        document._nodes[new_id]=(mat,EntityKind.MATERIAL,'project');document._node_ids[mat]=new_id
    def revert():
        folder.remove(wrapper)
        if new_folder:bdd.remove(folder)
        document._nodes.pop(new_id);document._node_ids.pop(mat)
        document.selection.set([r for r in document.selection.items if r.entity_id!=new_id])
    document.commands.execute(EditCommand('Copy material to project',apply,revert))
    return new_id
