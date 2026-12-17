"""Export live legacy projects and generate new TetGen inputs, without old runs.

The binary layouts mirror CformatBIN, CMBIN and Objet3D_maillage.cpp. TetGen
facet markers retain original acoustic face identity through subdivision.
"""
from __future__ import annotations

from dataclasses import asdict
import json
import math
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import uuid
import xml.etree.ElementTree as ET

from .model import NS
from .contracts import ArtifactRecord, EntityKind, JobState, ProcessStage, RunSnapshot, ValidationError
from .execution import (_export_scalars, _float, _hash, _inside, _material_definition,
                        _method, _now, _relative, _runtime, _safe_label, _value, _write_json, _expected)
from .legacy_geometry import read_face_group


def spectrum(document, entity, bands=None):
    """Native E_Property_Freq::LoadLwFromBdd: normalized library + local attenuation."""
    node = document.node_for(entity.ref.entity_id).find('spectre')
    if node is None:
        raise ValidationError(f'Missing spectrum for {entity.label}')
    sid, stype = node.get('idspectre'), node.get('typespectre', '45')
    roots = [document.root]
    if document.application_library_xml():
        roots.append(ET.fromstring(document.application_library_xml()))
    definitions = [n for root in roots for n in root.iter('frequences')
                   if n.get('idspectre') == sid and n.get('eid') == stype]
    if len(definitions) != 1:
        raise ValidationError(f'Spectrum reference {sid}/{stype} is unresolved for {entity.label}')
    definition = definitions[0]
    levels = {int(row.get('name')): _float(_value(row.find("p[@name='db']")))
              for row in definition.findall('p') if row.get('name', '').isdigit()}
    if not levels:
        raise ValidationError('The source spectrum has no band values')
    global_node = node.find("p[@name='cumul']/p[@name='lw']")
    if global_node is None:
        raise ValidationError('The source spectrum has no global Lw')
    peak = max(levels.values())
    total = peak + 10 * math.log10(sum(10 ** ((v - peak) / 10) for v in levels.values()))
    offset = _float(_value(global_node)) - total
    requested=None if bands is None else set(bands)
    result = {}
    for band, level in levels.items():
        att = node.find(f"p[@name='{band}']/p[@name='att']")
        if att is None:
            raise ValidationError(f'Missing band attenuation {band} Hz')
        from .source_processing import channel
        result[band] = level + offset - _float(_value(att)) + channel(document,entity.ref.entity_id)['gainDb']
        if not math.isfinite(result[band]):
            raise ValidationError(f'Non-finite effective source level at {band} Hz')
        if requested is not None and band in requested and not -300<=result[band]<=300:
            raise ValidationError(f'Effective source level outside supported numeric range at {band} Hz')
    return result


