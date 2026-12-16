import sys,unittest,xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/workbench'))
from isimpa_workbench.referenced_directivity import balloon_bands,referenced_balloon
from isimpa_workbench.contracts import ValidationError

def asset(bands=(500,1000)):
 return ('\n'.join('"Frequency",'+str(f)+',"Hz"\n'+'\n'.join('"'+str(phi)+'",'+','.join([str(f/1000)]*37) for phi in range(0,361,5)) for f in bands)+'\n').encode()
class Document:
 def __init__(self):
  self.root=ET.fromstring('<root><userdirectivities><directivities iddirectivity="2"><p name="file" value="test.txt"/></directivities></userdirectivities></root>');self.data=asset()
 def application_library_xml(self):return None
 def member(self,name):
  if name!='loudspeaker/test.txt':raise KeyError(name)
  return self.data
class DirectivityTests(unittest.TestCase):
 def setUp(self):self.doc=Document();self.source=ET.fromstring('<source><prop><p name="iddirectivity" value="2"/></prop></source>')
 def test_exact_capture_and_requested_bands(self):
  filename,data=referenced_balloon(self.doc,self.source,{500,1000});self.assertTrue(filename.startswith('directivity-'));self.assertEqual(data,self.doc.data);self.assertEqual(balloon_bands(data),{500,1000})
 def test_missing_band_never_extrapolates(self):
  with self.assertRaises(ValidationError):referenced_balloon(self.doc,self.source,{2000})
 def test_missing_or_ambiguous_reference(self):
  self.source.find('prop/p').set('value','99')
  with self.assertRaises(ValidationError):referenced_balloon(self.doc,self.source,{500})
  self.source.find('prop/p').set('value','2');self.doc.root.find('userdirectivities').append(ET.fromstring('<directivities iddirectivity="2"/>'))
  with self.assertRaises(ValidationError):referenced_balloon(self.doc,self.source,{500})
 def test_paths_stay_in_captured_archive(self):
  for filename in ['../escape.txt','/tmp/file.txt','C:\\file.txt','missing.txt']:
   self.doc.root.find('.//p').set('value',filename)
   with self.assertRaises(ValidationError):referenced_balloon(self.doc,self.source,{500})
 def test_partial_and_nonfinite_tables_rejected(self):
  with self.assertRaises(ValidationError):balloon_bands(asset().replace(b'"360",',b'"355",',1))
  with self.assertRaises(ValidationError):balloon_bands(asset().replace(b'0.5',b'nan',1))
 def test_azimuth_seam_and_poles(self):
  lines=asset().decode().splitlines();i=next(i for i,s in enumerate(lines) if s.startswith('"360",'));cells=lines[i].split(',');cells[8]='1';lines[i]=','.join(cells)
  with self.assertRaises(ValidationError):balloon_bands('\n'.join(lines).encode())
if __name__=='__main__':unittest.main()
