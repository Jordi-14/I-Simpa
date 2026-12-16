"""Editable derived tables never replace immutable engine result artifacts."""
import copy
import csv
import io
import json
import math
import uuid
from .contracts import EditCommand,ValidationError


def install(doc,key,data,label):
    before=doc._extension_assets.get(key);encoded=(json.dumps(data,ensure_ascii=False,allow_nan=False)+'\n').encode()
    if len(encoded)>32*1024**2:raise ValidationError('The derived table exceeds the editable 32 MiB budget')
    def undo():
        if before is None:doc._extension_assets.pop(key,None)
        else:doc._extension_assets[key]=before
    doc.commands.execute(EditCommand(label,lambda:doc._extension_assets.__setitem__(key,encoded),undo))


def create(service,doc,args):
    from .native_workspace import result_report,label
    source=result_report(service,doc,args['ids'][0])
    if source['geometry']:raise ValidationError('Create a tabular export of the selected mapping before making an editable table copy')
    if not source['rows']:raise ValidationError('Open a supported nonempty table first')
    data={'format':'isimpa.user-table/1','name':label(args['name']),'columns':source['columns'],'rows':[r['values'] for r in source['rows']],'sourceSha256':source['asset']['sha256'] if source['asset'] else None,'sourceTitle':source['title'],'notices':source['notices'],'valueUnit':source.get('valueUnit') or ('Pa²' if source['asset'] and source['asset']['name'].lower().endswith(('.recp','.recps')) else None)}
    from .native_workspace import store,retained
    import hashlib
    key=doc.base_prefix+'report/User tables/'+str(uuid.uuid4())+'.json';aliases=retained(doc,'catalog',{});aliases[hashlib.sha256(key.encode()).hexdigest()]={'name':data['name']}
    with doc.commands.transaction('Create derived table copy'):
        install(doc,key,data,'Create derived table copy');store(doc,'catalog',aliases)


def edit(service,doc,args):
    from .native_workspace import catalog
    entries=catalog(service,doc)
    if args['ids'][0] not in entries:raise ValidationError('Refresh the retained result catalog')
    key,raw=entries[args['ids'][0]]
    if not key.startswith(doc.base_prefix+'report/User tables/'):raise ValidationError('Engine tables are immutable. Create an editable derived copy first')
    data=json.loads(raw)
    if data.get('format')!='isimpa.user-table/1':raise ValidationError('Unsupported editable table version')
    changes=json.loads(args['text'])
    if not isinstance(changes,list) or not 1<=len(changes)<=10000:raise ValidationError('Edit 1–10,000 table cells in one batch')
    for cell in changes:
        row,column,value=cell['row'],cell['column'],cell['value']
        if type(row) is not int or type(column) is not int or not 0<=row<len(data['rows']) or not 0<=column<len(data['columns']):raise ValidationError('Table cell is outside the derived copy')
        if value is not None and type(value) not in (str,int,float,bool) or type(value) in (int,float) and not math.isfinite(value):raise ValidationError('Use finite numbers, text, boolean or an empty cell')
        data['rows'][row][column]=value
    data['userEdited']=True;install(doc,key,data,'Edit derived table cells')


def report(service,data,asset,export=False):
    from .native_workspace import report,asset_bytes
    notices=['User-derived table; original engine files are unchanged.','Source SHA-256: '+str(data.get('sourceSha256')),'Original source: '+data.get('sourceTitle',''),*data.get('notices',[])]
    if data.get('userEdited'):notices.insert(0,'Contains explicit user edits; it is not an immutable engine capture.')
    if export:
        out=io.StringIO();writer=csv.writer(out);writer.writerow(data['columns']);writer.writerows(data['rows']);asset=asset_bytes(service,out.getvalue().encode(),data['name']+'.csv')
    value=report(data['name'],data['columns'],[(str(i),str(i+1),'data',row) for i,row in enumerate(data['rows'])],notices,asset);value['editable']=True
    if data.get('valueUnit'):value['valueUnit']=data['valueUnit']
    return value
