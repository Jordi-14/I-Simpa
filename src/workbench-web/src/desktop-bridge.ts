import type {Context, ProjectSnapshot} from './native-client';
export interface DesktopReply {cancelled?:boolean;project?:ProjectSnapshot;path?:string}
declare global {interface Window {isimpaDesktop?:{request<T=DesktopReply>(op:string,args?:unknown):Promise<T>};__isimpaDesktopState?:()=>{dirty:boolean;drafts:number;busy:boolean;activeJobs:number};__isimpaDesktopSaveForClose?:()=>Promise<boolean>}}
export const desktop=()=>typeof window==='undefined'?undefined:window.isimpaDesktop;
export const desktopSave=(context:Context,name:string,force=false)=>desktop()!.request<DesktopReply>('save',{context,name,force});
