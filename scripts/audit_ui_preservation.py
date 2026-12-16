#!/usr/bin/env python3
"""Inventory checked-in legacy UI registrations and guard the preservation ledger.

This is source discovery, not execution of the stock GUI or proof of native parity.
--write records current declarations; --check rejects unaccounted source changes.
"""
from pathlib import Path
import argparse,hashlib,json,re
ROOT=Path(__file__).resolve().parents[1]
LEDGER=ROOT/'Docs/redesign/reviews/2026-12-03-feature-preservation.json'

def family(path,token,label):
 s=(path+' '+token+' '+label).lower()
 if 'i_simpa_main.cpp' in path:
  for needles,p in [(('id_nouveau','id_generer'),'P01'),(('id_importer',),'P04'),(('id_exporter',),'P05'),(('id_enregistrer','id_ouvrir','id_projets_recent'),'P02'),(('id_annuler','id_retablir'),'P03'),(('id_mailler',),'P24'),(('id_start_simulation','id_pause_simulation','id_stop_simulation'),'P30'),(('substract_recepteur',),'P31'),(('copygl',),'P09'),(('dock3d','float3d','clearwindowmanager'),'P33'),(('console_',),'P32'),(('preferences','help_','id_fermer'),'P34')]:
   if any(x in s for x in needles):return p
  return 'P08'
 if any(x in s for x in ('invert_face','normal')) and 'groupe' in s:return 'P10'
 if 'encombrement' in s:return 'P19'
 if 'volumes' in s:return 'P20'
 if 'environnement' in s:return 'P21'
 if 'materiau' in s or 'material' in path:return 'P12'
 if 'spectrum' in s or 'spectr' in path:return 'P13'
 if 'directivit' in s:return 'P15'
 if 'sources' in s:return 'P15' if any(x in s for x in ('delay','orientation','power','directiv','attenuation','lw','_properties')) else 'P14'
 if 'recepteursp' in path:return 'P17' if any(x in s for x in ('direction','directiv','bruit','noise','target','orientation')) else 'P16'
 if 'recepteurss' in path and 'tree_scene' in path:return 'P18'
 if 'groupesurfaces' in s:return 'P07'
 if any(x in s for x in ('bfreq','frequency band')):return 'P23'
 if 'maillage' in s or 'meshing' in s:return 'P24'
 if 'tree_core' in path:return 'P25' if any(x in s for x in ('run_calculation','job','launch')) else 'P22'
 if 'tree_rapport' in path:
  if any(x in s for x in ('compute_','acoustic parameters','calculation of','rt computation')):return 'P29'
  if any(x in s for x in ('visualisation','animation','particle','intensity')):return 'P30'
  if any(x in s for x in ('reload_folder','folder','rename','delete','explorer','external')):return 'P26'
  return 'P27'
 if any(x in s for x in ('graph','grid','chart','plot','diagram')):return 'P28'
 if 'tree_scene' in path:return 'P34' if any(x in s for x in ('rendu','projet_')) else 'P07'
 return 'P32' if 'python' in s or 'console' in s else 'P07'

def scan():
 paths=[ROOT/'src/isimpa/main/i_simpa_main.cpp',ROOT/'src/isimpa/data_manager/element.cpp']
 for folder in ('src/isimpa/data_manager/tree_scene','src/isimpa/data_manager/tree_core','src/isimpa/data_manager/tree_rapport','src/isimpa/IHM'):
  paths.extend(p for p in (ROOT/folder).rglob('*') if p.suffix in ('.h','.cpp'))
 entries={};files={};unresolved=[]
 strings=re.compile(r'"((?:\\.|[^"\\])*)"')
 for p in sorted(set(paths)):
  if not p.exists():continue
  relative=p.relative_to(ROOT).as_posix();raw=p.read_bytes();files[relative]=hashlib.sha256(raw).hexdigest()
  for line_no,line in enumerate(raw.decode('utf-8-sig',errors='replace').splitlines(),1):
   if line.lstrip().startswith(('//','/*','*')):continue
   kind=None;token=None;label=None
   prop=re.search(r'AppendProperty(\w+)\s*\(',line)
   if prop:
    parts=strings.findall(line[prop.end():]);kind='property';token=parts[0] if parts else None;label=parts[1] if len(parts)>1 else token
   else:
    item=re.search(r'GetMenuItem\([^,]+,\s*(?:Element::)?(IDEVENT_\w+)\s*,',line)
    if item:kind='context_action';token=item[1];parts=strings.findall(line[item.end():]);label=parts[0] if parts else None
    elif '->Append(' in line or '.Append(' in line:
     item=re.search(r'(?:->|\.)Append\(\s*((?:ID_|wxID_|IDEVENT_)\w+)\s*,',line)
     if item:kind='menu_action';token=item[1];parts=strings.findall(line[item.end():]);label=parts[0] if parts else None
   if not kind:continue
   if not token or label is None:
    unresolved.append({'source':relative,'line':line_no,'declaration':line.strip()[:500],'reason':'Dynamic key/label or multi-line registration; needs reference-GUI inspection.'});continue
   key=hashlib.sha256((relative+'|'+kind+'|'+token+'|'+label).encode()).hexdigest()[:20]
   if key in entries:entries[key]['lines'].append(line_no);continue
   entries[key]={'id':'LEG-'+key,'family':family(relative,token,label),'kind':kind,'token':token,'label':label.replace('\\t',' · '),'source':relative,'lines':[line_no],'retention':'required','qualification':'not_run'}
 return {'schema':1,'scope':'Checked-in menu/context/property declarations, with dynamic gaps explicit. No runtime stock-GUI/plugin discovery or per-action parity claim.','files':files,'entries':sorted(entries.values(),key=lambda x:(x['family'],x['source'],x['lines'][0])),'unresolved':unresolved}

def main():
 p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');args=p.parse_args();d=json.loads(LEDGER.read_text());inventory=scan();path=ROOT/'Docs/redesign/reviews/2026-12-03-legacy-ui-inventory.json'
 if args.write and path.exists():
  previous_ids={e['id'] for e in json.loads(path.read_text())['entries']};current_ids={e['id'] for e in inventory['entries']};assert previous_ids<=current_ids,'Refusing to erase tracked legacy declarations. Record correspondence or an explicitly approved removal before updating the inventory.'
 if args.write:path.write_text(json.dumps(inventory,indent=2,ensure_ascii=False)+'\n')
 if args.check:
  previous=json.loads(path.read_text());assert previous==inventory,'Legacy UI inventory changed. Review new/removed declarations and update the ledger; no capability is retired by omission.'
 assert len(d['families'])==35 and {f['id'] for f in d['families']}=={'P'+str(i).zfill(2) for i in range(1,36)}
 assert all(e['family'] in {f['id'] for f in d['families']} for e in inventory['entries'])
 assert not d['approvedRemovals'],'A removal needs an explicit user/product decision; this review authorizes none.'
 assert all(f['retention']=='required' and f['nativeStatus'] in ('available_subset','partial','unbound') and f['remaining'] and f['acceptance'] for f in d['families'])
 for f in d['families']:
  assert all((ROOT/s).exists() for s in f['legacySources']),f
 result={'passed':True,'families':35,'sourceFiles':len(inventory['files']),'registeredDeclarations':len(inventory['entries']),'dynamicRegistrationsNeedingRuntimeReview':len(inventory['unresolved']),'approvedRemovals':0,'stockGuiQualification':'not_run','inventorySha256':hashlib.sha256(path.read_bytes()).hexdigest()}
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
