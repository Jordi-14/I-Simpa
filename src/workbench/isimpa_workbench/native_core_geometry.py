"""Read formatCoreBIN 1.0 geometry without applying scene/display transforms.

Layout: src/lib_interface/input_output/bin.cpp, binaryHeader/Node/Face.
Only the documented vertex/group nodes are accepted; acoustic assignments are
native identifiers, never looked up against the currently edited model.
"""
import math
import struct
from .contracts import ValidationError


def read(data):
    if len(data)<20 or len(data)>128*1024**2:raise ValidationError('Core BIN geometry must be between 20 bytes and 128 MiB')
    if struct.unpack_from('<II',data)!=(1,0):raise ValidationError('Only native core BIN geometry version 1.0 is supported')
    vertices=None;faces=[];offset=8;groups=[]
    while offset<len(data):
        if offset+12>len(data):raise ValidationError('Truncated core BIN node')
        kind,child,next_node=struct.unpack_from('<H2xII',data,offset);body=offset+12
        if child:raise ValidationError('Nested core BIN nodes are unsupported')
        if kind==0:
            if vertices is not None or body+4>len(data):raise ValidationError('Missing or repeated core BIN vertex block')
            count,=struct.unpack_from('<I',data,body);end=body+4+count*12
            if count>2_000_000 or end>len(data):raise ValidationError('Invalid core BIN vertex count')
            vertices=tuple(struct.iter_unpack('<3f',data[body+4:end]))
            if any(not math.isfinite(v) for p in vertices for v in p):raise ValidationError('Non-finite core BIN position')
        elif kind==1:
            if vertices is None or body+260>len(data):raise ValidationError('Core BIN group has no complete vertex/header block')
            name=data[body:body+255].split(b'\0',1)[0].decode('utf-8',errors='replace');count,=struct.unpack_from('<I',data,body+256);end=body+260+count*24
            if len(faces)+count>2_000_000 or end>len(data):raise ValidationError('Invalid core BIN face count')
            group=len(groups);groups.append(name)
            for record in struct.iter_unpack('<4I2i',data[body+260:end]):
                if any(i>=len(vertices) for i in record[:3]):raise ValidationError('Core BIN face refers to an absent vertex')
                faces.append((*record,group))
        else:raise ValidationError(f'Unsupported core BIN node type {kind}')
        # The historical C++ exporter wrote a relative next-node size. Its
        # importer consumes contiguous blocks in that case; current captures
        # write the absolute boundary. Accept exactly those two recorded forms.
        if next_node not in (0,end,end-offset):raise ValidationError('Core BIN node boundary does not match its recorded count')
        if not next_node:
            if end!=len(data):raise ValidationError('Unaccounted trailing core BIN bytes')
            offset=end
        else:
            if end>=len(data):raise ValidationError('Core BIN next node is absent')
            offset=end
    if not vertices or not faces:raise ValidationError('Core BIN contains no captured triangle geometry')
    return {'vertices':vertices,'faces':tuple(faces),'groups':tuple(groups)}
