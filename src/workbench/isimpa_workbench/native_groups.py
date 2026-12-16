"""Group hierarchy edits retain members, empty definitions and display colours."""
from .contracts import EntityKind,ValidationError
from .authoring import group_name
from .native_edit import update_entity
WB='{urn:isimpa:workbench:1}'
def change(doc,args):
 from .native_workspace import retained,store
 old=group_name(args.get('text',''));kind=EntityKind(args.get('format','surface'));remove=args['action']=='remove-group';new=None if remove else group_name(args.get('name',''))
 if new==old or new and new.startswith(old+' / '):raise ValidationError('Choose a different destination outside the group hierarchy')
 matches=lambda path:path==old or path.startswith(old+' / ')
 members=[(e,node.get(WB+'group_path','')) for e in doc.entities(kind) if matches((node:=doc.node_for(e.ref.entity_id)).get(WB+'group_path',''))]
 if remove and members:raise ValidationError('Move the group members elsewhere before removing its definition')
 definitions=[{'path':v,'kind':'surface'} if isinstance(v,str) else dict(v) for v in retained(doc,'groups',[])]
 colours=retained(doc,'group-colors',{})
 for path,color in list(colours.items()):
  if not remove and matches(path):
   dest=new+path[len(old):]
   if dest in colours and colours[dest]!=color:raise ValidationError('The destination has a different group colour; resolve it before merging')
   colours[dest]=color
 with doc.commands.transaction('Remove empty group' if remove else 'Rename group hierarchy'):
  for e,path in members:update_entity(doc,e.ref.entity_id,{'group':new+path[len(old):]})
  result=[]
  for entry in definitions:
   if entry['kind']==kind.value and matches(entry['path']):
    if remove:continue
    entry['path']=new+entry['path'][len(old):]
   if entry not in result:result.append(entry)
  store(doc,'groups',result)
  if not remove:store(doc,'group-colors',colours)
