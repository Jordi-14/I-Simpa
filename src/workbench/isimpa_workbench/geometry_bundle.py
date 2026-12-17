"""Bounded in-memory geometry bundles and explicit coordinate conventions."""
import io
import math
from pathlib import PurePosixPath
import zipfile
from .contracts import ValidationError

FORMATS={'dxf','ply','stl','3ds','poly','mesh','nff','bin','asc'}


def intake(data,format,units='m',*,member=None,up='z',origin=(0,0,0),reverse=False):
    from .native_geometry_tools import decode
    format=format.lower().lstrip('.');companions={}
    if format=='zip':
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            infos=archive.infolist()
            if len(infos)>2000 or sum(i.file_size for i in infos)>128*1024**2:raise ValidationError('Geometry bundle exceeds 2,000 files or 128 MiB expanded')
            for info in infos:
                path=PurePosixPath(info.filename.replace('\\','/'))
                if path.is_absolute() or '..' in path.parts or ':' in str(path) or (info.external_attr>>16)&0o170000==0o120000:raise ValidationError('Unsafe geometry bundle member')
                if not info.is_dir():companions[str(path)]=archive.read(info)
        candidates=[n for n in companions if n.rsplit('.',1)[-1].lower() in FORMATS]
        if member not in companions:
            if member:raise ValidationError('The selected bundle member is missing')
            if len(candidates)!=1:raise ValidationError('Choose one primary geometry member: '+', '.join(candidates))
            member=candidates[0]
        format=member.rsplit('.',1)[-1].lower();geometry=companions[member]
        if format not in FORMATS:raise ValidationError('Select a supported primary geometry file')
    else:geometry=data
    if format=='poly' and next((line.split('#')[0].split()[:1] for line in geometry.decode('utf-8-sig').splitlines() if line.split('#')[0].strip()),[])==['0']:
        key=str(PurePosixPath(member or 'scene.poly').with_suffix('.node'));node=companions.get(key)
        if node is None:raise ValidationError('Bundle this POLY file together with its matching .node file')
        plines=geometry.decode('utf-8-sig').splitlines();nlines=node.decode('utf-8-sig').splitlines()
        plines=[l for l in plines if l.split('#')[0].strip()];nlines=[l for l in nlines if l.split('#')[0].strip()];count=int(nlines[0].split()[0])
        if nlines[0].split()[1]!='3' or len(nlines)<count+1:raise ValidationError('Invalid companion NODE vertices')
        geometry=('\n'.join(nlines[:count+1]+plines[1:])+'\n').encode()
    rows=decode(geometry,format,units)
    for row in rows:
        appearance=row.get('appearance',{});name=appearance.get('textureName','').replace(chr(92),'/')
        if name:
            if PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts:raise ValidationError('Unsafe source texture reference')
            target=str(PurePosixPath(member or '').parent/name);matches=[k for k in companions if k.casefold()==target.casefold()]
            if len(matches)==1:appearance['textureData']=companions[matches[0]]
            else:appearance['textureUnavailable']=name

    if up not in ('x','y','z') or len(origin)!=3 or any(not math.isfinite(v) for v in origin):raise ValidationError('Use a supported up axis and finite metre origin')
    def convert(p):
        q=p if up=='z' else [p[0],-p[2],p[1]] if up=='y' else [-p[2],p[1],p[0]]
        return [q[i]+origin[i] for i in range(3)]
    for row in rows:
        row['points']=[convert(p) for p in row['points']]
        if 'trianglesM' in row:row['trianglesM']=[[convert(p) for p in tri] for tri in row['trianglesM']]
        if reverse:
            row['points'].reverse()
            if 'trianglesM' in row:row['trianglesM']=[list(reversed(t)) for t in row['trianglesM']]
            if row.get('appearance',{}).get('uvTriangles'):row['appearance']['uvTriangles']=[list(reversed(t)) for t in row['appearance']['uvTriangles']]
    if rows and rows[0].get('cadLayout'):
        for area in rows[0]['cadLayout']['areas']:
            area['points'] = [convert(point) for point in area['points']]
            if reverse:
                area['points'].reverse()
    return rows
