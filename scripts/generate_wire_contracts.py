#!/usr/bin/env python3
"""Generate TypeScript DTOs and structural decoder from the authoritative wire schema."""
from pathlib import Path
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'src/workbench/isimpa_workbench/schemas/workbench-wire-v1.schema.json'
TARGET = ROOT / 'src/workbench-web/src/native-contract.generated.ts'
sys.path.insert(0,str(ROOT/'src/workbench'))
from isimpa_workbench.wire_contract import schema_fingerprint


def ts(s):
    if '$ref' in s: return s['$ref'].split('/')[-1]
    if 'enum' in s: return ' | '.join(json.dumps(v) for v in s['enum'])
    for key in ('oneOf', 'anyOf'):
        if key in s: return '(' + ' | '.join(ts(v) for v in s[key]) + ')'
    kind = s['type']
    if kind == 'array': return '(' + ts(s['items']) + ')[]'
    if kind == 'object':
        return '{ ' + '; '.join(json.dumps(k) + ('' if k in s['required'] else '?') + ': ' + ts(v) for k,v in s['properties'].items()) + ' }'
    return {'integer':'number', 'number':'number', 'boolean':'boolean', 'string':'string', 'null':'null'}[kind]


RUNTIME = r'''
export type WireMessage = Command | Reply | Event;
// Structural validation only. Python owns capability resolution and scientific/cross-field semantics.
function check(value: unknown, spec: any, path = '$'): void {
 if(spec.$ref) return check(value, (schema.$defs as any)[spec.$ref.split('/').pop()], path);
 for(const key of ['oneOf','anyOf']) if(spec[key]) {
  let count=0; for(const variant of spec[key]) try {check(value,variant,path);count++} catch {}
  if(count===0 || key==='oneOf' && count!==1) throw Error(path+': unsupported or malformed variant');return;
 }
 const kind=spec.type, valid=kind==='object'?value!==null&&typeof value==='object'&&!Array.isArray(value):kind==='array'?Array.isArray(value):kind==='null'?value===null:kind==='integer'?typeof value==='number'&&Number.isSafeInteger(value):kind==='number'?typeof value==='number'&&Number.isFinite(value):typeof value===kind;
 if(kind&&!valid) throw Error(path+': expected '+kind);
 if(spec.enum&&!spec.enum.some((x:unknown)=>x===value)) throw Error(path+': unknown enum value');
 if(kind==='object') {
  const object=value as Record<string,unknown>;
  if(Object.keys(object).some(k=>!Object.hasOwn(spec.properties,k))||spec.required.some((k:string)=>!Object.hasOwn(object,k)))throw Error(path+': unknown or missing fields');
  for(const [k,v]of Object.entries(object))check(v,spec.properties[k],path+'.'+k);
 }else if(kind==='array') {
  const array=value as unknown[];if(array.length<(spec.minItems??0)||array.length>(spec.maxItems??1000000))throw Error(path+': invalid array length');array.forEach((v,i)=>check(v,spec.items,path+'['+i+']'));
 }else if(kind==='string') {
  const text=value as string, match=spec.pattern?text.match(new RegExp(spec.pattern)):null;
  if(Array.from(text).length<(spec.minLength??0)||Array.from(text).length>(spec.maxLength??1000000)||Array.from(text).some(c=>{const p=c.codePointAt(0)!;return p>=0xd800&&p<=0xdfff})||spec.pattern&&(!match||match[0]!==text))throw Error(path+': invalid string');
 }else if(kind==='number'||kind==='integer') {if((value as number)<(spec.minimum??-Infinity)||(value as number)>(spec.maximum??Infinity))throw Error(path+': numeric bound exceeded');}
}
export function assertWireMessage(value:unknown):asserts value is WireMessage {check(value,schema)}
export function assertDefinition(value:unknown,name:keyof typeof schema.$defs):void {check(value,schema.$defs[name])}
export const frequencySelectionKey=(v?:FrequencySelection)=>!v?'legacy':v.kind==='single'?'single:'+v.hz:v.kind==='range'?'range:'+v.fromHz+':'+v.toHz:'broadband';
export function acceptsResultPage(value:unknown,query:Pick<ResultPage,'datasetId'|'runId'|'queryId'|'generation'|'bandId'|'frequencySelection'>):value is ResultPage {
 check(value,schema.$defs.ResultPage);const page=value as ResultPage;
 if(page.values.length!==page.validity.length||page.offset+page.values.length>page.total||page.values.some((v,i)=>(page.validity[i]==='valid')!==(v!==null)))throw Error('Result page validity/bounds mismatch');
 return page.datasetId===query.datasetId&&page.runId===query.runId&&page.queryId===query.queryId&&page.generation===query.generation&&page.bandId===query.bandId&&frequencySelectionKey(page.frequencySelection)===frequencySelectionKey(query.frequencySelection);
}
export async function verifyBinaryBuffer(bytes:ArrayBuffer,descriptor:BufferRef):Promise<void> {
 check(descriptor,schema.$defs.BufferRef);const size=descriptor.shape.reduce((a,b)=>a*b,1)*({float64:8,float32:4,uint32:4,uint8:1}[descriptor.dtype]);
 if(!Number.isSafeInteger(size)||size>128*1024*1024||size!==descriptor.bytes||bytes.byteLength!==size)throw Error('Buffer shape/byte mismatch');
 const digest=await crypto.subtle.digest('SHA-256',bytes),hash=Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('');if(hash!==descriptor.sha256)throw Error('Buffer integrity failed');
}
'''


def generate():
    raw=SOURCE.read_bytes();s=json.loads(raw)
    header='// Generated by I-Simpa/scripts/generate_wire_contracts.py. Do not edit.\n// Schema SHA-256: '+schema_fingerprint(raw)+'\nexport const WIRE_SCHEMA_SHA256 = '+json.dumps(schema_fingerprint(raw))+';\n'
    declarations='\n'.join('export type '+name+' = '+ts(spec)+';' for name,spec in s['$defs'].items())
    return header+declarations+'\nconst schema = '+json.dumps(s,separators=(',',':'))+' as const;\n'+RUNTIME


if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args();text=generate()
    if args.check:
        if not TARGET.exists() or TARGET.read_text()!=text: raise SystemExit('Generated TypeScript contract is stale; run scripts/generate_wire_contracts.py')
        print('TypeScript contract matches schema')
    else:
        TARGET.write_text(text);print(TARGET)
