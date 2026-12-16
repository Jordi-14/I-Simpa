import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import ts from 'typescript';
await fs.writeFile('qa/.bands-test.mjs',ts.transpileModule(await fs.readFile('src/bands.ts','utf8'),{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}}).outputText);
const {THIRD_OCTAVE_BANDS:B,LEGACY_DEMO_BANDS:L,migrateSpectrum,interpolateMissing,exampleSpectrum}=await import('./.bands-test.mjs?'+Date.now());const checks=[];const pass=n=>{checks.push(n);console.log('PASS '+n)};
try{
 const xml=await fs.readFile('../../src/isimpa/resources/appconst.xml','utf8');const native=[...new Set([...xml.matchAll(/<p name="(\d+)" eid="52"/g)].map(m=>Number(m[1])))].sort((a,b)=>a-b);assert.deepEqual(B,native);assert.equal(B.length,27);pass('27 bands match the native I-Simpa material database');
 const old=[.1,.2,.3,.4,.5,.6],m=migrateSpectrum(old);L.forEach((f,i)=>assert.equal(m[B.indexOf(f)],old[i]));assert.equal(m.filter(v=>v!==null).length,6);pass('Legacy six-band coefficients keep their frequency identities');assert.equal(m[B.indexOf(160)],null);pass('Missing third-octave data is not filled with zero or invented values');
 const input=B.map(()=>null);input[B.indexOf(125)]=.2;input[B.indexOf(500)]=.8;const before=JSON.stringify(input),selected=[B.indexOf(250)],filled=interpolateMissing(input,selected);assert.equal(filled[B.indexOf(250)],.5);pass('Selected target uses logarithmic-frequency interpolation');assert.equal(filled[B.indexOf(315)],null);pass('Unselected missing bands remain untouched');assert.equal(filled[B.indexOf(125)],.2);assert.equal(filled[B.indexOf(500)],.8);pass('Known anchors remain unchanged');assert.equal(JSON.stringify(input),before);pass('Interpolation does not mutate source data');assert.equal(interpolateMissing(input,[0])[0],.2);pass('Selected low end bands hold the nearest known value');assert.equal(interpolateMissing(input,[B.indexOf(125)])[B.indexOf(125)],.2);pass('Selected existing values are not overwritten');
 const zero=B.map(()=>null);zero[B.indexOf(125)]=0;zero[B.indexOf(500)]=1;assert.equal(interpolateMissing(zero,[B.indexOf(250)])[B.indexOf(250)],.5);pass('A true zero remains a valid interpolation anchor');assert.ok(exampleSpectrum(old).every(Number.isFinite));pass('Illustrative example curves expand separately from custom data');
 const ends=B.map(()=>null);ends[B.indexOf(125)]=.1;ends[B.indexOf(4000)]=.5;
 const upper=B.flatMap((f,i)=>f>4000?[i]:[]),high=interpolateMissing(ends,upper);
 upper.forEach(i=>assert.equal(high[i],.5));pass('All selected bands above 4 kHz hold its 0.5 value');
 const lower=B.flatMap((f,i)=>f<125?[i]:[]),low=interpolateMissing(ends,lower);
 lower.forEach(i=>assert.equal(low[i],.1));pass('Bands below the first known value hold the nearest low end');
 const sparse=interpolateMissing(ends,[B.indexOf(8000),B.indexOf(10000)]);
 assert.equal(sparse[B.indexOf(8000)],.5);assert.equal(sparse[B.indexOf(10000)],.5);assert.equal(sparse[B.indexOf(6300)],null);assert.equal(sparse[B.indexOf(12500)],null);pass('End filling changes only selected bands');
 const one=B.map(()=>null);one[B.indexOf(4000)]=.5;
 assert.ok(interpolateMissing(one).every(v=>v===.5));assert.equal(one[0],null);pass('One known anchor fills selected bands on both sides without mutating it');
 assert.ok(interpolateMissing(B.map(()=>null)).every(v=>v===null));pass('A completely empty spectrum remains empty');
 const zeroEnd=B.map(()=>null);zeroEnd[B.indexOf(1000)]=0;
 const zeroFilled=interpolateMissing(zeroEnd,[0,B.length-1]);assert.equal(zeroFilled[0],0);assert.equal(zeroFilled.at(-1),0);pass('Zero is preserved when holding either end');
 const noise=B.map(()=>null);noise[B.indexOf(4000)]=-10;assert.equal(interpolateMissing(noise,[B.indexOf(10000)])[B.indexOf(10000)],-10);pass('Held noise levels preserve negative dB values');
 assert.deepEqual(interpolateMissing(ends,[]),ends);pass('An empty band selection changes nothing');
 await fs.writeFile('qa/band-contracts-results.json',JSON.stringify({passed:checks.length,checks},null,2)+'\n');
}finally{await fs.unlink('qa/.bands-test.mjs')}
