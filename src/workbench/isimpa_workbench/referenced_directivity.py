"""Resolve captured native balloon references; never substitute an omni source."""
import csv
import hashlib
import io
import math
from pathlib import PurePosixPath
import xml.etree.ElementTree as ET
from .contracts import ValidationError
from .execution import _value


def balloon_bands(data):
    if len(data)>32*1024*1024: raise ValidationError('Directivity asset exceeds 32 MiB')
    try: lines=data.decode('utf-8-sig').splitlines()
    except UnicodeDecodeError as e: raise ValidationError('Directivity asset must be native UTF-8 XHN text') from e
    tables={};frequency=None
    for line in lines:
        if not line or line.startswith(';'): continue
        row=next(csv.reader([line]))
        if row and row[0]=='Frequency':
            if not line.startswith('"Frequency",') or len(row)!=3: raise ValidationError('Unsupported native directivity frequency header')
            try: f=float(row[1])
            except ValueError as e: raise ValidationError('Invalid directivity frequency') from e
            if not math.isfinite(f) or f<=0 or not f.is_integer() or int(f) in tables: raise ValidationError('Invalid or duplicate directivity band')
            frequency=int(f);tables[frequency]={}
        elif frequency is not None and len(row)==38:
            try: phi=float(row[0]);values=tuple(float(v) for v in row[1:])
            except ValueError as e: raise ValidationError('Invalid directivity angular row') from e
            if not math.isfinite(phi) or phi<0 or phi>360 or phi%5 or phi in tables[frequency] or any(not math.isfinite(v) or abs(v)>300 for v in values): raise ValidationError('Invalid native 5-degree directivity samples')
            tables[frequency][int(phi)]=values
    if not tables: raise ValidationError('Directivity asset contains no frequency tables')
    for frequency,rows in tables.items():
        if set(rows)!=set(range(0,361,5)): raise ValidationError(f'Directivity {frequency} Hz needs a complete 5-degree grid including the 360-degree seam')
        if any(abs(a-b)>1e-7 for a,b in zip(rows[0],rows[360])): raise ValidationError('Directivity azimuth seam is not periodic')
        for values in rows.values():
            if any(abs(values[i]-rows[0][i])>1e-7 for i in [0,36]): raise ValidationError('Directivity poles vary with azimuth')
    return frozenset(tables)


def referenced_balloon(document, source, active_bands):
    ref=source.find("prop/p[@name='iddirectivity']")
    if ref is None: raise ValidationError('Balloon source has no directivity reference')
    identity=_value(ref);definitions=[]
    # Match the native distinction between project and application definitions.
    for section in document.root.iter('userdirectivities'):
        definitions.extend((n,False) for n in section.iter('directivities') if n.get('iddirectivity')==identity)
    library=document.application_library_xml()
    if library:
        for section in ET.fromstring(library).iter('appdirectivities'):
            definitions.extend((n,True) for n in section.iter('directivities') if n.get('iddirectivity')==identity)
    if len(definitions)!=1: raise ValidationError('Balloon directivity reference is missing or ambiguous: '+identity)
    definition,application=definitions[0];file=definition.find("p[@name='file']")
    filename=file.get('value',file.get('textValue','')) if file is not None else ''
    path=PurePosixPath(filename.replace('\\','/'))
    if not filename or path.is_absolute() or '..' in path.parts or ':' in filename: raise ValidationError('Unsafe directivity asset reference')
    try: data=document.application_asset('Directivities/'+str(path)) if application else getattr(document,'working_member',document.member)('loudspeaker/'+str(path))
    except KeyError as e: raise ValidationError('Referenced directivity asset is not captured: '+filename) from e
    bands=balloon_bands(data)
    if not set(active_bands)<=bands: raise ValidationError('Source directivity lacks selected bands: '+', '.join(map(str,sorted(set(active_bands)-bands))))
    return 'directivity-'+hashlib.sha256(data).hexdigest()+'.txt',data