def export_config(document, method_id='spps', *, source_ids=None, receiver_ids=None):
    for entity in document.entities():
        if entity.ref.kind not in (EntityKind.SURFACE_RECEIVER, EntityKind.FITTING_ZONE, EntityKind.VOLUME):
            continue
        if entity.ref.kind == EntityKind.SURFACE_RECEIVER and receiver_ids is not None and entity.ref.entity_id not in receiver_ids:
            continue
        if any(entity.properties.get(key) and entity.properties[key].value is False for key in ('enabled', 'useforcalculation')):
            continue
        if document.node_for(entity.ref.entity_id).get('{'+NS+'}geometry_reference_unresolved'):
            raise ValidationError(entity.label + ': review the geometry binding before calculating.')

    from .native_surface_state import validate_enclosure
    validate_enclosure(document,source_ids,receiver_ids)
    if document.read_only:
        raise ValidationError('Future-schema projects remain read-only')
    root = ET.Element('configuration')
    sim = ET.SubElement(root, 'simulation')
    method = _method(document.root, method_id)
    _export_scalars(method, sim)
    defaults = {'modelName':'mesh.cbin','tetrameshFileName':'tetramesh.mbin',
                'receiversp_directory':'Punctual receivers/','receiversp_filename':'Sound level.recp',
                'recepteurss_directory':'Surface receiver/','recepteurss_filename':'Sound level.csbin',
                'recepteurss_cut_filename':'rs_cut.csbin','receiversp_filename_adv':'Advanced sound level.gap',
                'cumul_filename':'Total energy.recp','stats_filename':'SPPS particle statistics.gabe',
                'intensity_filename':'Intensity vector.rpi','intensity_folder':'Intensity animation/',
                'intensity_rp_filename':'Receiver intensity.gabe','particules_directory':'Particles/',
                'particules_filename':'particles.pbin','directivities_directory':'loudspeakers/'}
    # File locations are managed by the host rather than imported executable paths.
    sim.attrib.update(defaults)
    if method_id=='ctr':
        sim.set('pasdetemps','1');sim.set('duree_simulation','1')
        for k,v in {'direct_recepteurSOutputName':'Direct/','sabine_recepteurSOutputName':'Sabine/','eyring_recepteurSOutputName':'Eyring/'}.items():sim.set(k,v)
    dt, duration = _float(sim.get('pasdetemps', '0')), _float(sim.get('duree_simulation', '0'))
    if dt <= 0 or duration <= 0 or dt > duration or math.ceil(duration / dt) > 65535:
        raise ValidationError('Use positive duration/time step, with at most 65,535 native time bins')
    if method_id!='ctr' and _float(sim.get('rayon_recepteurp','0')) <= 0:
        raise ValidationError('Point receiver radius must be positive')
    if method_id!='ctr' and not 1 <= _float(sim.get('nbparticules','0')) <= 100000000:
        raise ValidationError('Use between 1 and 100,000,000 particles per source')
    freqs = ET.SubElement(sim, 'freq_enum')
    active = set()
    for b in method.findall('core_conf_bfreq/p'):
        value = _value(b)
        ET.SubElement(freqs, 'bfreq', freq=b.attrib['name'], docalc=value)
        if value == '1': active.add(int(b.attrib['name']))
    if not active: raise ValidationError('Select at least one band')
    environment = document.root.find('Scene/projet/atmoconfig')
    if environment is None: raise ValidationError('Missing atmospheric conditions')
    _export_scalars(environment, ET.SubElement(root, 'condition_atmospherique'))
    ET.SubElement(root, 'subdomains')
    ET.SubElement(root, 'encombrement_enum')
    from .native_regions import export_regions
    export_regions(document,root,_export_scalars,active)
    from .referenced_directivity import referenced_balloon
    sources, receivers = ET.SubElement(root, 'sources'), ET.SubElement(root, 'recepteursp')
    maps = {'sources':{},'point_receivers':{},'surface_receivers':{},'fitting_zones':{e.native_key:e.ref.entity_id for e in document.entities(EntityKind.FITTING_ZONE)},'volumes':{e.native_key:e.ref.entity_id for e in document.entities(EntityKind.VOLUME)}}
    for kind, container, tag, mapping in [(EntityKind.SOURCE,sources,'source','sources'),
                                         (EntityKind.POINT_RECEIVER,receivers,'recepteur_ponctuel','point_receivers')]:
        for e in document.entities(kind):
            chosen=source_ids if kind==EntityKind.SOURCE else receiver_ids
            if chosen is not None and e.ref.entity_id not in chosen:continue
            live = document.node_for(e.ref.entity_id)
            enabled = live.find("prop/p[@name='enable']")
            if enabled is not None and _value(enabled) == '0': continue
            native = ET.SubElement(container, tag, id=e.native_key,
                                   name=_safe_label(e.label)+'-'+e.native_key)
            _export_scalars(live, native)
            if kind == EntityKind.SOURCE and native.get('directivite') == '5':
                filename,_=referenced_balloon(document,live,active)
                native.set('directivity_file',filename)
                if sum(_float(native.get(a,'0'))**2 for a in 'uvw')<1e-12: raise ValidationError('Balloon source needs a nonzero aiming vector')
            if kind == EntityKind.POINT_RECEIVER:
                target=live.get('{urn:isimpa:workbench:1}orientation_target')
                if target and target not in document._nodes:raise ValidationError(e.label+': linked source was removed; repair or detach its orientation')
                native.set('lbl', native.get('name'))
            levels = spectrum(document, e, active)
            if not active <= levels.keys(): raise ValidationError('Source spectrum lacks selected bands')
            # Native readers align these explicit frequencies with the method axis.
            # Keep genuine source availability; do not invent inactive band values.
            for f, db in sorted(levels.items()): ET.SubElement(native, 'bfreq', freq=str(f), db=repr(db))
            if kind==EntityKind.SOURCE:
                from .source_processing import channel
                native.set('delay',repr(float(native.get('delay','0'))+channel(document,e.ref.entity_id)['delayMs']/1000))
            maps[mapping][e.native_key] = e.ref.entity_id
    if not maps['sources']: raise ValidationError('Activate at least one source')
    rs = ET.SubElement(root, 'recepteurss')
    face_receivers = {}
    from .native_surface_state import active_geometry
    geometry = active_geometry(document)
    indexes = {(f.group_index, f.face_index): i for i, f in enumerate(geometry.faces)}
    for e in document.entities(EntityKind.SURFACE_RECEIVER):
        if receiver_ids is not None and e.ref.entity_id not in receiver_ids:continue
        live = document.node_for(e.ref.entity_id)
        enabled = live.find("prop/p[@name='enabled']")
        if enabled is not None and _value(enabled) == '0': continue
        maps['surface_receivers'][e.native_key] = e.ref.entity_id
        if live.tag == 'recepteurscoupe':
            n = ET.SubElement(rs, 'recepteur_surfacique_coupe', id=e.native_key, name=e.label)
            for point, prefix in [('verta','a'),('vertb','b'),('vertc','c')]:
                for axis in 'xyz': n.set(prefix+axis, _value(live.find(f"position[@name='{point}']/p[@name='{axis}']")))
            _export_scalars(live, n)
            polygon=live.get('{urn:isimpa:workbench:1}mapping_polygon')
            if polygon:
                from .mapping_polygon import cover_rectangle
                points=json.loads(polygon);cover_rectangle(points)
                metadata=root.find('workbench_mapping')
                if metadata is None:metadata=ET.SubElement(root,'workbench_mapping')
                area_metadata=ET.SubElement(metadata,'area',id=e.native_key,polygon=polygon,holes=live.get('{urn:isimpa:workbench:1}mapping_holes','[]'),group=live.get('{urn:isimpa:workbench:1}group_path',''))
                from .polygon_sampling import estimator,ESTIMATOR,cells,write_config
                if estimator(live)==ESTIMATOR and method_id=='spps':
                    a,b,c=[[float(n.get(p+axis))for axis in 'xyz']for p in 'abc']
                    write_config(n,area_metadata,cells(points,json.loads(area_metadata.get('holes')),a,b,c,float(n.get('resolution'))))
                elif method_id!='spps':
                    area_metadata.set('estimator','classical-cover-grid-clipped-v1')
            a,b,c = [[float(n.get(p+axis)) for axis in 'xyz'] for p in 'abc']
            u,v = ([a[i]-b[i] for i in range(3)],[c[i]-b[i] for i in range(3)])
            cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
            if sum(x*x for x in cross)<1e-12:raise ValidationError('Mapping vertices must span a plane')
            if _float(n.get('resolution', '0')) <= 0: raise ValidationError('Mapping resolution must be positive')
        elif live.tag == 'recepteurs':
            ET.SubElement(rs, 'recepteur_surfacique', id=e.native_key, name=e.label)
            for gr in live.iter('gr'):
                if gr.get('facesFile'):
                    for pair in read_face_group(document.working_member(gr.get('facesFile'))):
                        if pair not in indexes: raise ValidationError('Mapping surface references a missing face')
                        i = indexes[pair]
                        if i in face_receivers: raise ValidationError('Overlapping scene receivers need separate runs')
                        face_receivers[i] = int(e.native_key)
    if not maps['point_receivers'] and not maps['surface_receivers']: raise ValidationError('Create at least one receiver')
    materials = {m.native_key:m for m in document.materials()}
    used = set()
    assignments = []
    for f in geometry.faces:
        prop = document.node_for(f.entity_id).find("p[@name='idmat']") if f.entity_id else None
        mid = _value(prop) if prop is not None else '0'
        if mid not in materials:
            name = document.entity(f.entity_id).label if f.entity_id else 'Surface'
            raise ValidationError(name + ': assign a material before calculating.')
        assignments.append(int(mid)); used.add(mid)
    mat = ET.SubElement(root, 'surface_absorption_enum')
    for mid in sorted(used):
        definition = _material_definition(document, materials[mid])
        if not active <= {int(n.get('freq')) for n in definition}: raise ValidationError('Material lacks selected bands')
        mat.append(definition)
    if method_id=='spps':
        from .polygon_sampling import validate_sources
        validate_sources(root)
    return root, maps, assignments, face_receivers


