#!/usr/bin/env python3
"""Import DXF groups and receiving areas into a separate native project copy."""
from pathlib import Path
import argparse,json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src/workbench'))
from isimpa_workbench.model import ProjectDocument
from isimpa_workbench.cad_layout import preview_layout,apply_layout

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',required=True,type=Path);p.add_argument('--dxf',required=True,type=Path);p.add_argument('--output',type=Path);p.add_argument('--spacing',type=float,default=.5);a=p.parse_args()
 doc=ProjectDocument.open(a.project);data=a.dxf.read_bytes()
 if a.output:
  report=apply_layout(doc,data,a.spacing)
  if a.output.suffix.lower() not in ('.isimpa','.proj'):raise SystemExit('Choose .isimpa for the saved study')
  if a.output.suffix.lower()=='.proj':
   from isimpa_workbench.legacy_export import compatibility
   review=compatibility(doc)
   if not review['compatible']:raise SystemExit('Use .isimpa: '+'; '.join(review['blockers']))
  doc._original_imports=[{'name':a.project.name,'role':'legacy_input','data':a.project.read_bytes()}] if doc.container_format=='legacy_proj' else doc._original_imports
  doc.save_copy(a.output)
 else:report=preview_layout(doc,data)[2]
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
