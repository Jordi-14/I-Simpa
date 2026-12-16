"""Read versioned native particle trajectories, including recorded LP64 layouts."""
import struct,math
from .contracts import ValidationError

def particles(data,max_records=200000):
 header=None
 for width,fmt,minimum in [(4,'<6If',28),(8,'<6Qf',52)]:
  if len(data)<minimum:continue
  n,version,hs,rs,phs,steps,dt=struct.unpack_from(fmt,data)
  if version==1 and minimum<=hs<=64 and rs==16 and phs in (8,16) and n<=10000000 and 0<dt<1000:header=(width,n,hs,rs,phs,steps,dt);break
 if header is None:raise ValidationError('Unsupported native particle version or ABI layout')
 width,n,offset,size,phs,steps,dt=header;rows=[]
 for particle in range(n):
  if offset+phs>len(data):raise ValidationError('Truncated particle header')
  count=struct.unpack_from('<I' if width==4 else '<Q',data,offset)[0];first=struct.unpack_from('<H',data,offset+width)[0];offset+=phs
  if count>(len(data)-offset)//size or first+count>steps+1:raise ValidationError('Invalid native trajectory extent')
  for i in range(count):
   x,y,z,energy=struct.unpack_from('<4f',data,offset);offset+=size
   if not all(math.isfinite(v) for v in (x,y,z,energy)):raise ValidationError('Non-finite trajectory value')
   if len(rows)<max_records:rows.append((particle,(first+i)*dt,x,y,z,energy))
 if offset!=len(data):raise ValidationError('Unaccounted particle bytes')
 return rows,dt,n,len(rows)==max_records
