import {assertStudyStructure,newIdentity,studyProject,now,canonicalJson,type Study,type StudyAsset} from './study-model';
import {validateStudy} from './study-files';

export interface ProjectRecord {id:string;name:string;modifiedAt:string;savedAt:string;version:number;writer:string;study:Omit<Study,'runs'|'assets'>;runIds:string[];assetIds:string[];assetDescriptors?:Omit<StudyAsset,'dataBase64'>[];archived?:boolean}
export interface RecoveryRecord {id:string;projectId:string;createdAt:string;record:ProjectRecord}
export class ProjectConflictError extends Error{constructor(message:string){super(message);this.name='ProjectConflictError';}}
const request=<T>(r:IDBRequest<T>)=>new Promise<T>((resolve,reject)=>{r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error)});
const completion=(tx:IDBTransaction)=>new Promise<void>((resolve,reject)=>{tx.oncomplete=()=>resolve();tx.onerror=tx.onabort=()=>reject(tx.error||Error('Local transaction did not complete.'))});
export class ProjectRepository {
 private database:IDBDatabase|null=null;private opening?:Promise<void>;private versions=new Map<string,number>();
 readonly writer=newIdentity('window');readonly memory=new Map<string,Study>();
 readonly unsaved=new Set<string>();
 async open(){
  if(this.database)return;if(this.opening)return this.opening;
  this.opening=new Promise<void>((resolve,reject)=>{if(!globalThis.indexedDB){reject(Error('Local project storage is unavailable in this browser.'));return;}const r=indexedDB.open('isimpa-workbench-projects',1);r.onupgradeneeded=()=>{for(const name of ['projects','runs','assets','recovery','meta'])if(!r.result.objectStoreNames.contains(name))r.result.createObjectStore(name,{keyPath:'id'});};r.onsuccess=()=>{this.database=r.result;this.database.onversionchange=()=>this.database?.close();resolve();};r.onerror=()=>reject(r.error);r.onblocked=()=>reject(Error('Close the other Workbench tab to upgrade local storage.'));});return this.opening;
 }
 async activeId(){await this.open();const tx=this.database!.transaction('meta');return (await request(tx.objectStore('meta').get('active')))?.value as string|undefined;}
 async list():Promise<ProjectRecord[]>{await this.open();const tx=this.database!.transaction('projects'),records=await request(tx.objectStore('projects').getAll()) as ProjectRecord[];for(const id of this.unsaved){const working=this.memory.get(id);if(!working)continue;const existing=records.findIndex(r=>r.id===id),record:ProjectRecord={id,name:working.name,modifiedAt:working.modifiedAt,savedAt:'',version:working.revision,writer:this.writer,study:working,runIds:working.runs.map(r=>r.id),assetIds:working.assets.map(a=>a.id)};if(existing>=0)records[existing]=record;else records.push(record);}return records.sort((a,b)=>b.modifiedAt.localeCompare(a.modifiedAt));}
 async load(id:string,savedOnly=false):Promise<Study>{
  if(!savedOnly&&this.unsaved.has(id)&&this.memory.has(id))return structuredClone(this.memory.get(id)!);
  await this.open();const tx=this.database!.transaction(['projects','runs','assets']);const record=await request(tx.objectStore('projects').get(id)) as ProjectRecord|undefined;if(!record)throw Error('The local project is unavailable.');
  const [runs,assets]=await Promise.all([Promise.all(record.runIds.map(key=>request(tx.objectStore('runs').get(key)))),Promise.all(record.assetIds.map(key=>request(tx.objectStore('assets').get(key))))]);
  if(runs.some(r=>!r)||assets.some(a=>!a))throw Error('Local project data is incomplete. Open a saved project file or recover an earlier revision.');
  const study={...record.study,runs:runs.map(r=>r.value),assets:assets.map(a=>({...a.value,...record.assetDescriptors?.find(d=>d.id===a.id)}))} as Study;validateStudy(study);return study;
 }
 async checkoutVersion(study:Study):Promise<number|undefined>{
  await this.open();const tx=this.database!.transaction('projects'),record=await request(tx.objectStore('projects').get(study.id)) as ProjectRecord|undefined;
  if(!record)return undefined;
  if(this.unsaved.has(study.id)){const working=this.memory.get(study.id);if(working&&canonicalJson(working)===canonicalJson(study))return this.versions.get(study.id);throw new ProjectConflictError('A newer working copy is held in this window. Keep it as a separate project before opening the saved version.');}
  const {runs,assets,...metadata}=study,descriptors=assets.map(({dataBase64:_data,...descriptor})=>descriptor);
  if(canonicalJson(record.study)!==canonicalJson(metadata)||canonicalJson(record.runIds)!==canonicalJson(runs.map(r=>r.id))||canonicalJson(record.assetIds)!==canonicalJson(assets.map(a=>a.id))||record.assetDescriptors&&canonicalJson(record.assetDescriptors)!==canonicalJson(descriptors))throw new ProjectConflictError('The local project changed while opening it. Review the latest saved version or open a separate copy.');
  return record.version;
 }
 adoptVersion(id:string,version:number|undefined){if(version===undefined)this.versions.delete(id);else this.versions.set(id,version);}
 async save(study:Study){
  assertStudyStructure(study);this.memory.set(study.id,structuredClone(study));this.unsaved.add(study.id);await this.open();
  const tx=this.database!.transaction(['projects','runs','assets','recovery','meta'],'readwrite'),done=completion(tx),projects=tx.objectStore('projects');
  try{
   const existing=await request(projects.get(study.id)) as ProjectRecord|undefined,expected=this.versions.get(study.id);
   if(existing&&expected!==existing.version){tx.abort();await done.catch(()=>{});throw new ProjectConflictError('This project changed in another window. Open the saved version or keep your work as a separate project copy.');}
   const {runs,assets,...metadata}=study;const record:ProjectRecord={id:study.id,name:study.name,modifiedAt:study.modifiedAt,savedAt:now(),version:(existing?.version||0)+1,writer:this.writer,study:metadata,runIds:runs.map(r=>r.id),assetIds:assets.map(a=>a.id),assetDescriptors:assets.map(({dataBase64:_data,...descriptor})=>descriptor)};
   for(const run of runs){const store=tx.objectStore('runs'),old=await request(store.get(run.id));if(old&&canonicalJson(old.value)!==canonicalJson(run))throw Error('An immutable run identity refers to changed data.');if(!old)store.put({id:run.id,value:run});}
   for(const asset of assets){const store=tx.objectStore('assets'),old=await request(store.get(asset.id));if(old&&(old.value.sha256!==asset.sha256||old.value.dataBase64!==asset.dataBase64))throw Error('An imported asset identity refers to different data.');if(!old)store.put({id:asset.id,value:asset});}
   if(existing&&existing.study.revision!==study.revision){const backups=tx.objectStore('recovery');backups.put({id:newIdentity('recovery'),projectId:study.id,createdAt:existing.savedAt,record:existing});const all=await request(backups.getAll()) as RecoveryRecord[];const older=all.filter(b=>b.projectId===study.id).sort((a,b)=>b.createdAt.localeCompare(a.createdAt));older.slice(9).forEach(b=>backups.delete(b.id));}
   projects.put(record);tx.objectStore('meta').put({id:'active',value:study.id});await done;this.versions.set(study.id,record.version);if(this.memory.get(study.id)?.revision===study.revision)this.unsaved.delete(study.id);
  }catch(error){try{tx.abort()}catch{}await done.catch(()=>{});throw error;}
 }
 async recoveries(id:string){await this.open();const tx=this.database!.transaction('recovery');return (await request(tx.objectStore('recovery').getAll()) as RecoveryRecord[]).filter(b=>b.projectId===id).sort((a,b)=>b.createdAt.localeCompare(a.createdAt));}
 async loadRecovery(backup:RecoveryRecord):Promise<Study>{
  const tx=this.database!.transaction(['runs','assets']);const [runs,assets]=await Promise.all([Promise.all(backup.record.runIds.map(id=>request(tx.objectStore('runs').get(id)))),Promise.all(backup.record.assetIds.map(id=>request(tx.objectStore('assets').get(id))))]);
  if(runs.some(r=>!r)||assets.some(a=>!a))throw Error('This recovery revision has missing data.');const study={...backup.record.study,runs:runs.map(r=>r.value),assets:assets.map(a=>({...a.value,...backup.record.assetDescriptors?.find(d=>d.id===a.id)}))} as Study;validateStudy(study);return study;
 }
 async archive(id:string,archived:boolean){await this.open();const tx=this.database!.transaction('projects','readwrite'),done=completion(tx),store=tx.objectStore('projects'),record=await request(store.get(id));if(record)store.put({...record,archived});await done;}
 async removeInactive(id:string,expectedVersion:number){await this.open();if(await this.activeId()===id)throw Error('Open another project before removing the current project.');const tx=this.database!.transaction(['projects','recovery'],'readwrite'),done=completion(tx);try{const store=tx.objectStore('projects'),record=await request(store.get(id)) as ProjectRecord|undefined;if(!record||record.version!==expectedVersion)throw Error('The saved project changed. Refresh and review it again.');store.delete(id);const recovery=tx.objectStore('recovery'),rows=await request(recovery.getAll()) as RecoveryRecord[];rows.filter(r=>r.projectId===id).forEach(r=>recovery.delete(r.id));await done;this.memory.delete(id);this.unsaved.delete(id);this.versions.delete(id);}catch(e){try{tx.abort()}catch{}await done.catch(()=>{});throw e;}}
 close(){this.database?.close();}
}
