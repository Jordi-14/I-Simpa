#!/usr/bin/env python3
"""One exact case inventory for the human guide and browser acceptance recorder."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
ledger=json.loads((ROOT/'Docs/redesign/reviews/2026-12-03-feature-preservation.json').read_text());session=json.loads((ROOT/'Docs/redesign/acceptance/human-session.json').read_text());families=[]
for family in ledger['families']:
 families.append({'id':family['id'],'title':family['title'],'route':family['nativeRoute'],'remaining':family['remaining'],'cases':[{'id':f"{family['id']}.{i+1:02}",'label':case} for i,case in enumerate(family['requiredCases'])]})
value={**session,'families':families,'requiredCases':sum(len(f['cases']) for f in families),'approvedRemovals':[]}
(ROOT/'src/workbench-web/src/native-human-acceptance.generated.ts').write_text('// Generated from the retained feature ledger and human-session protocol.\nexport const humanAcceptance='+json.dumps(value,ensure_ascii=False)+' as const;\n')
lines=['# Human acceptance — step by step','','Date: 2026-12-03 (Europe/Madrid).','',*['- '+r for r in session['rules']],'','Record each required case as **Pass**, **Fail** or **Blocked**. Human acceptance is pending until you perform the tests. The browser recorder is in **Help → Human acceptance**. It pins observations to the served frontend hash and exports your actual observations; it never marks a case passed automatically.','']
for step in session['steps']:
 lines+=['## '+step['id']+' — '+step['title'],'','**Where:** '+step['route'],'','**Why it is here:** '+step['why'],'']
 lines += [str(i+1)+'. '+a for i,a in enumerate(step['actions'])]
 lines+=['','**Expected:**','',*['- '+e for e in step['expected']],'','**Coverage:** '+', '.join(step['families']), '']
lines+=['## Complete preservation appendix','','These '+str(value['requiredCases'])+' cases remain required. An outstanding implementation or desktop dependency is a blocked case, not an accepted removal.','']
for family in families:
 lines+=['### '+family['id']+' — '+family['title'],'','Route: '+family['route'],'','Outstanding boundary: '+family['remaining'],'',*['- [ ] '+c['id']+' — '+c['label'] for c in family['cases']],'']
(ROOT/'Docs/redesign/acceptance/human-acceptance.md').write_text('\n'.join(lines))
print({'families':len(families),'requiredCases':value['requiredCases'],'guidedSessions':len(session['steps'])})
# The workspace handoff and in-app guide consume the same ordered sessions.
from html import escape
import shutil
review=ROOT.parent/'Native workflow review/Human acceptance'
if review.exists():
 shutil.copyfile(ROOT/'Docs/redesign/acceptance/human-acceptance.md',review/'Human acceptance guide.md')
 style='body{font:16px/1.6 system-ui;max-width:1050px;margin:32px auto;padding:20px;color:#294253;background:#f7f9fb}a{color:#176cc1}.start{padding:18px;background:white;border:1px solid #d5e0e8;border-radius:8px}section{border-top:1px solid #d5e0e8;padding:22px 0}li{margin:8px 0}code{overflow-wrap:anywhere}@media print{body{background:white}section{break-inside:avoid}}'
 html='<!doctype html><meta charset="utf-8"><title>I-Simpa human acceptance — start here</title><style>'+style+'</style><h1>Human acceptance — start here</h1><div class="start"><p><a href="http://127.0.0.1:4199/?native=1"><strong>Open the acceptance build</strong></a></p><ol><li>Open Safari using the link above.</li><li>File → Open project… → choose <strong>Acceptance study.isimpa</strong> in this folder.</li><li>Save a separate copy named <strong>Human acceptance.isimpa</strong>.</li><li>Keep this guide in a separate window. Work through H01–H13 in order.</li><li>Use Help → Human acceptance to record Pass, Fail or Blocked for the required cases, then export your record.</li></ol><p>The controlled study contains two independent enclosed spaces (240 + 144 = 384 m³), a thin reflector, a fitting region, overlapping stalls/balcony mappings, two emitters/listeners and actual retained/fresh native runs. Use <strong>Legacy comparison room.proj</strong> for classical/single-space and stock-I-Simpa comparison, and <strong>Original tutorial 1.proj</strong> for historical-table comparison.</p><p><strong>Human acceptance is pending.</strong> Installed-host/device checks, legacy preprocessing/debug equivalence and validated current-standard STI remain explicit separate requirements. Blocked requirements are not passed or removed.</p><p><a href="../HTML%20baseline%20regression%20review%202026-12-05/review.html">Automated demonstration screenshots</a> · <a href="Human%20acceptance%20guide.md">Complete protocol and 246-case appendix</a></p></div>'
 for step in session['steps']:
  html+='<section id="'+step['id']+'"><h2>'+step['id']+' · '+escape(step['title'])+'</h2><p><strong>Where:</strong> '+escape(step['route'])+'</p><p><strong>Why:</strong> '+escape(step['why'])+'</p><ol>'+''.join('<li>'+escape(a)+'</li>' for a in step['actions'])+'</ol><h3>Expected</h3><ul>'+''.join('<li>'+escape(e)+'</li>' for e in step['expected'])+'</ul></section>'
 html+='<section><h2>Complete preservation checklist</h2><p>All '+str(value['requiredCases'])+' cases remain required. Record outcomes in Help → Human acceptance.</p>'
 for f in families:html+='<details><summary>'+f['id']+' · '+escape(f['title'])+'</summary><p>'+escape(f['route'])+'</p><p>'+escape(f['remaining'])+'</p><ul>'+''.join('<li>'+c['id']+' — '+escape(c['label'])+'</li>' for c in f['cases'])+'</ul></details>'
 (review/'START.html').write_text(html+'</section>')
