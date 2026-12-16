import React,{createContext,useContext,useEffect,useRef,useState,useSyncExternalStore} from 'react';
import {doc,clone,upgradeProject,validateProject,exampleStudy,type Project} from './domain';
import {ProjectRepository,ProjectConflictError,type ProjectRecord,type RecoveryRecord} from './project-repository';
import {createStudy,copyStudy,studyProject,assetFromBytes,base64ToBytes,canonicalJson,type Study,type StudyAsset} from './study-model';
import {decodeStudy,encodeStudy,PROJECT_EXTENSION,validateStudy} from './study-files';
import {readLegacyProject,type LegacyPreview} from './legacy-project';
import {pendingDrafts,subscribeDrafts,useDraftRevision} from './drafts';
import {lifecycleDemoStudy,demoDxf} from './lifecycle-demo';
import {strToU8} from 'fflate';
import {LifecycleModal} from './lifecycle-ui';

export type ManagerPage='recent'|'new'|'examples'|'scenarios'|'recovery'|'assets'|'save-as'|'references';
export interface OpenPreview {study:Study;filename:string;notices:string[];details:{label:string;value:string}[];ack:boolean;conflict?:boolean;baseProjectId?:string;baseRevision?:number}
export interface Lifecycle {
 status:'loading'|'saving'|'saved'|'session';error:string;ready:boolean;records:ProjectRecord[];
 manager:ManagerPage|null;setManager:(page:ManagerPage|null)=>void;open:()=>void;openFile:(file:File)=>void;preview:OpenPreview|null;setPreview:(p:OpenPreview|null)=>void;acceptPreview:(copy:boolean)=>Promise<void>;
 busy:string;message:string;messageKind:'info'|'error';setMessage:(s:string,kind?:'info'|'error')=>void;saveFile:(rename?:string)=>Promise<void>;activate:(study:Study)=>Promise<void>;openRecent:(id:string)=>Promise<void>;refresh:()=>Promise<void>;
 repository:ProjectRepository;perform:(action:()=>void|Promise<void>)=>void;action?:(name:string)=>void;registerAction:(action:(name:string)=>void)=>void;
 guide:boolean;setGuide:(open:boolean)=>void;exportedRevision:number;duplicate:(name:string)=>Promise<void>;downloadAsset:(asset:StudyAsset)=>void;
 cancelRead:()=>void;
 registerNavigationGuard:(guard:()=>void)=>void;
 retryLocalSave:()=>Promise<void>;openStoredVersion:()=>Promise<void>;
 lastOpenedFile:{projectId:string;at:string;scenarios:number;runs:number}|null;
 }
