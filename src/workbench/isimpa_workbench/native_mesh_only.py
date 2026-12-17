"""Standalone fresh tetrahedral preparation without launching an acoustic solver."""
from dataclasses import replace
from pathlib import Path
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import uuid
from .contracts import EditCommand,ValidationError,EntityKind
from .legacy_geometry import read_face_group
from .native_surface_state import validate_physical_enclosure
from .native_regions import augmented
from .fresh_preparation import write_poly,convert_mesh
from .execution import _method,_value


def prepare(service,doc):
    # Refuse before creating diagnostics, copying executables or invoking TetGen.
    geometry,_=validate_physical_enclosure(doc)
    method=_method(doc.root,'spps');mesh=method.find('mesh_conf')
    def option(key,default):
        value=mesh.find(f"p[@name='{key}']") if mesh is not None else None
        return _value(value) if value is not None else default
    quality=float(option('minratio','2'))
    if quality<1:raise ValidationError('Mesh radius-edge ratio must be at least one')
    directory=service.storage/'meshes'/str(uuid.uuid4());directory.mkdir(parents=True);getattr(service,'mesh_diagnostics',{}).update({doc.project_id:directory})
    if not hasattr(service,'mesh_diagnostics'):service.mesh_diagnostics={doc.project_id:directory}
    mesher=directory/service.mesher.name;shutil.copy2(service.mesher,mesher)
    args=[str(mesher),'-pq'+str(quality),'-A','-n','-f']
    if option('ismaxvol','0')=='1':
        volume=float(option('maxvol','100'))
        if volume<=0:raise ValidationError('Maximum tetrahedron volume must be positive')
        args.append('-a'+str(volume))
    for token in shlex.split(option('appendparams','')+' '+option('userdefineparams','')):
        if not re.fullmatch(r'-[A-Za-z0-9.+,:-]+',token):raise ValidationError('Use TetGen option tokens without paths or shell syntax')
        args.append(token)
    indexes={(f.group_index,f.face_index):i for i,f in enumerate(geometry.faces)};face_receivers={}
    for receiver in doc.entities(EntityKind.SURFACE_RECEIVER):
        for group in doc.node_for(receiver.ref.entity_id).iter('gr'):
            if group.get('pointer') and group.get('facesFile'):
                for pair in read_face_group(doc.working_member(group.get('facesFile'))):
                    if pair in indexes:face_receivers[indexes[pair]]=int(receiver.native_key)
    assignments=[int(doc.entity(f.entity_id).properties['idmat'].value) if f.entity_id else 0 for f in geometry.faces];geometry,assignments,fitting,regions=augmented(doc,assignments);poly=directory/'scene.poly';max_area=float(option('constraintrecepteurss','1')) if option('isareaconstraint','0')=='1' and face_receivers else None
    if max_area is not None and max_area<=0:raise ValidationError('Receiver surface-area constraint must be positive')
    from .native_air import solid_seeds
    holes=solid_seeds(doc)
    write_poly(geometry,poly,face_receivers,max_area,holes);args.append(str(poly))
    with (directory/'meshing.log').open('wb') as log:result=subprocess.run(args,cwd=directory,stdout=log,stderr=subprocess.STDOUT,timeout=120,env={**os.environ,'LANG':'C','LC_ALL':'C'})
    if result.returncode:raise ValidationError('Meshing failed; diagnostic log retained at '+str(directory/'meshing.log'))
    core,tetra,summary=convert_mesh(directory/'scene.1',assignments,face_receivers,geometry,fitting,regions);summary.update(strategy='standalone_fresh_tetgen',acousticSolversLaunched=0,mesherSha256=hashlib.sha256(mesher.read_bytes()).hexdigest(),settings=args[1:-1],airRegionPolicy='nested-shells-v1',excludedSolidRegions=len(holes));prefix='workbench/meshes/'+directory.name+'/'
    data={doc.base_prefix+prefix+'mesh.cbin':core,doc.base_prefix+prefix+'tetramesh.mbin':tetra,doc.base_prefix+prefix+'preparation.json':json.dumps(summary).encode(),doc.base_prefix+prefix+'meshing.log':(directory/'meshing.log').read_bytes()};before={k:doc._extension_assets.get(k) for k in data}
    def undo():
        for key,value in before.items():
            if value is None:doc._extension_assets.pop(key,None)
            else:doc._extension_assets[key]=value
    from .native_workspace import store
    with doc.commands.transaction('Generate standalone mesh'):
        doc.commands.execute(EditCommand('Retain standalone mesh artifacts',lambda:doc._extension_assets.update(data),undo));store(doc,'standalone-mesh',{'prefix':prefix,'sha256':hashlib.sha256(tetra).hexdigest(),'summary':summary})
