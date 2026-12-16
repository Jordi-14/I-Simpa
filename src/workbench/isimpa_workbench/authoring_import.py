"""Bounded, explicit native input import paths; no proprietary model guessing."""
import csv,io,math,hashlib,copy,xml.etree.ElementTree as ET
from .contracts import ValidationError,EditCommand,EntityKind
from .authoring import create_entities,allocator,register,unregister,group_name
from .referenced_directivity import balloon_bands
from .model import NS
WB='{'+NS+'}'
UNITS={'m':1.,'mm':.001,'cm':.01,'ft':.3048,'in':.0254}

def source_layout(data,units='m'):
 if len(data)>8*1024*1024:raise ValidationError('Source layout exceeds 8 MiB')
 if units not in UNITS:raise ValidationError('Choose supported source coordinate units')
 try:text=data.decode('utf-8-sig')
 except UnicodeDecodeError as e:raise ValidationError('Use a UTF-8 CSV source layout') from e
 first=text.splitlines()[0] if text.strip() else '';delimiter='\t' if '\t' in first else ';' if ';' in first else ','
 reader=csv.DictReader(io.StringIO(text),delimiter=delimiter)
 if not reader.fieldnames or not {'name','x','y','z'}<=set(reader.fieldnames):raise ValidationError('CSV requires name,x,y,z columns')
 specs=[]
 def numeric(row,key,default):
  raw=row.get(key,'');raw=raw.strip() if raw else ''
  try:value=float(raw.replace(',','.')) if raw else default
  except ValueError as e:raise ValidationError('Invalid source value in '+key) from e
  if not math.isfinite(value):raise ValidationError('Non-finite source '+key)
  return value
 for i,row in enumerate(reader,2):
  if not any(row.values()):continue
  if len(specs)>=200:raise ValidationError('Import at most 200 sources per file')
  if numeric(row,'roll',0)!=0:raise ValidationError('Source roll is not supported by this native directivity adapter')
  kind=(row.get('directivity') or 'omni').strip().lower();kinds={'omni':'0','omnidirectional':'0','unidirectional':'1','xy':'2','yz':'3','xz':'4','0':'0','1':'1','2':'2','3':'3','4':'4'}
  if kind not in kinds:raise ValidationError('Unknown directivity at row '+str(i)+'; attach a native balloon to the created source instead')
  xyz=[numeric(row,k,float('nan'))*UNITS[units] for k in 'xyz']
  specs.append({'name':(row.get('name') or '').strip(),'positionM':xyz,'group':(row.get('group') or '').strip(),'azimuthDeg':numeric(row,'horizontal',0),'elevationDeg':numeric(row,'vertical',0),'powerDb':numeric(row,'lw_db',90)+numeric(row,'trim_db',0),'delayS':numeric(row,'delay_ms',0)/1000,'directivity':kinds[kind],'spectrumId':'0'})
 if not specs:raise ValidationError('No sources found')
 return specs

def import_sources(doc,data,units='m',filename='sources.csv'):
 specs=source_layout(data,units);path=doc.base_prefix+'workbench/source-imports/'+hashlib.sha256(data).hexdigest()+'.csv'
 return create_entities(doc,'source',specs,{path:data},'Import sources')

def attach_balloon(doc,eid,data,name):
 entity=doc.entity(eid)
 if doc.read_only or entity.ref.kind!=EntityKind.SOURCE:raise ValidationError('Choose an editable source')
 bands=balloon_bands(data);fresh=allocator(doc);parent=doc.root.find('Scene/projet/bdd/directivities/userdirectivities')
 if parent is None:raise ValidationError('No native user directivity container')
 native=max([int(n.get('iddirectivity','0')) for n in doc.root.iter('directivities')]+[1000])+1
 asset=hashlib.sha256(data).hexdigest()+'.txt';path=doc.base_prefix+'loudspeaker/'+asset
 n=ET.Element('directivities',name=name,eid='108',iddirectivity=str(native));ET.SubElement(n,'p',name='file',eid='20',label='File',textValue=asset);fresh(n,False)
 source=doc.node_for(eid);ref=source.find("prop/p[@name='iddirectivity']");mode=source.find("prop/p[@name='directivite']");before=(ref.get('value'),mode.get('choice'));oldasset=doc._extension_assets.get(path)
 def apply():parent.append(n);register(doc,n,parent);doc._extension_assets[path]=data;ref.set('value',str(native));mode.set('choice','5')
 def undo():
  parent.remove(n);unregister(doc,n);ref.set('value',before[0]);mode.set('choice',before[1])
  if oldasset is None:doc._extension_assets.pop(path,None)
  else:doc._extension_assets[path]=oldasset
 doc.commands.execute(EditCommand('Import source directivity',apply,undo));return sorted(bands)

