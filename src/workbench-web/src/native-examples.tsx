import React from 'react';
import {LifecycleModal} from './lifecycle-ui';
import {Button} from './components';
export function NativeExamples({examples,busy,onOpen,onGuide,onClose}:{examples:{name:string;assetId:string;url:string}[];busy:boolean;onOpen:(id:string)=>void;onGuide:()=>void;onClose:()=>void}){
 return <LifecycleModal title="Examples" onClose={onClose}><p>Open a local example as a separate study. Its original file is protected.</p>{examples.length?examples.map(e=><div className="native-actions" key={e.assetId}><Button disabled={busy} onClick={()=>onOpen(e.assetId)}>{e.name}</Button><a href={e.url} target="_blank" rel="noopener noreferrer">Project reference</a></div>):<p>No downloaded examples are installed. Open the supplied Acceptance study.isimpa through File → Open project…</p>}<Button onClick={onGuide}>Step-by-step workflow guide</Button></LifecycleModal>
}