def write_poly(geometry, path, face_receivers=None, max_receiver_area=None, holes=()):
    # Coordinate duplicates are common in legacy face groups; weld exact values only.
    vertices, lookup, remap = [], {}, []
    for v in geometry.vertices:
        if v not in lookup: lookup[v] = len(vertices); vertices.append(v)
        remap.append(lookup[v])
    import heapq
    active={};edges={};pending=[];serial=0
    def area(face):
        a,b,c=[vertices[i] for i in face];u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
        return math.sqrt(sum(x*x for x in (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])))/2
    def edge_keys(face):return [tuple(sorted((face[i],face[(i+1)%3]))) for i in range(3)]
    def add(marker,face):
        nonlocal serial
        identity=serial;serial+=1;active[identity]=(marker,face)
        for edge in edge_keys(face):edges.setdefault(edge,set()).add(identity)
        if max_receiver_area and marker-1 in (face_receivers or {}) and area(face)>max_receiver_area*(1+1e-9):heapq.heappush(pending,(-area(face),identity))
    from .native_regions import conforming_facets
    for marker,triangle in conforming_facets(geometry):
        face=[]
        for p in triangle:
            p=tuple(p)
            if p not in lookup:lookup[p]=len(vertices);vertices.append(p)
            face.append(lookup[p])
        face=tuple(face)
        if len(set(face))!=3 or area(face)<1e-14:raise ValidationError('Degenerate acoustic triangle')
        add(marker,face)
    while pending:
        _,identity=heapq.heappop(pending)
        if identity not in active:continue
        marker,face=active[identity]
        edge=max(edge_keys(face),key=lambda e:sum((vertices[e[0]][i]-vertices[e[1]][i])**2 for i in range(3)))
        midpoint=tuple((vertices[edge[0]][i]+vertices[edge[1]][i])/2 for i in range(3))
        if midpoint not in lookup:lookup[midpoint]=len(vertices);vertices.append(midpoint)
        middle=lookup[midpoint]
        # Split every incident triangle, including neighboring walls: no hanging
        # nodes/T-junctions are introduced into the PLC by receiver refinement.
        for other in list(edges[edge]):
            original,triangle=active.pop(other)
            for k in edge_keys(triangle):
                edges[k].remove(other)
                if not edges[k]:del edges[k]
            for i in range(3):
                u,v,w=triangle[i],triangle[(i+1)%3],triangle[(i+2)%3]
                if tuple(sorted((u,v)))==edge:break
            add(original,(u,middle,w));add(original,(middle,v,w))
        if len(active)>1000000:raise ValidationError('Receiver area constraint exceeds one million export facets')
    facets=[active[k] for k in sorted(active)]
    lines = [f'{len(vertices)} 3 0 0']
    lines += [f'{i+1} {x:.17g} {y:.17g} {z:.17g}' for i,(x,y,z) in enumerate(vertices)]
    lines.append(f'{len(facets)} 1')
    for marker,face in facets:lines += [f'1 0 {marker}', '3 '+' '.join(str(v+1) for v in face)]
    lines.append(str(len(holes)))
    lines += [f'{i+1} '+ ' '.join(format(v,'.17g') for v in point) for i,point in enumerate(holes)]
    lines.append('0')
    path.write_text('\n'.join(lines)+'\n')


