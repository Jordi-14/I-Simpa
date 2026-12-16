import React, { useEffect, useState } from 'react';
import type { NativeClient } from './native-client';
import type { WorkspaceReport } from './native-contract.generated';

/** Asset transport preserves long lines and every source byte outside wire Scalars. */
export function NativeTextAsset({client,report}:{client:NativeClient;report:WorkspaceReport}){
 const [text,setText]=useState<string|null>(null),[error,setError]=useState(''),[encoding,setEncoding]=useState('UTF-8');
 const asset=report.asset;
 useEffect(()=>{
  const controller=new AbortController();setText(null);setError('');setEncoding('UTF-8');
  if(!asset)return;
  (async()=>{
   const bytes=await(await client.request('/api/v1/assets/'+asset.assetId,{signal:controller.signal})).arrayBuffer();
   const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))).map(v=>v.toString(16).padStart(2,'0')).join('');
   if(bytes.byteLength!==asset.bytes||digest!==asset.sha256)throw Error('The retained text does not match its captured byte count and SHA-256. Reload the catalog.');
   let decoded:string,usedEncoding='UTF-8';
   try{decoded=new TextDecoder('utf-8',{fatal:true}).decode(bytes)}catch{decoded=new TextDecoder('windows-1252').decode(bytes);usedEncoding='Windows-1252 preview (source is not valid UTF-8)'}
   if(!controller.signal.aborted){setEncoding(usedEncoding);setText(decoded)}
  })().catch(e=>{if(!controller.signal.aborted)setError(String(e))});
  return()=>controller.abort();
 },[client,asset?.assetId,asset?.sha256]);
 return <section aria-label="Retained text viewer">{error?<p role="alert">{error}</p>:text===null?<p role="status">Loading complete retained text…</p>:<><p className="micro">{asset?.bytes.toLocaleString()} original bytes · {text.split(/\r\n|\r|\n/).length.toLocaleString()} lines · {encoding} · SHA-256 verified</p><pre aria-label="Complete retained source" tabIndex={0} style={{whiteSpace:'pre-wrap',overflowWrap:'anywhere',maxHeight:'60vh',overflow:'auto',fontSize:12,padding:12,background:'#f4f7f9'}}>{text}</pre></>}</section>;
}