def attach_spectrum(doc,eid,data,name):
 if doc.read_only or doc.entity(eid).ref.kind not in (EntityKind.SOURCE,EntityKind.POINT_RECEIVER):raise ValidationError('Choose an editable source')
 if len(data)>8*1024*1024:raise ValidationError('Spectrum file exceeds 8 MiB')
 try:text=data.decode('utf-8-sig')
 except UnicodeDecodeError as e:raise ValidationError('Use a UTF-8 spectrum CSV') from e
 first=text.splitlines()[0] if text.strip() else '';delimiter='\t' if '\t' in first else ';' if ';' in first else ',';reader=csv.DictReader(io.StringIO(text),delimiter=delimiter)
 headers=reader.fieldnames or [];fkey=next((k for k in ('frequency_hz','frequency','hz') if k in headers),None);pkey=next((k for k in ('lw_db','power_db','db') if k in headers),None)
 if not fkey or not pkey:raise ValidationError('Spectrum CSV requires frequency_hz,lw_db columns')
 source=doc.node_for(eid);old=source.find('spectre');allowed={int(n.get('name')) for n in doc.root.findall('Core/spps/core_conf_bfreq/p') if n.get('name','').isdigit()};levels={}
 for row in reader:
  if not any(row.values()):continue
  try:f=float(row[fkey].replace(',','.'));db=float(row[pkey].replace(',','.'))
  except (ValueError,AttributeError) as e:raise ValidationError('Invalid spectrum number') from e
  if not f.is_integer() or int(f) not in allowed or int(f) in levels or not math.isfinite(db) or not -300<=db<=200:raise ValidationError('Use distinct native frequency bands with finite Lw values from −300 to 200 dB')
  levels[int(f)]=db
 if not levels:raise ValidationError('Spectrum has no band data')
 peak=max(levels.values());total=peak+10*math.log10(sum(10**((v-peak)/10) for v in levels.values()))
 if total>200:raise ValidationError('Total sound power exceeds 200 dB')
 fresh=allocator(doc);parent=doc.root.find('Scene/projet/bdd/spectrums/userspectre')
 if parent is None:raise ValidationError('Missing native spectrum container')
 sid=max([int(n.get('idspectre','0')) for n in doc.root.iter('frequences')]+[1000])+1
 definition=ET.Element('frequences',name=name,eid='46',idspectre=str(sid))
 for f,db in sorted(levels.items()):row=ET.SubElement(definition,'p',name=str(f),eid='51',label=str(f)+' Hz');ET.SubElement(row,'p',name='db',eid='25',label='dB',value=repr(db))
 fresh(definition,False);new=copy.deepcopy(old)
 from .authoring import template
 for f in levels:
  if new.find(f"p[@name='{f}']") is None:
   row=template('source').find(f"spectre/p[@name='{f}']")
   if row is None:raise ValidationError('The source band has no native property definition')
   new.append(copy.deepcopy(row))
 fresh(new,False);new.set('idspectre',str(sid));new.set('typespectre','46');selector=new.find("p[@name='idspectre']")
 if selector is not None:new.remove(selector)
 weighted=[]
 for row in list(new):
  if not row.get('name','').isdigit():continue
  f=int(row.get('name'))
  if f not in levels:new.remove(row);continue
  before=float(row.find("p[@name='db']").get('value'));a=float(row.find("p[@name='dba']").get('value'))-before;v=levels[f];weighted.append(v+a)
  for key,val in [('db',v),('lw',v),('dba',v+a),('att',0)]:row.find(f"p[@name='{key}']").set('value',repr(val))
 wp=max(weighted);wa=wp+10*math.log10(sum(10**((v-wp)/10) for v in weighted))
 for key,val in [('lw',total),('db',total),('dba',wa),('att',0)]:new.find(f"p[@name='cumul']/p[@name='{key}']").set('value',repr(val))
 path=doc.base_prefix+'workbench/source-imports/'+hashlib.sha256(data).hexdigest()+'.csv';previous=doc._extension_assets.get(path);index=list(source).index(old)
 def apply():parent.append(definition);register(doc,definition,parent);source.remove(old);unregister(doc,old);source.insert(index,new);register(doc,new,source);doc._extension_assets[path]=data
 def undo():
  parent.remove(definition);unregister(doc,definition);source.remove(new);unregister(doc,new);source.insert(index,old);register(doc,old,source)
  if previous is None:doc._extension_assets.pop(path,None)
  else:doc._extension_assets[path]=previous
 doc.commands.execute(EditCommand('Import sound power spectrum',apply,undo));return sorted(levels)
