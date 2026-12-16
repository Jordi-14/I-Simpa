import {useSyncExternalStore} from 'react';
import {nativeLocales} from './native-locales.generated';
const listeners=new Set<()=>void>();
let language=typeof localStorage==='undefined'?'en':localStorage.getItem('isimpa.native.language')||'en';
if(!(language in nativeLocales))language='en';
export const t=(message:string)=>nativeLocales[language]?.[message]||message;
export function setNativeLanguage(value:string){if(!(value in nativeLocales))throw Error('Unknown language catalog');language=value;localStorage.setItem('isimpa.native.language',value);document.documentElement.lang=value;listeners.forEach(f=>f())}
const subscribe=(listener:()=>void)=>{listeners.add(listener);return()=>{listeners.delete(listener)}};
export function useNativeLanguage(){return [useSyncExternalStore(subscribe,()=>language),setNativeLanguage] as const}
export const nativeLanguages={en:'English',fr:'Français',pl:'Polski',pt_BR:'Português (Brasil)',zh_CN:'中文'};