def _rows(path):
    with path.open() as stream:
        for line in stream:
            fields = line.split('#')[0].split()
            if fields: yield fields


def convert_mesh(stem, assignments, face_receivers, original_geometry, fitting_ids=None, regions=None):
    rows = iter(_rows(Path(str(stem)+'.node'))); header = next(rows)
    nodes = [None]*int(header[0]); first = None
    if header[1] != '3': raise ValidationError('TetGen returned non-3D coordinates')
    for row in rows:
        if first is None: first = int(row[0])
        nodes[int(row[0])-first] = tuple(_float(v) for v in row[1:4])
    if any(p is None for p in nodes): raise ValidationError('Incomplete TetGen node array')
    faces = {}; core_faces = []; origins = []
    rows = iter(_rows(Path(str(stem)+'.face'))); next(rows)
    for row in rows:
        marker = int(row[4])
        if marker > 0:
            origin = marker-1
            if origin >= len(assignments): raise ValidationError('TetGen facet marker escaped source geometry')
            from .native_regions import CONSTRAINT_ONLY
            if fitting_ids and fitting_ids[origin] == CONSTRAINT_ONLY:
                continue
            tri = tuple(int(v)-first for v in row[1:4]); key = tuple(sorted(tri))
            def normal(points):
                a,b,c=points;u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
                return (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
            original=original_geometry.faces[origin]
            n1=normal([original_geometry.vertices[i] for i in original.vertices]);n2=normal([nodes[i] for i in tri])
            # TetGen face output does not retain source winding. Native receivers
            # and one-sided materials require the original acoustic orientation.
            if sum(a*b for a,b in zip(n1,n2))<0:tri=(tri[0],tri[2],tri[1])
            faces[key] = len(core_faces)
            core_faces.append((*tri, assignments[origin], face_receivers.get(origin,-1),fitting_ids[origin] if fitting_ids else -1)); origins.append(origin)
    rows = iter(_rows(Path(str(stem)+'.ele'))); header = next(rows)
    if header[1] != '4': raise ValidationError('Only linear tetrahedra are supported')
    elements = list(rows)
    neighbors = list(_rows(Path(str(stem)+'.neigh')))[1:]
    if len(elements) != int(header[0]) or len(neighbors) != len(elements): raise ValidationError('Incomplete tetrahedra/neighbors')
    tet_first = int(elements[0][0]); tetra = bytearray(struct.pack('<II',len(elements),len(nodes)))
    tetra.extend(b''.join(struct.pack('<3f',*p) for p in nodes))
    volume = 0.
    for row, neighbor in zip(elements,neighbors):
        if row[0] != neighbor[0]: raise ValidationError('TetGen neighbor order mismatch')
        a,b,c,d = [int(v)-first for v in row[1:5]]
        from .native_regions import tetra_id
        centre=[sum(nodes[i][k] for i in (a,b,c,d))/4 for k in range(3)]
        tetra.extend(struct.pack('<5i',a,b,c,d,tetra_id(centre,regions or [])))
        for tri, n in zip([(b,d,c),(c,d,a),(a,d,b),(b,c,a)],neighbor[1:5]):
            mark = faces.get(tuple(sorted(tri)),-1); n = int(n)
            if n < 0 and mark < 0: raise ValidationError('Mesh has an unassigned exterior face; check enclosure')
            tetra.extend(struct.pack('<5i',*tri,mark,n-tet_first if n>=0 else -2))
        pa,pb,pc,pd = (nodes[i] for i in (a,b,c,d))
        u,v,w = ([pb[i]-pa[i] for i in range(3)],[pc[i]-pa[i] for i in range(3)],[pd[i]-pa[i] for i in range(3)])
        volume += abs(u[0]*(v[1]*w[2]-v[2]*w[1])-u[1]*(v[0]*w[2]-v[2]*w[0])+u[2]*(v[0]*w[1]-v[1]*w[0]))/6
    vertex_block = struct.pack('<I',len(nodes))+b''.join(struct.pack('<3f',*p) for p in nodes)
    group = b'Current geometry'.ljust(256,b'\0')+struct.pack('<I',len(core_faces))+b''.join(struct.pack('<4I2i',*f) for f in core_faces)
    offset = 8+12+len(vertex_block)
    core = struct.pack('<IIH2xII',1,0,0,0,offset)+vertex_block+struct.pack('<H2xII',1,0,0)+group
    return core, bytes(tetra), {'nodes':len(nodes),'tetrahedra':len(elements),'surfaceTriangles':len(core_faces),'volumeM3':volume,'sourceFaceIndices':origins}


def prepare_fresh(document, executable, storage_root, mesher, *, source_ids=None, receiver_ids=None, method_id='spps'):
    executable, mesher = Path(executable).resolve(), Path(mesher).resolve()
    for p in (executable,mesher):
        if not p.is_file() or not os.access(p,os.X_OK): raise ValidationError('Native executable is unavailable: '+str(p))
    config,maps,assignments,face_receivers = export_config(document,method_id=method_id,source_ids=source_ids,receiver_ids=receiver_ids)
    if method_id=='spps':
        from .polygon_sampling import require_engine
        require_engine(config,executable)
    run_id,created = str(uuid.uuid4()),_now()
    directory = Path(storage_root).resolve()/run_id; directory.mkdir(parents=True)
    # Failed preparation remains an inspectable private diagnostic, never a successful run.
    (directory/'logs').mkdir(); (directory/'engine').mkdir(); (directory/'meshing').mkdir()
    frozen_exe = directory/'engine'/executable.name; shutil.copy2(executable,frozen_exe)
    frozen_mesher = directory/'engine'/mesher.name; shutil.copy2(mesher,frozen_mesher)
    from .referenced_directivity import referenced_balloon
    active={int(n.get('freq')) for n in config.findall('simulation/freq_enum/bfreq') if n.get('docalc')=='1'}
    for entity in document.entities(EntityKind.SOURCE):
        if source_ids is not None and entity.ref.entity_id not in source_ids:continue
        source=document.node_for(entity.ref.entity_id)
        enabled=source.find("prop/p[@name='enable']");direction=source.find("prop/p[@name='directivite']")
        if enabled is not None and _value(enabled)=='0': continue
        if direction is not None and _value(direction)=='5':
            filename,data=referenced_balloon(document,source,active)
            (directory/'loudspeakers').mkdir(exist_ok=True)
            (directory/'loudspeakers'/filename).write_bytes(data)
    poly = directory/'meshing'/'scene.poly'
    method = _method(document.root,method_id); mesh = method.find('mesh_conf')
    def option(key,default):
        n = mesh.find(f"p[@name='{key}']") if mesh is not None else None
        return _value(n) if n is not None else default
    args = [str(frozen_mesher),'-pq'+str(_float(option('minratio','2'))),'-A','-n','-f']
    if option('ismaxvol','0') == '1': args.append('-a'+str(_float(option('maxvol','100'))))
    max_area=None
    if option('isareaconstraint','0') == '1' and face_receivers:
        area=_float(option('constraintrecepteurss','1'))
        if area<=0:raise ValidationError('Surface receiver mesh-area constraint must be positive')
        max_area=area
        poly.with_suffix('.var').write_text(str(len(face_receivers))+'\n'+'\n'.join(f'{i+1} {face+1} {area}' for i,face in enumerate(sorted(face_receivers)))+'\n0\n')
    from .native_regions import augmented
    geometry,assignments,fitting_ids,regions=augmented(document,assignments)
    from .native_air import solid_seeds, preparation_metadata
    holes=solid_seeds(document)
    write_poly(geometry,poly,face_receivers,max_area,holes)
    # Shell/additional command text is never executed. Explicit supported controls only.
    extra=option('appendparams','').strip()
    import shlex,re
    for token in shlex.split(extra+' '+option('userdefineparams','')):
        if not re.fullmatch(r'-[A-Za-z0-9.+,:-]+',token):raise ValidationError('TetGen options must be option tokens, without shell syntax or file paths')
        args.append(token)
    args.append(str(poly))
    with (directory/'logs'/'meshing.log').open('wb') as log:
        result = subprocess.run(args,cwd=directory,stdout=log,stderr=subprocess.STDOUT,timeout=120,env={**os.environ,'LANG':'C','LC_ALL':'C'})
    if result.returncode: raise ValidationError('TetGen could not mesh the current geometry; see '+str(directory/'logs/meshing.log'))
    core,tetra,summary = convert_mesh(directory/'meshing'/'scene.1',assignments,face_receivers,geometry,fitting_ids,regions)
    (directory/'mesh.cbin').write_bytes(core); (directory/'tetramesh.mbin').write_bytes(tetra)
    summary.update(strategy='fresh_tetgen',mesherSha256=_hash(frozen_mesher),settings=args[1:-1],geometryCorrection='none; current geometry unchanged',airRegionPolicy='nested-shells-v1',excludedSolidRegions=len(holes),airRegions=preparation_metadata(document))
    _write_json(directory/'preparation.json',summary)
    maps.update(project_id=document.project_id,scenario_id=document.scenario_id)
    _write_json(directory/'entity-map.json',maps)
    config.set('workingdirectory',str(directory)+os.sep)
    (directory/'config.xml').write_bytes(ET.tostring(config,encoding='utf-8',xml_declaration=True))
    (directory/'project.xml').write_bytes(document.project_xml());(directory/'original-project.xml').write_bytes(document.original_project_xml())
    shutil.copyfile(Path(__file__).with_name('process_runner.py'),directory/'process_runner.py')
    runtime = _runtime(executable); _write_json(directory/'runtime.json',runtime)
    runtime_id = __import__('hashlib').sha256(json.dumps(runtime,sort_keys=True).encode()).hexdigest()
    artifacts = tuple(ArtifactRecord(p.relative_to(directory).as_posix(),_hash(p),p.stat().st_size)
                      for p in sorted(directory.rglob('*')) if p.is_file() and 'logs' not in p.parts)
    expected = _expected(config,method_id)
    snapshot = RunSnapshot(run_id,document.project_id,document.scenario_id,directory,method_id,frozen_exe,_hash(frozen_exe),artifacts,expected,created,'captured; fresh TetGen mesh',runtime_id)
    _write_json(directory/'snapshot.json',{'schema_version':1,'run_id':run_id,'project_id':document.project_id,'scenario_id':document.scenario_id,'method_id':method_id,'created_at':created,'executable':frozen_exe.relative_to(directory).as_posix(),'executable_sha256':snapshot.executable_sha256,'original_executable':str(executable),'runtime_identity':runtime_id,'artifacts':[asdict(a) for a in artifacts],'expected_outputs':expected,'recipe':'fresh-current-project','preparation_scope':'fresh_tetgen'})
    p = directory/'snapshot.json';snapshot = RunSnapshot(**{**snapshot.__dict__,'artifacts':artifacts+(ArtifactRecord(p.name,_hash(p),p.stat().st_size),)})
    for a in snapshot.artifacts:
        p = directory/a.relative_path;p.chmod(p.stat().st_mode & ~0o222)
    return snapshot,(ProcessStage(JobState.RUNNING,(str(frozen_exe),str(directory/'config.xml')),expected),)
