#!/usr/bin/env python3
"""Reuse the repository's original gettext catalogs; retain English fallbacks."""
import ast,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
result={'en':{}}
for file in sorted((ROOT/'src/isimpa/lang').glob('*.po')):
 entries={};msgid='';msgstr='';field=None
 def flush():
  if msgid and msgstr:entries[msgid]=msgstr
 for line in file.read_text().splitlines()+['']:
  if line.startswith('msgid '):flush();msgid=ast.literal_eval(line[6:]);msgstr='';field='id'
  elif line.startswith('msgstr '):msgstr=ast.literal_eval(line[7:]);field='str'
  elif line.startswith('"'):
   if field=='id':msgid+=ast.literal_eval(line)
   elif field=='str':msgstr+=ast.literal_eval(line)
  elif not line.strip():flush();msgid='';msgstr='';field=None
 import re
 for key,value in list(entries.items()):
  plain=re.sub(r'&(\w)',r'\1',key);entries.setdefault(plain,re.sub(r'&(\w)',r'\1',value))
 result[file.stem]=entries
# New workspace names have no equivalent in the old dialogs.
result['fr'].update({'File':'Fichier','Edit':'Édition','Create':'Créer','View':'Affichage','Tools':'Outils','Help':'Aide','Properties':'Propriétés','Model':'Modèle','Calculate':'Calculer','Results':'Résultats','Project structure':'Structure du projet','Point receivers':'Récepteurs ponctuels','Mapping surfaces':'Surfaces de cartographie','Room Properties':'Propriétés du local','Library management':'Gestion des bibliothèques','Single run':'Un calcul','Compare values':'Comparer les valeurs','Compare responses':'Comparer les réponses','Result details':'Détails du résultat','Run history':'Historique des calculs','Human acceptance':'Validation utilisateur','Preferences':'Préférences','Language':'Langue','Surface protection':'Protection des surfaces','Selection sets':'Sélections enregistrées'})
path=ROOT/'src/workbench-web/src/native-locales.generated.ts';path.write_text('// Generated from I-Simpa gettext catalogs (same project license).\nexport const nativeLocales:Record<string,Record<string,string>>='+json.dumps(result,ensure_ascii=False,separators=(',',':'))+';\n')
print({k:len(v) for k,v in result.items()})
