import {ContextHelp} from './context-help';
import React, { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { BANDS, Entity, Project, Vec3, bandLabel, clone, doc, parseNumber, uid } from './domain';
import { Button, useDocument } from './components';
import { interpolateMissing, Spectrum } from './bands';
import { analyseGeometry, pointInSpace } from './geometry';
import { DIRECTIVITIES, SourceModel, SOURCE_SPECTRA, aimSource, flatSourceSpectrum, normaliseSourceSpectrum, sourceData, sourceDirection, sourceProblems, sourceTotals, uniqueSourceName, validateSource } from './source-model';
import { LayoutImport, SOURCE_LAYOUT_TEMPLATE, SOURCE_SPECTRUM_TEMPLATE, parseSourceLayout, parseSourceSpectrum, readSourceModel } from './source-import';
import { activePanelDocument } from './docking';
import {usePanels} from './docking';
import {useDraftRegistration} from './drafts';

export interface SourceRequest {serial:number;mode:'inspect'|'new'|'line'|'import';id?:string}
const format=(v:number|null,unit=' dB')=>v===null||!Number.isFinite(v)?'Unavailable':v.toFixed(2)+unit;
function saveFile(name:string,value:string,type='text/plain') {
    const owner=activePanelDocument(),url=URL.createObjectURL(new Blob([value],{type})),a=owner.createElement('a');
    a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function numberInput(label:string,value:number,change:(v:number)=>void,unit='',step=.1) {
    return <label className="field"><span>{label.replace(/^Source |^Line end /,'')}{unit&&' · '+unit}</span><input type="number" aria-label={label} step={step} value={Number.isFinite(value)?value:''} onChange={e=>change(e.target.valueAsNumber)}/></label>;
}
export function SourceEditor({request,onPick,onCancelPick}:{request:SourceRequest;onPick:(z:number,action:(point:Vec3)=>void,label:string)=>void;onCancelPick:()=>void}) {
    const {project,selection}=useDocument(),sources=project.entities.filter(e=>e.kind==='source'),panels=usePanels();
    const [draftIntent,setDraftIntent]=useState(false);
    const [draft,setDraft]=useState<Entity|null>(null),[base,setBase]=useState(''),[isNew,setNew]=useState(false),[dirty,setDirty]=useState(false);
    const [tab,setTab]=useState('placement'),[count,setCount]=useState(1),[end,setEnd]=useState<Vec3>([4,2,2.5]),[target,setTarget]=useState<Vec3>([0,8,1.2]);
    const [error,setError]=useState(''),[message,setMessage]=useState(''),[queued,setQueued]=useState<SourceRequest|null>(null);
    const [bands,setBands]=useState<number[]>([]),[anchor,setAnchor]=useState<number|null>(null),[column,setColumn]=useState<'power'|'attenuation'>('power');
    const [total,setTotal]=useState(90),[loss,setLoss]=useState(0),[spectrumId,setSpectrumId]=useState(SOURCE_SPECTRA[0].id),[spectrumName,setSpectrumName]=useState('');
    const [importType,setImportType]=useState('layout'),[file,setFile]=useState<File|null>(null),[fileText,setFileText]=useState(''),[model,setModel]=useState<SourceModel|null>(null),[unit,setUnit]=useState('m'),[angles,setAngles]=useState('workbench'),[loading,setLoading]=useState(false);
    const fileInput=useRef<HTMLInputElement>(null),importSerial=useRef(0);
    const load=(next:SourceRequest)=>{
        setDraftIntent(next.mode==='new'||next.mode==='line');
        onCancelPick();setError('');setMessage('');setQueued(null);setDirty(false);setBands([]);setAnchor(null);setColumn('power');
        if(next.mode==='import'){setTab('import');return;}
        const existing=project.entities.find(e=>e.id===next.id&&e.kind==='source')||sources.find(e=>selection.includes(e.id))||sources[0];
        if(next.mode==='new'||next.mode==='line'||!existing){
            const position=existing?clone(existing.position):[...(project.origin||[0,0,0])] as Vec3;
            if(!existing)position[2]+=1.5;
            const entity:Entity={id:'draft',name:uniqueSourceName(next.mode==='line'?'Source line':'Source',project),kind:'source',position,rotation:[0,0,0],layer:next.mode==='line'?'Sound system / Source line':'Sound system',visible:true,enabled:true,locked:false,power:90};
            entity.source=sourceData(entity);entity.source.reference='User-defined sound power';setDraft(entity);setNew(true);setCount(next.mode==='line'?4:1);setEnd([position[0]+3,position[1],position[2]]);setBase('');setTotal(90);
        }else{setDraft({...clone(existing),source:clone(sourceData(existing))});setBase(JSON.stringify(existing));setNew(false);setCount(1);setTotal(sourceTotals(sourceData(existing)).nominal??90);}
        setTab('placement');
    };
    const begin=(next:SourceRequest)=>{if(dirty){setQueued(next);setMessage('Apply or discard the current source edits before opening another source.');}else load(next);};
    useLayoutEffect(()=>{begin(request);},[request.serial]);
    useEffect(()=>{
        const selected=sources.find(e=>selection.includes(e.id));
        if(selected&&!isNew&&!dirty&&selected.id!==draft?.id)load({serial:0,mode:'inspect',id:selected.id});
    },[selection.join('|')]);
    const update=(patch:Partial<Entity>)=>{setDraft(old=>old?{...old,...patch}:old);setDirty(true);setMessage('');};
    const acoustic=(patch:Partial<NonNullable<Entity['source']>>)=>{if(draft)update({source:{...sourceData(draft),...patch}});};
    const attempt=(action:()=>void)=>{try{action();setError('');return true;}catch(e){setError((e as Error).message);return false;}};
    const data=draft?sourceData(draft):null,totals=data?sourceTotals(data):null;
    const current=draft&&!isNew?project.entities.find(e=>e.id===draft.id):undefined,conflict=!!current&&JSON.stringify(current)!==base;
    const geometry=useMemo(()=>analyseGeometry(project),[project]);
    const outside=useMemo(()=>draft&&geometry.status==='closed'&&draft.position.every(Number.isFinite)&&!geometry.spaces.some(s=>pointInSpace(draft.position,s,project)),[draft?.position,geometry,project]);
    useEffect(()=>{if(current&&!dirty&&!isNew&&conflict){setDraft({...clone(current),source:clone(sourceData(current))});setBase(JSON.stringify(current));}},[current,dirty,isNew]);
    const commit=()=>attempt(()=>{
        if(!draft||!data)return;validateSource(data);
        if(!draft.name.trim()||!draft.layer.trim())throw Error('Enter a source name and group.');
        if(isNew){
            if(!Number.isInteger(count)||count<1||count>200)throw Error('Create between 1 and 200 sources.');
            if(count>1&&Math.hypot(...end.map((v,i)=>v-draft.position[i]))<1e-7)throw Error('Line endpoints must differ.');
            const inputs=Array.from({length:count},(_,i)=>({...clone(draft),name:count>1?draft.name+' '+(i+1):draft.name,position:count===1?clone(draft.position):draft.position.map((v,j)=>v+i/(count-1)*(end[j]-v)) as Vec3}));
            const ids=doc.addSources(inputs);const added=doc.getSnapshot().project.entities.find(e=>e.id===ids[0])!;
            setDraft(clone(added));setBase(JSON.stringify(added));setNew(false);setCount(1);
        }else{
            if(!current)throw Error('This source was removed. Create a new source or select another one.');
            if(conflict)throw Error('This source changed outside the editor. Reload it before applying edits.');
            doc.patch([draft.id],{name:draft.name,position:draft.position,rotation:draft.rotation,layer:draft.layer,enabled:draft.enabled,visible:draft.visible,source:data},'Edit sound source');
            const saved=doc.getSnapshot().project.entities.find(e=>e.id===draft.id)!;setDraft(clone(saved));setBase(JSON.stringify(saved));
        }
        setDirty(false);setMessage('Source data saved.');onCancelPick();
        if(queued)load(queued);
    });
    const selectBand=(i:number,shift:boolean)=>{if(shift&&anchor!==null)setBands(old=>[...new Set([...old,...BANDS.map((_,j)=>j).filter(j=>j>=Math.min(i,anchor)&&j<=Math.max(i,anchor))])]);else{setBands(old=>old.includes(i)?old.filter(j=>j!==i):[...old,i]);setAnchor(i);}};
    const interpolate=()=>{if(data){const original=data[column],values=interpolateMissing(original,bands),n=values.filter((v,i)=>v!==null&&original[i]===null).length;if(n)acoustic({[column]:values});setMessage(n+' values filled. Selected end bands hold the nearest known value.');}};
    const applyAim=(point:Vec3)=>attempt(()=>{if(draft){update({rotation:aimSource(draft.position,point,draft.rotation[1])});setTarget(point);}});
    const generation=sources.filter(e=>selection.includes(e.id)),spectra=[...SOURCE_SPECTRA,...(project.sourceSpectra||[])];
    const importPreview=useMemo(()=>{
        if(!file||!fileText||importType==='model')return {layout:null,spectrum:null,error:''};
        try{return importType==='layout'?{layout:parseSourceLayout(fileText,file.name,unit,angles),spectrum:null,error:''}:{layout:null,spectrum:parseSourceSpectrum(fileText),error:''};}
        catch(e){return {layout:null,spectrum:null,error:(e as Error).message};}
    },[file,fileText,importType,unit,angles]);
    const layout=importPreview.layout;
    const prepared=useMemo(()=>{
        const names:string[]=[];
        return (layout?.sources||[]).map(input=>{const e=clone(input);e.name=uniqueSourceName(e.name,project,names);names.push(e.name);
            const match=project.sourceModels?.find(m=>m.name.toLowerCase()===e.source?.imported?.modelName?.toLowerCase());if(match)e.source!.modelId=match.id;return e;});
    },[layout,project]);
    const readFile=async(value:File)=>{
        const serial=++importSerial.current;setFile(value);setModel(null);setFileText('');setError('');setMessage('');setLoading(true);
        try{if(value.size>8*1024*1024)throw Error('Use a source file up to 8 MB in this prototype.');
            if(importType==='model'){const result=await readSourceModel(value);if(serial===importSerial.current)setModel(result);}
            else{const text=await value.text();if(serial===importSerial.current)setFileText(text);}
        }catch(e){if(serial===importSerial.current)setError((e as Error).message);}finally{if(serial===importSerial.current)setLoading(false);}
    };
    const importLayout=()=>attempt(()=>{
        if(!prepared.length)return;const ids=doc.addSources(prepared,layout?.models);setFile(null);setFileText('');if(!dirty)load({serial:0,mode:'inspect',id:ids[0]});setMessage(ids.length+' sources imported in one undoable edit.'+(dirty?' Your unsaved source draft is retained.':''));
    });
    const sourceList=sources.map(e=><option key={e.id} value={e.id}>{e.name}</option>);
    useDraftRegistration('source-editor',dirty||isNew&&draftIntent,{label:'Source draft · '+(draft?.name||'New source'),apply:()=>{if(!commit())throw Error('Correct the source data in the editor before continuing.');},discard:()=>{setQueued(null);onCancelPick();load({serial:0,mode:'inspect',id:isNew?undefined:draft?.id})},edit:()=>{panels.show('sources');if(panels.layout.sources.mode==='window')panels.openWindow('sources')}});
    return <div className="source-editor">
        <div className="source-heading">
            <div className="source-actions"><Button icon="plus" aria-label="New source" title="New source" onClick={()=>begin({serial:0,mode:'new'})}>New</Button><Button aria-label="Create source line" title="Create a line of sources" onClick={()=>begin({serial:0,mode:'line'})}>Line</Button><Button icon="open" onClick={()=>setTab('import')}>Import</Button></div><ContextHelp label="Sound sources"><p>Position uses world XYZ in metres. Place in 3D picks a point at the entered Z; Esc cancels.</p><p>Aiming: 0° horizontal points along +Y; positive vertical aims up. Roll turns around the source axis. EASE imports convert their −Y reference.</p><p>Lw is sound power in dB re 1 pW. Set total Lw preserves the spectrum shape; Flat spectrum replaces it with equal band energy. Effective Lw = nominal Lw + trim − attenuation.</p><p>Interpolate fills selected blank bands; beyond known values it holds the nearest value. Shift-click selects a range.</p><p>Create line produces independent point sources, not a coherent array. Aiming diagrams are guides, not calculated coverage.</p><p>Import supports XLD, CSV/TSV and source JSON, spectra, XHN balloons and retained GLL/SPK files. GLL/SPK need a native decoder; unresolved data blocks calculations.</p></ContextHelp>
            <label className="field"><span>Source</span><select aria-label="Source in editor" value={isNew?'new':draft?.id||''} disabled={dirty} onChange={e=>begin({serial:0,mode:'inspect',id:e.target.value})}>{isNew&&<option value="new">Unsaved new source</option>}{sourceList}</select></label>
            <div className="source-actions">{draft&&!isNew&&<><Button onClick={()=>attempt(()=>{if(dirty)throw Error('Apply or discard edits before duplicating.');const copy=clone(draft);copy.id='draft';copy.name=uniqueSourceName(draft.name+' copy',project);copy.locked=false;setDraft(copy);setNew(true);setDirty(true);setBase('');setTab('placement');})}>Duplicate</Button><Button onClick={()=>{doc.select([draft.id]);setMessage('Source selected in Model.');}}>Select in Model</Button></>}
            {!!generation.length&&<Button onClick={()=>saveFile('sources.isimpa.json',JSON.stringify({sources:generation,sourceModels:(project.sourceModels||[]).filter(m=>generation.some(e=>e.source?.modelId===m.id))},null,2),'application/json')}>Export selected</Button>}</div>
        </div>
        <div className="room-tabs" role="tablist">{[['placement','Placement'],['power','Sound power'],['directivity','Directivity'],['import','Import']].map(([id,label])=><button key={id} role="tab" data-source-tab={id} aria-selected={tab===id} className={tab===id?'active':''} onClick={()=>setTab(id)}>{label}</button>)}</div>
        <div className="source-content">{error&&<p className="inline-error" role="alert">{error}</p>}{message&&<p className="source-message" role="status">{message}</p>}
        {queued&&<p className="inline-note">Another source action is waiting. Apply the current edits or discard them below.</p>}
        {conflict&&<div className="inline-error">This source changed outside the editor. Your draft is retained. <Button onClick={()=>load({serial:0,mode:'inspect',id:draft!.id})}>Reload source</Button></div>}
        {draft&&!isNew&&!current&&<p className="inline-note">This source was removed. Its draft is retained; select another source or Duplicate it to create a new copy.</p>}
        {draft?.locked&&<p className="inline-note">This object is locked. Unlock it in Properties to edit its data.</p>}
        {tab!=='import'&&draft&&data?<fieldset disabled={draft.locked} className="source-fields">
        {tab==='placement'&&<>
            <label className="field"><span>Name</span><input aria-label="Source name" value={draft.name} onChange={e=>update({name:e.target.value})}/></label>
            <label className="field"><span>Group</span><input aria-label="Source group" list="source-group-list" value={draft.layer} onChange={e=>update({layer:e.target.value})}/><datalist id="source-group-list">{[...new Set(sources.map(e=>e.layer))].map(group=><option key={group} value={group}/>)}</datalist></label>
            <h3>{count>1?'Line start':'Position'} <span>World XYZ · m</span></h3><div className="source-three">{['X','Y','Z'].map((axis,i)=>numberInput('Source '+axis,draft.position[i],v=>update({position:draft.position.map((n,j)=>j===i?v:n) as Vec3}),'m'))}</div>
            {outside&&<p className="inline-note">This position is outside a detected air volume. Review its coordinates and height.</p>}
            <Button icon="aim" onClick={()=>attempt(()=>{if(!Number.isFinite(draft.position[2]))throw Error('Enter the placement height first.');onPick(draft.position[2],point=>update({position:point}),'Place source');})}>Place in 3D</Button>
            {isNew&&<>{numberInput('Number of sources',count,setCount,'',1)}{count>1&&<><h3>Line end</h3><div className="source-three">{['X','Y','Z'].map((axis,i)=>numberInput('Line end '+axis,end[i],v=>setEnd(old=>old.map((n,j)=>j===i?v:n) as Vec3),'m'))}</div></>}</>}
            <h3>Aiming <span>Degrees</span></h3><div className="source-three">{[['Horizontal',2],['Vertical',0],['Roll',1]].map(([label,i])=>numberInput('Source '+label,draft.rotation[i as number],v=>update({rotation:draft.rotation.map((n,j)=>j===i?v:n) as Vec3}),'°'))}</div>
            
            <details open><summary>Aim at a point or receiver</summary><label className="field"><span>Use receiver position</span><select aria-label="Aim at receiver" value="" onChange={e=>{const receiver=project.entities.find(item=>item.id===e.target.value);if(receiver)applyAim(receiver.position);}}><option value="">Choose a receiver…</option>{project.entities.filter(e=>e.kind==='receiver').map(e=><option key={e.id} value={e.id}>{e.name}</option>)}</select></label>
                <div className="source-three">{['X','Y','Z'].map((axis,i)=>numberInput('Aim target '+axis,target[i],v=>setTarget(old=>old.map((n,j)=>j===i?v:n) as Vec3),'m'))}</div>
                <div className="source-actions"><Button onClick={()=>applyAim(target)}>Aim at point</Button><Button onClick={()=>onPick(target[2],applyAim,'Pick aiming point')}>Pick target in 3D</Button></div><p className="micro">Sets the aiming angles once; this is not a dynamic receiver link.</p>
            </details>
            {numberInput('Source delay',data.delayMs,v=>acoustic({delayMs:v}),'ms')}
            <label className="check-field"><input aria-label="Source active" type="checkbox" checked={draft.enabled} onChange={e=>update({enabled:e.target.checked})}/>Active source</label>
            <label className="field"><span>Description / reference</span><textarea aria-label="Source reference" value={data.reference} onChange={e=>acoustic({reference:e.target.value})}/></label>
        </>}
        {tab==='power'&&<>
            
            <div className="source-totals"><div><span>Nominal Lw · all 27 bands</span><strong>{format(totals!.nominal)}</strong></div><div><span>Effective Lw</span><strong>{format(totals!.effective)}</strong></div><div><span>Effective LwA</span><strong>{format(totals!.weighted,' dB(A)')}</strong></div></div>
            <div className="source-level-tools">{numberInput('Target total Lw',total,setTotal,'dB')}<Button disabled={totals!.nominal===null} onClick={()=>attempt(()=>acoustic({power:normaliseSourceSpectrum(data.power,total)}))}>Set total Lw</Button><Button onClick={()=>attempt(()=>{if(!Number.isFinite(total))throw Error('Enter a total level.');acoustic({power:flatSourceSpectrum(total)});})}>Flat spectrum</Button></div>
            
            <label className="field"><span>Spectrum library</span><select aria-label="Source spectrum library" value={spectrumId} onChange={e=>setSpectrumId(e.target.value)}>{spectra.map(s=><option key={s.id} value={s.id}>{s.name}{s.id===SOURCE_SPECTRA[0].id?' · Reference':' · Project Custom'}</option>)}</select></label><Button onClick={()=>attempt(()=>{const spectrum=spectra.find(s=>s.id===spectrumId)!;acoustic({power:normaliseSourceSpectrum(spectrum.values,total),reference:spectrum.reference});})}>Apply spectrum</Button>
            <div className="source-two">{numberInput('Level trim',data.trimDb,v=>acoustic({trimDb:v}),'dB')}{numberInput('Flat attenuation',loss,setLoss,'dB')}</div><Button onClick={()=>attempt(()=>{if(!Number.isFinite(loss)||loss<0||loss>240)throw Error('Enter an attenuation from 0 to 240 dB.');acoustic({attenuation:BANDS.map(()=>loss)});})}>Set attenuation in all bands</Button>
            
            <div className="interpolation-tools"><label className="field"><span>Interpolate selected bands</span><select aria-label="Source interpolation column" value={column} onChange={e=>setColumn(e.target.value as typeof column)}><option value="power">Sound power</option><option value="attenuation">Attenuation</option></select></label><div className="source-actions"><Button disabled={!bands.length} onClick={interpolate}>Interpolate</Button><Button disabled={!bands.length} onClick={()=>{const values=[...data[column]];bands.forEach(i=>values[i]=null);acoustic({[column]:values});}}>Clear selected values</Button></div><small>{bands.length} selected</small></div>
            <table className="data-table source-spectrum"><thead><tr><th><input type="checkbox" aria-label="Select all source bands" checked={bands.length===BANDS.length} onChange={e=>setBands(e.target.checked?BANDS.map((_,i)=>i):[])}/></th><th>Hz</th><th>Lw · dB</th><th>Loss · dB</th><th>Effective</th></tr></thead><tbody>{BANDS.map((band,i)=><tr key={band} className={bands.includes(i)?'band-selected':''}><td><input type="checkbox" aria-label={'Select source '+band+' Hz'} checked={bands.includes(i)} onChange={e=>selectBand(i,!!(e.nativeEvent as MouseEvent).shiftKey)}/></td><td>{bandLabel(band)}</td>{(['power','attenuation'] as const).map(key=><td key={key}><input type="number" aria-label={'Source '+(key==='power'?'Lw ':'attenuation ')+band+' Hz'} step=".1" value={data[key][i]===null?'':+data[key][i]!.toFixed(4)} onChange={e=>{const values=[...data[key]];values[i]=e.target.value.trim()?Number(e.target.value):null;acoustic({[key]:values});}}/></td>)}<td>{data.power[i]===null||data.attenuation[i]===null?'Missing':(data.power[i]!+data.trimDb-data.attenuation[i]!).toFixed(2)}</td></tr>)}</tbody></table>
            <label className="field"><span>Save current shape to Project Custom</span><input aria-label="Custom source spectrum name" value={spectrumName} onChange={e=>setSpectrumName(e.target.value)} placeholder="Spectrum name"/></label><Button onClick={()=>attempt(()=>{doc.saveSourceSpectrum({id:uid('spectrum'),name:spectrumName,values:clone(data.power),reference:data.reference});setMessage('Spectrum copied to this project. Existing sources and captured runs keep their own data.');})}>Save custom spectrum</Button>
        </>}
        {tab==='directivity'&&<>
            <label className="field"><span>Directivity</span><select aria-label="Source directivity" value={data.directivity} onChange={e=>acoustic({directivity:e.target.value as typeof data.directivity})}>{DIRECTIVITIES.map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label>
            {data.directivity==='balloon'&&<><label className="field"><span>Project speaker / directivity file</span><select aria-label="Source model" value={data.modelId||''} onChange={e=>acoustic({modelId:e.target.value||undefined})}><option value="">Unresolved · choose or import a file</option>{project.sourceModels?.map(m=><option key={m.id} value={m.id}>{m.name} · {m.status==='decoded'?'XHN data':'native reader needed'}</option>)}</select></label>
                {data.imported?.modelName&&<p>Original model: <strong>{data.imported.modelName}</strong></p>}
                <Button icon="open" onClick={()=>{setImportType('model');setFile(null);setModel(null);setFileText('');setTab('import');}}>Import loudspeaker / directivity file</Button>
                {project.sourceModels?.find(m=>m.id===data.modelId)&&<ModelSummary model={project.sourceModels.find(m=>m.id===data.modelId)!}/>}
            </>}
            <div className="source-direction"><svg viewBox="0 0 200 150" aria-label="Source aiming in plan"><circle cx="100" cy="80" r="48" fill="none" stroke="#d6e1e9"/><path d="M35 80H165M100 15V140" stroke="#b2c3d1"/><text x="167" y="84">+X</text><text x="105" y="15">+Y</text><path d={`M100 80L${100+sourceDirection(draft.rotation)[0]*48} ${80-sourceDirection(draft.rotation)[1]*48}`} stroke="#c89336" strokeWidth="4"/><circle cx="100" cy="80" r="5" fill="#c89336"/></svg><span title="Unit direction vector · aiming aid">Direction: {sourceDirection(draft.rotation).map(v=>v.toFixed(3)).join(', ')}</span></div>
            
            {data.imported&&<details><summary>Import provenance</summary><p>{data.imported.file} · {data.imported.format.toUpperCase()}</p><p>{data.imported.levelBasis}</p><p>Original file fields remain in the source snapshot.</p></details>}
        </>}
        </fieldset>:tab!=='import'&&<p>No sound sources yet. Choose New source or Import.</p>}
        {tab==='import'&&<>
            <label className="field"><span>Data type</span><select aria-label="Source import type" value={importType} onChange={e=>{importSerial.current++;setImportType(e.target.value);setFile(null);setFileText('');setModel(null);setError('');setLoading(false);}}><option value="layout">Sources / sound system layout</option><option value="spectrum">Sound power spectrum</option><option value="model">Loudspeaker / directivity file</option></select></label>
            <p className="secondary">{importType==='layout'?'XLD 4.1 · CSV / TSV · Source JSON':importType==='spectrum'?'CSV / TSV · Lw in dB re 1 pW':'XHN · GLL / SPK (native decoder required)'}</p>
            <input ref={fileInput} type="file" aria-label="Source import file" accept={importType==='layout'?'.csv,.tsv,.txt,.xld,.json':importType==='spectrum'?'.csv,.tsv,.txt':'.xhn,.gll,.spk'} onChange={e=>{const value=e.target.files?.[0];if(value)void readFile(value);e.target.value='';}}/>
            {importType!=='model'&&<Button onClick={()=>saveFile(importType==='layout'?'source-layout.csv':'source-spectrum.csv',importType==='layout'?SOURCE_LAYOUT_TEMPLATE:SOURCE_SPECTRUM_TEMPLATE,'text/csv')}>Download CSV template</Button>}
            {importType==='layout'&&<div className="source-two"><label className="field"><span>CSV length unit</span><select aria-label="Source import unit" value={unit} disabled={/\.(xld|json)$/i.test(file?.name||'')} onChange={e=>setUnit(e.target.value)}>{['m','cm','mm','ft'].map(u=><option key={u}>{u}</option>)}</select></label><label className="field"><span>CSV aiming convention</span><select aria-label="Source import aiming convention" value={angles} disabled={/\.(xld|json)$/i.test(file?.name||'')} onChange={e=>setAngles(e.target.value)}><option value="workbench">Workbench · 0° = +Y</option><option value="ease">EASE · 0° = −Y</option></select></label></div>}
            {loading&&<p role="status">Reading file…</p>}{importPreview.error&&<p className="inline-error" role="alert">{importPreview.error}</p>}
            {layout&&<section className="source-import-review"><h3>{prepared.length} sources · {file?.name}</h3><p>{layout.unit} · {layout.convention}</p>{layout.warnings.map(w=><p key={w} className="micro">{w}</p>)}<div className="source-import-table"><table className="data-table"><thead><tr><th>Source</th><th>XYZ · m</th><th>H / V / R · °</th><th>Readiness</th></tr></thead><tbody>{prepared.map((e,i)=><tr key={i}><td>{e.name}{e.name!==layout.sources[i].name&&<small>renamed to avoid a duplicate</small>}</td><td>{e.position.map(v=>v.toFixed(3)).join(', ')}</td><td>{[e.rotation[2],e.rotation[0],e.rotation[1]].map(v=>v.toFixed(1)).join(' / ')}</td><td>{sourceProblems(e,{...project,sourceModels:[...(project.sourceModels||[]),...(layout.models||[])]}).join('; ')||'Inputs present'}</td></tr>)}</tbody></table></div><Button className="primary" onClick={importLayout}>Import {prepared.length} sources</Button><p className="micro">One undoable addition. Existing objects and room geometry stay as they are. Sources with unresolved data can be edited but cannot start a new calculation.</p></section>}
            {importPreview.spectrum&&<section className="source-import-review"><h3>Spectrum preview · {file?.name}</h3><p>{importPreview.spectrum.power.filter(v=>v!==null).length} of 27 power bands present · total {format(sourceTotals({...sourceData({power:0} as Entity),...importPreview.spectrum}).nominal)}</p><table className="data-table"><thead><tr><th>Hz</th><th>Lw · dB</th><th>Attenuation · dB</th></tr></thead><tbody>{BANDS.map((f,i)=><tr key={f}><td>{bandLabel(f)}</td><td>{importPreview.spectrum!.power[i]??'Missing'}</td><td>{importPreview.spectrum!.attenuation[i]??'Missing'}</td></tr>)}</tbody></table><Button disabled={!draft||draft.locked} onClick={()=>{acoustic({...importPreview.spectrum!,reference:file!.name});setTab('power');setMessage('Spectrum copied to the source draft. Apply changes to save.');}}>Use spectrum in source draft</Button></section>}
            {model&&<section className="source-import-review"><ModelSummary model={model}/><Button className="primary" onClick={()=>attempt(()=>{if(!project.sourceModels?.some(m=>m.id===model.id))doc.addSourceModel(model);if(draft&&!draft.locked)acoustic({directivity:'balloon',modelId:model.id});setMessage('Model file retained in this study.'+(draft?' Apply the source draft to assign it.':''));setTab(draft?'directivity':'import');})}>Import {draft?'and use model':'model file'}</Button></section>}
        </>}
        </div>
        {draft&&tab!=='import'&&<footer className="source-footer"><span>{dirty||isNew?'Unsaved source draft':'Source data saved'}</span><div><Button onClick={()=>{onCancelPick();if(queued)load(queued);else load({serial:0,mode:'inspect',id:isNew?undefined:draft.id});}}>Discard changes</Button><Button className="primary" disabled={draft.locked||(!dirty&&!isNew)||conflict} onClick={commit}>{isNew?'Create '+(count>1?count+' sources':'source'):'Apply changes'}</Button></div></footer>}
    </div>;
}
function ModelSummary({model}:{model:SourceModel}) {
    return <div className="source-model-summary"><h3>{model.name}</h3><p>{model.filename} · {model.format.toUpperCase()}</p><p>{model.status==='decoded'?`${model.balloon!.frequencies.length} frequencies · ${model.balloon!.rows.length} angular rows · 5° grid`:'File preserved · native model reader required. Sensitivity, power limits and directivity are not decoded in this web prototype.'}</p>{model.balloon&&<p className="micro">Bands: {model.balloon.frequencies.map(bandLabel).join(', ')} Hz. Parsed native-format data; production direction/calibration equivalence remains to be qualified.</p>}<details><summary>File identity</summary><code>{model.sha256}</code></details></div>;
}