const Context=createContext<Lifecycle|null>(null);export const useLifecycle=()=>useContext(Context)!;
export const downloadBytes=(name:string,bytes:Uint8Array,type='application/octet-stream')=>{const url=URL.createObjectURL(new Blob([bytes.slice().buffer],{type})),link=document.createElement('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),2000)};
const errorText=(e:unknown)=>e instanceof Error?e.message:String(e);
export function ProjectProvider({children}:{children:React.ReactNode}){
 const [repository]=useState(()=>new ProjectRepository()),[ready,setReady]=useState(false),[status,setStatus]=useState<Lifecycle['status']>('loading'),[error,setError]=useState(''),[records,setRecords]=useState<ProjectRecord[]>([]),[manager,setManager]=useState<ManagerPage|null>(null),[preview,setPreview]=useState<OpenPreview|null>(null),[busy,setBusy]=useState(''),[message,setMessageState]=useState(''),[messageKind,setMessageKind]=useState<'info'|'error'>('info'),[guide,setGuide]=useState(false),[exportedRevision,setExportedRevision]=useState(0);
 const setMessage=(text:string,kind:'info'|'error'='info')=>{setMessageState(text);setMessageKind(kind)};
 useEffect(()=>{if(!message||messageKind==='error')return;const timeout=setTimeout(()=>setMessageState(''),6500);return()=>clearTimeout(timeout)},[message,messageKind]);
 const input=useRef<HTMLInputElement>(null),generation=useRef(0),queuedGuard=useRef<(()=>void|Promise<void>)|null>(null),[guardOpen,setGuardOpen]=useState(false),[guardError,setGuardError]=useState('');useDraftRevision();
 const actionRef=useRef<(name:string)=>void>(()=>{}),saveQueue=useRef<Promise<void>>(Promise.resolve()),lastSaved=useRef<Study|null>(null),navigation=useRef(false);
 const navigationGuard=useRef<()=>void>(()=>{});
 const exportedRevisions=useRef(new Map<string,number>());
 const [lastOpenedFile,setLastOpenedFile]=useState<Lifecycle['lastOpenedFile']>(null);
 const lastEnqueued=useRef<Study|null>(null);
 const snapshot=useSyncExternalStore(doc.subscribe,doc.getSnapshot);
 const refresh=async()=>{try{setRecords(await repository.list())}catch{setRecords([...repository.memory.values()].map(study=>({id:study.id,name:study.name,modifiedAt:study.modifiedAt,savedAt:'',version:study.revision,writer:repository.writer,study:{...study},runIds:study.runs.map(r=>r.id),assetIds:study.assets.map(a=>a.id)})));}};
 const persist=(study:Study,force=false)=>{
  if(!force&&lastEnqueued.current===study)return saveQueue.current;lastEnqueued.current=study;
  setStatus('saving');saveQueue.current=saveQueue.current.catch(()=>{}).then(async()=>{await repository.save(study);lastSaved.current=study;if(doc.getSnapshot().study===study&&lastEnqueued.current===study){setStatus('saved');setError('');}await refresh();}).catch(e=>{if(doc.getSnapshot().study===study&&lastEnqueued.current===study){setStatus('session');setError(errorText(e));}void refresh();});return saveQueue.current;
 };
 useEffect(()=>{let live=true;const start=async()=>{
  try{const id=await repository.activeId();if(id){const restored=await repository.load(id,true),version=await repository.checkoutVersion(restored);if(live){doc.openStudy(restored);repository.adoptVersion(id,version);lastSaved.current=doc.getSnapshot().study;setStatus('saved');}}else if(live){const raw=doc.getRecoveryOriginal();if(raw){doc.addAssets([await assetFromBytes('Original previous prototype inputs.json','attachment',strToU8(raw))]);doc.acknowledgeRecovery();}await persist(doc.getSnapshot().study);}}
  catch(e){setStatus('session');setError(errorText(e));repository.memory.set(doc.getSnapshot().study.id,clone(doc.getSnapshot().study));}
  finally{if(live){setReady(true);await refresh();}}
 };void start();return()=>{live=false};},[]);
 useEffect(()=>{if(!ready||navigation.current||snapshot.study===lastSaved.current)return;void persist(snapshot.study);},[snapshot.study,ready]);
 useEffect(()=>{const unload=(e:BeforeUnloadEvent)=>{const unstored=[...repository.unsaved].some(id=>(exportedRevisions.current.get(id)||0)<(repository.memory.get(id)?.revision||1));if(pendingDrafts().length||status==='saving'||unstored){e.preventDefault();e.returnValue='';}};window.addEventListener('beforeunload',unload);return()=>window.removeEventListener('beforeunload',unload)},[status,snapshot.study,exportedRevision]);
 const perform=(operation:()=>void|Promise<void>)=>{const run=()=>Promise.resolve().then(operation).catch(e=>{setError(errorText(e));setMessage(errorText(e),'error')});if(pendingDrafts().length){queuedGuard.current=run;setGuardError('');setGuardOpen(true);}else void run();};
 const activate=async(study:Study,alreadyPreserved=false)=>{
  navigationGuard.current();if(pendingDrafts().length)throw Error('Finish unapplied source, material or geometry edits before switching projects.');validateStudy(study);const started=doc.getSnapshot().study;navigation.current=true;let opened=false;
  try{await saveQueue.current;if(doc.getSnapshot().study!==started)throw Error('The project changed while switching. Try the action again.');if(!alreadyPreserved&&lastSaved.current!==started)await persist(started,true);let version:number|undefined;try{version=await repository.checkoutVersion(study)}catch(e){if(e instanceof ProjectConflictError)throw e;setError(errorText(e));}if(doc.getSnapshot().study!==started||pendingDrafts().length)throw Error('The project or its drafts changed while switching. Try the action again.');if(!alreadyPreserved)repository.memory.set(started.id,clone(started));doc.openStudy(study);repository.adoptVersion(study.id,version);opened=true;setPreview(null);setManager(null);setExportedRevision(0);location.hash='model';window.dispatchEvent(new CustomEvent('isimpa-project-opened'));navigation.current=false;await persist(doc.getSnapshot().study);}
  finally{navigation.current=false;if(!opened&&doc.getSnapshot().study!==started)void persist(doc.getSnapshot().study);}
 };
 const saveFile=async(filename?:string)=>{
  const token=++generation.current,study=clone(doc.getSnapshot().study);setBusy('Preparing project file…');try{const bytes=await encodeStudy(study);if(token!==generation.current)return;await decodeStudy(bytes);if(token!==generation.current)return;downloadBytes((filename?.trim()||study.name).replace(/[<>:"/\\|?*]/g,'-').replace(/\.isimpa-study$/i,'')+PROJECT_EXTENSION,bytes);exportedRevisions.current.set(study.id,study.revision);if(doc.getSnapshot().study.id===study.id)setExportedRevision(study.revision);setMessage('Project file exported with '+study.scenarios.length+' scenarios, '+study.runs.length+' captured runs and '+study.assets.length+' original assets.'+(doc.getSnapshot().study.revision!==study.revision?' Newer live edits remain in local recovery.':''));}finally{if(token===generation.current)setBusy('');}
 };
 const openFile=(file:File)=>perform(async()=>{
  const token=++generation.current,base=doc.getSnapshot().study;setBusy('Reading '+file.name+'…');setMessage('');
  try{
   if(file.size>64*1024*1024)throw Error('Use a project file up to 64 MB in this browser prototype.');const bytes=new Uint8Array(await file.arrayBuffer());let opened:OpenPreview;
   if(/\.proj$/i.test(file.name)){const legacy=await readLegacyProject(bytes,file.name);opened={...legacy,filename:file.name,ack:false};}
   else if(/\.json$/i.test(file.name)){const p=JSON.parse(new TextDecoder().decode(bytes)) as Project;if(p.schema!==2)throw Error('This prototype input version is not supported.');const project=upgradeProject(clone(p));validateProject(project);const study=createStudy(project);study.assets.push(await assetFromBytes(file.name,'attachment',bytes));opened={study,filename:file.name,ack:true,notices:['Older prototype input file: geometry, materials, sources and settings are retained. This format did not save run history; no historical results are invented.'],details:[]};}
   else{const study=await decodeStudy(bytes);opened={study,filename:file.name,ack:true,notices:['Integrity checked. Scenarios, frozen runs and original imports are included.'],details:[]};}
   if(token!==generation.current)return;if(doc.getSnapshot().study!==base)throw Error('The project changed while this file was being read. Open it again to review against the current state.');
   await saveQueue.current;try{const local=await repository.load(opened.study.id);opened.conflict=canonicalJson(local)!==canonicalJson(opened.study);}catch{}
   if(doc.getSnapshot().study!==base)throw Error('The project changed while checking this file. Open it again.');opened.baseProjectId=base.id;opened.baseRevision=base.revision;setPreview(opened);setManager(null);
  }catch(e){if(token===generation.current)setMessage('Could not open '+file.name+': '+errorText(e),'error');}finally{if(token===generation.current)setBusy('');}
 });
 const openRecent=async(id:string)=>{await saveQueue.current;const study=await repository.load(id).catch(()=>{const cached=repository.memory.get(id);if(!cached)throw Error('The local project could not be recovered.');return clone(cached)});await activate(study);};
 const acceptPreview=async(asCopy:boolean)=>{if(!preview)return;const current=doc.getSnapshot().study;if(current.id!==preview.baseProjectId||current.revision!==preview.baseRevision)throw Error('The project changed during file review. Close this preview and open the file again.');if(preview.conflict&&!asCopy)throw Error('Open this file as a separate copy to preserve the different local version.');const opened=preview.study;await activate(asCopy?copyStudy(opened):opened);setLastOpenedFile({projectId:doc.getSnapshot().study.id,at:new Date().toISOString(),scenarios:opened.scenarios.length,runs:opened.runs.length});setMessage('Opened '+opened.name+'. Original imported files are preserved.');};
 const duplicate=async(name:string)=>{await activate(copyStudy(doc.getSnapshot().study,name));setMessage('Created an independent project copy. Captured runs retain their original context.');};
 const openStoredVersion=async()=>{
  navigationGuard.current();await saveQueue.current;const working=doc.getSnapshot().study,stored=await repository.load(working.id,true),safeCopy=copyStudy(working,working.name+' · this window');
  try{await repository.save(safeCopy)}catch{repository.memory.set(safeCopy.id,safeCopy);repository.unsaved.add(safeCopy.id)}
  if(doc.getSnapshot().study!==working)throw Error('The project changed during this review. Its working copy was retained; try again.');
  repository.unsaved.delete(working.id);try{await activate(stored,true);setMessage('Opened the saved version. Your preceding work was retained as “'+safeCopy.name+'”.');}catch(e){repository.memory.set(working.id,working);repository.unsaved.add(working.id);throw e;}
 };
 const value:Lifecycle={status,error,ready,records,manager,setManager,open:()=>input.current?.click(),openFile,preview,setPreview,acceptPreview,busy,message,messageKind,setMessage,saveFile,activate,openRecent,refresh,repository,perform,registerAction:action=>actionRef.current=action,action:name=>actionRef.current(name),guide,setGuide,exportedRevision,duplicate,downloadAsset:asset=>downloadBytes(asset.name,base64ToBytes(asset.dataBase64)),cancelRead:()=>{generation.current++;setBusy('');setMessage('File operation cancelled. The project was not replaced.')} ,registerNavigationGuard:guard=>navigationGuard.current=guard,retryLocalSave:()=>persist(doc.getSnapshot().study,true),openStoredVersion,lastOpenedFile};
 return <Context.Provider value={value}>{ready?children:<div className="project-startup"><strong>I-Simpa</strong><span>Restoring your local project…</span></div>}
  <input ref={input} type="file" accept=".isimpa-study,.proj,.json" hidden aria-label="Open project file" onChange={event=>{const file=event.target.files?.[0];event.target.value='';if(file)openFile(file)}}/>
  {guardOpen&&<LifecycleModal title="Finish your edits" onClose={()=>{setGuardOpen(false);queuedGuard.current=null}}><div className="draft-review"><p>These drafts are separate from the saved project. Apply or discard them before continuing.</p>{pendingDrafts().map(draft=><div className="draft-row" key={draft.id}><strong>{draft.label}</strong><div>{draft.apply&&<button onClick={()=>{try{draft.apply?.();setGuardError('')}catch(e){setGuardError(errorText(e))}}}>Apply</button>}<button onClick={()=>draft.discard()}>Discard</button><button onClick={()=>{setGuardOpen(false);queuedGuard.current=null;draft.edit()}}>Edit</button></div></div>)}{guardError&&<p role="alert">{guardError}</p>}</div><footer><button onClick={()=>{setGuardOpen(false);queuedGuard.current=null}}>Cancel</button><button disabled={!!pendingDrafts().length} onClick={()=>{setGuardOpen(false);const operation=queuedGuard.current;queuedGuard.current=null;void operation?.()}}>Continue</button></footer></LifecycleModal>}
 </Context.Provider>;
}
