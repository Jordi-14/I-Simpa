import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath}from'node:url';
import {createRequire}from'node:module';
import assert from'node:assert/strict';
import ts from'typescript';

const pkg=fileURLToPath(new URL('../',import.meta.url)),root=path.resolve(pkg,'../..');
const golden=JSON.parse(await fs.readFile(root+'/tests/ui/compact-menu-baseline.json','utf8'));
const temporary=await fs.mkdtemp(path.join(os.tmpdir(),'isimpa-menu-contract-'));
try{
 for(const name of ['model-commands','workbench-menus','native-menus']){
  const text=await fs.readFile(pkg+'src/'+name+'.ts','utf8');
  await fs.writeFile(temporary+'/'+name+'.js',ts.transpileModule(text,{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2020}}).outputText);
 }
 const req=createRequire(temporary+'/entry.cjs'),{nativeApplicationMenus}=req('./native-menus');
 for(const[key,expected]of Object.entries(golden)){
  const[workspace,resultMode]=key.split('/'),menus=nativeApplicationMenus(workspace,{tableVisible:true,resultMode,userTools:[{id:'custom',name:'Custom action',hook:'manual'}]},()=>true,s=>s,()=> 'Unavailable');
  assert.deepEqual(menus.map(m=>m.id),['File','Edit','Create','View','Tools','Help']);
  for(const menu of menus){
   for(const id of expected[menu.id])assert(menu.items.some(c=>c.id===id),key+' lost '+menu.id+'/'+id);
   assert.equal(new Set(menu.items.map(c=>c.id)).size,menu.items.length,'Duplicate command in '+menu.id);
   assert(menu.items.every(c=>c.label.trim().length&&typeof c.enabled==='boolean'));
  }
  const items=id=>menus.find(m=>m.id===id).items;
  assert(items('File').some(c=>c.id==='cad-layout'));assert(items('File').some(c=>c.id==='export-legacy'));
  assert(items('Tools').some(c=>c.id==='user-tool:custom'));
  if(workspace!=='model')assert(items('Create').every(c=>!c.enabled&&c.reason));
  console.log('PASS',key,'retains its pre-change command routes');
 }
 const disabled=nativeApplicationMenus('model',{},()=>false,s=>s,()=> 'Open a project first.');
 assert(disabled.every(m=>m.items.every(c=>!c.enabled&&c.reason)));
 assert.deepEqual(JSON.parse(JSON.stringify(disabled)),disabled.map(m=>({...m,items:m.items.map(c=>Object.fromEntries(Object.entries(c).filter(([,v])=>v!==undefined)))})));
 console.log('PASS disabled context and native JSON transport');
}finally{await fs.rm(temporary,{recursive:true,force:true})}
