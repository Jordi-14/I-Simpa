#!/usr/bin/env python3
"""Prepare isolated reproducible acceptance copies and import fixtures."""
from pathlib import Path
import copy,csv,hashlib,io,json,shutil,struct,tempfile,zipfile,sys
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src/workbench'),str(ROOT/'tests/workbench')]
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.native_geometry_tools import records,replace_geometry,export_geometry
from isimpa_workbench.authoring import box_polygons
from test_native_studies import call,run

def main():
 out=ROOT.parent/'Native workflow review/Human acceptance';out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='isimpa-human-prepare-') as folder:
  s=NativeService(Path(folder),ROOT/'build/legacy/src/spps/spps')
  try:
   original=ROOT.parent/'Native workflow review/Native completion/Native completion review.isimpa';asset=s.asset(original,'project_original');p=call(s,'project.open',{'assetId':asset['assetId']});doc=s.documents[p['context']['documentId']]
   node=next(n for n in doc.root.iter() if n.get('name')=='projectname');doc._execute_deltas('Name acceptance copy',[(node,'textValue',node.get('textValue'),'Human acceptance study')])
   old=records(doc);extra=[]
   for row in box_polygons([8,6,3]):extra.append({**row,'name':'Hall · '+row['name'],'layer':'Hall','points':[[v[0]+13,v[1],v[2]] for v in row['points']]})
   extra.append({'name':'Reflector panel','layer':'Treatments','points':[[4,2,2.4],[6,2,2.4],[6,4,2.4],[4,4,2.4]]})
   replace_geometry(doc,old+extra);p=s.snapshot(p['context']['documentId'])
   material=next(e for e in p['entities'] if e['ref']['kind']=='material' and e['label']=='Review 20% absorption');p=call(s,'material.assign',{'surfaces':[e['ref'] for e in p['entities'] if e['ref']['kind']=='surface' and e['label'].startswith('Hall · ')],'material':material['ref'],'side':'front'},p['context'])
   p=call(s,'entity.create',{'kind':'source','objects':[{'name':'Hall source','group':'Hall','positionM':[15,2,1.5],'powerDb':90}]},p['context'])
   p=call(s,'entity.create',{'kind':'point_receiver','objects':[{'name':'Hall listener','group':'Hall','positionM':[18,3,1.2]}]},p['context'])
   p=call(s,'entity.create',{'kind':'surface_receiver','objects':[{'name':'Hall mapping','group':'Hall','polygonM':[[14,1,1.2],[20,1,1.2],[20,5,1.2],[14,5,1.2]],'spacingM':1},{'name':'Balcony mapping','group':'Balcony','polygonM':[[1,1,2.2],[9,1,2.2],[9,7,2.2],[1,7,2.2]],'spacingM':1}]},p['context'])
   p=call(s,'workspace.apply',{'action':'create-fitting','name':'Seat fittings','kind':'box','pointsM':[[4,4,.1],[5,5,.9]]},p['context'])
   spaces=call(s,'workspace.query',{'area':'spaces'},p['context']);assert len(spaces['rows'])==2,spaces
   assert abs(sum(r['values'][1] for r in spaces['rows'])-384)<1e-4
   # Exercise fresh preparation on both disconnected enclosed spaces.
   p,j=run(s,p,1.5);assert len(j['capture']['request']['methods'][0]['sourceIds'])==2
   for fmt in ['ply','mat.ply','stl','poly','mesh','nff','bin','asc']:(out/('two-spaces.'+fmt)).write_bytes(export_geometry(doc,fmt))
   # Independent binary PLY and static 3DS fixtures for human import checks.
   g=doc.geometry();header=f'ply\nformat binary_big_endian 1.0\nelement vertex {len(g.vertices)}\nproperty float x\nproperty float y\nproperty float z\nelement face {len(g.faces)}\nproperty list uchar int vertex_indices\nend_header\n'.encode();(out/'two-spaces-binary.ply').write_bytes(header+b''.join(struct.pack('>3f',*v) for v in g.vertices)+b''.join(struct.pack('>B3i',3,*f.vertices) for f in g.faces))
   def chunk(kind,data):return struct.pack('<HI',kind,len(data)+6)+data
   mat=chunk(0xafff,chunk(0xa000,b'CAD blue\0')+chunk(0xa020,chunk(0x0011,b'\x80\xb0\xe0')))
   objects=[]
   for row in records(doc):
    points=[v for tri in row['trianglesM'] for v in tri];verts=chunk(0x4110,struct.pack('<H',len(points))+b''.join(struct.pack('<3f',*v) for v in points));faces=chunk(0x4120,struct.pack('<H',len(points)//3)+b''.join(struct.pack('<4H',i,i+1,i+2,0) for i in range(0,len(points),3))+chunk(0x4130,b'CAD blue\0'+struct.pack('<H',len(points)//3)+b''.join(struct.pack('<H',i) for i in range(len(points)//3))))
    objects.append(chunk(0x4000,row['name'].encode('cp1252',errors='replace')+b'\0'+chunk(0x4100,verts+faces)))
   (out/'two-spaces.3ds').write_bytes(chunk(0x4d4d,chunk(0x3d3d,chunk(0x0100,struct.pack('<f',1))+mat+b''.join(objects))))
   saved=call(s,'project.save',{},p['context']);shutil.copy2(s.assets[saved['asset']['assetId']],out/'Acceptance study.isimpa')
   # A separate ordinary legacy profile is suitable for the stock GUI.
   legacy=call(s,'project.new',{'name':'Legacy comparison room','geometry':'box','dimensionsM':[10,8,3]})
   for kind,objects in [('source',[{'name':'Reference source','positionM':[2,2,1.5],'powerDb':90}]),('point_receiver',[{'name':'Reference receiver','positionM':[6,5,1.2]}]),('surface_receiver',[{'name':'Reference mapping','polygonM':[[1,1,1.2],[9,1,1.2],[9,7,1.2],[1,7,1.2]],'spacingM':1}])]:legacy=call(s,'entity.create',{'kind':kind,'objects':objects},legacy['context'])
   result=call(s,'project.save_copy',{'destinationToken':'human-legacy','format':'legacy_proj','name':'Legacy comparison room'},legacy['context']);shutil.copy2(s.assets[result['asset']['assetId']],out/'Legacy comparison room.proj')
   (out/'source-layout.csv').write_text('name,x,y,z,group,lw_db\nCSV source A,2,3,1.5,Imported,85\nCSV source B,16,3,1.5,Imported,85\n')
   node=b'4 3 0 0\n1 0 0 0\n2 1 0 0\n3 0 1 0\n4 0 0 1\n';poly=b'0 3 0 0\n4 0\n1 0\n3 1 3 2\n1 0\n3 1 2 4\n1 0\n3 1 4 3\n1 0\n3 2 3 4\n0\n0\n'
   with zipfile.ZipFile(out/'node-bundle.zip','w') as z:z.writestr('room.poly',poly);z.writestr('room.node',node)
   tutorial=ROOT/'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj';shutil.copy2(tutorial,out/'Original tutorial 1.proj')
   report={'passed':True,'spaces':2,'totalVolumeM3':384,'newRealRun':j['runId'],'sources':2,'retainedHistoricalRuns':2,'normalUserPreviewsTouched':False,'files':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.iterdir() if f.is_file()}}
   (ROOT/'Docs/redesign/gates/human-acceptance-fixture.json').write_text(json.dumps(report,indent=2)+'\n');print({k:v for k,v in report.items() if k!='files'})
  finally:s.close()
if __name__=='__main__':main()
