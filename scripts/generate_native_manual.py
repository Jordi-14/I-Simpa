#!/usr/bin/env python3
"""Bundle the original menu reference as offline text, with no external fetch."""
from pathlib import Path
import json,re
ROOT=Path(__file__).resolve().parents[1];docs=[]
for file in sorted((ROOT/'Docs').glob('menu*.rst')):
 lines=file.read_text().splitlines();clean=[]
 for line in lines:
  if line.strip().startswith(('.. image::','.. figure::','.. _',':align:',':width:')):continue
  clean.append(line.replace(':ref:','').replace('``',''))
 docs.append({'id':file.stem,'title':next((s.strip() for s in clean if s.strip() and not re.fullmatch(r'[-=*~#]+',s.strip())),file.stem),'text':'\n'.join(clean)})
(ROOT/'src/workbench-web/src/native-manual.generated.ts').write_text('// Generated from the project\'s legacy menu documentation.\nexport const nativeManual='+json.dumps(docs,ensure_ascii=False)+' as const;\n')
print({'offlineChapters':len(docs)})
