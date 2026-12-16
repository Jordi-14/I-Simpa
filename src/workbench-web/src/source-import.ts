import { THIRD_OCTAVE_BANDS as BANDS, Spectrum } from './bands';
import type { Entity, Vec3 } from './domain';
import { SourceModel, SourceAcoustics, flatSourceSpectrum, validateSource } from './source-model';

export interface LayoutImport {sources:Entity[];models:SourceModel[];warnings:string[];unit:string;convention:string}
export const SOURCE_LAYOUT_TEMPLATE='name,x,y,z,group,horizontal,vertical,roll,lw_db,delay_ms,trim_db,directivity\nFront fill,0,2,2.5,Sound system / Front fills,0,-10,0,90,0,-3,omni\n';
export const SOURCE_SPECTRUM_TEMPLATE='frequency_hz,lw_db,attenuation_db\n125,70,0\n500,75,0\n1000,78,3\n4000,70,0\n';
const finite=(text:string,label:string)=>{if(!text.trim()||!Number.isFinite(Number(text)))throw Error(label+' must be a finite number.');return Number(text);};
export function sourceCsv(text:string,delimiter=','):string[][] {
    if(text.length>8*1024*1024)throw Error('Use a source text file smaller than 8 MB.');
    const rows:string[][]=[];let row:string[]=[],value='',quoted=false;
    text=text.replace(/^\uFEFF/,'');
    for(let i=0;i<text.length;i++){
        const c=text[i];
        if(c==='"'){if(quoted&&text[i+1]==='"'){value+='"';i++;}else if(!quoted&&value.trim())throw Error('Unexpected quote in source file.');else quoted=!quoted;}
        else if(c===delimiter&&!quoted){row.push(value.trim());value='';}
        else if((c==='\n'||c==='\r')&&!quoted){row.push(value.trim());if(row.some(v=>v))rows.push(row);row=[];value='';if(c==='\r'&&text[i+1]==='\n')i++;}
        else value+=c;
    }
    if(quoted)throw Error('A quoted value is not closed.');
    row.push(value.trim());if(row.some(v=>v))rows.push(row);
    return rows;
}
function matrix(text:string){const line=text.trim().split(/\r?\n/)[0]||'';return sourceCsv(text,line.includes('\t')?'\t':line.includes(';')?';':',');}
function blankSource(name:string,position:Vec3):Entity {
    return {id:'import',kind:'source',name,position,rotation:[0,0,0],layer:'Sound system / Imported',enabled:true,visible:true,locked:false,
        source:{power:BANDS.map(()=>null),attenuation:BANDS.map(()=>0),trimDb:0,delayMs:0,directivity:'omni',reference:''}};
}
function easeRotation(v:number,h:number,r:number):Vec3{return [v,r,((h+360)%360)-180];}
export function parseSourceLayout(text:string,filename:string,unit='m',convention='workbench'):LayoutImport {
    if(/\.xld$/i.test(filename))return parseXld(text,filename);
    if(/\.json$/i.test(filename)){
        const json=JSON.parse(text),sources=Array.isArray(json)?json:json.entities?.filter((e:Entity)=>e.kind==='source')||json.sources;
        if(!Array.isArray(sources)||!sources.length||sources.length>200)throw Error('JSON must contain 1–200 source objects.');
        const result=structuredClone(sources) as Entity[];
        for(const e of result){
            if(e.kind!=='source'||!e.source)throw Error('Use a prototype source JSON export with full acoustic data.');
            if(typeof e.name!=='string'||!e.name.trim()||typeof e.layer!=='string'||!e.layer.trim()||![e.position,e.rotation].every(v=>Array.isArray(v)&&v.length===3&&v.every(n=>Number.isFinite(n)&&Math.abs(n)<=100000))||typeof e.enabled!=='boolean'||typeof e.visible!=='boolean'||typeof e.locked!=='boolean')throw Error('Source JSON needs names, groups, finite XYZ/angles and explicit active/visible/locked states.');
            validateSource(e.source);
        }
        if(json.sourceModels!==undefined&&(!Array.isArray(json.sourceModels)||json.sourceModels.some((m:SourceModel)=>!m||typeof m.id!=='string'||typeof m.name!=='string'||!['xhn','gll','spk'].includes(m.format)||!['decoded','needs-reader'].includes(m.status)||m.status==='decoded'&&!Array.isArray(m.balloon?.frequencies))))throw Error('Invalid source model definitions in JSON.');
        return {sources:result,models:json.sourceModels||[],warnings:['JSON coordinates and aiming use the workbench convention. Acoustic definitions are copied, not linked to the original study.'],unit:'m',convention:'Workbench · +Y at 0°'};
    }
    const rows=matrix(text),rawHeader=rows.shift()||[],header=rawHeader.map(s=>s.toLowerCase().replace(/[\s-]+/g,'_'));
    if(new Set(header).size!==header.length)throw Error('Source CSV headers must be unique.');
    const index=(key:string)=>header.indexOf(key),required=['name','x','y','z'];
    if(required.some(key=>index(key)<0))throw Error('Source layout CSV needs name, x, y and z headers. Download the template.');
    if(!rows.length||rows.length>200)throw Error('Import between 1 and 200 sources at a time.');
    const scale=({m:1,cm:.01,mm:.001,ft:.3048} as Record<string,number>)[unit];if(!scale)throw Error('Select the coordinate unit.');
    const sources=rows.map((row,i)=>{
        const get=(key:string)=>row[index(key)]||'',n=(key:string,fallback=0)=>get(key)?finite(get(key),'Row '+(i+2)+' '+key):fallback;
        if(!get('name').trim())throw Error('Every source needs a name.');
        const e=blankSource(get('name'),['x','y','z'].map(key=>finite(get(key),key)*scale) as Vec3),s=e.source!;
        e.layer=get('group')||e.layer;
        e.rotation=convention==='ease'?easeRotation(n('vertical'),n('horizontal'),n('roll')):[n('vertical'),n('roll'),n('horizontal')];
        if(get('lw_db'))s.power=flatSourceSpectrum(n('lw_db'));
        s.trimDb=n('trim_db');s.delayMs=n('delay_ms');
        s.directivity=(get('directivity')||'omni') as SourceAcoustics['directivity'];
        if(get('model')){s.directivity='balloon';}
        s.imported={file:filename,format:'csv',modelName:get('model')||undefined,levelBasis:'Lw dB re 1 pW',raw:[['LengthUnit',unit],['AimingConvention',convention],rawHeader,row]};
        s.reference=filename;validateSource(s);return e;
    });
    const unknown=header.filter(key=>!['name','x','y','z','group','horizontal','vertical','roll','lw_db','delay_ms','trim_db','directivity','model'].includes(key));
    return {sources,models:[],unit,convention:convention==='ease'?'EASE · −Y at 0°; converted':'Workbench · +Y at 0°',warnings:['Coordinates use the selected unit. Missing Lw or model data stays unresolved; no loudspeaker is silently replaced.',...(unknown.length?['Unrecognized columns are retained in import provenance but are not applied: '+unknown.join(', ')]:[])]};
}
export function parseXld(text:string,filename:string):LayoutImport {
    const rows=sourceCsv(text).filter(row=>!row[0]?.startsWith(';'));
    const find=(key:string)=>rows.find(row=>row[0].toLowerCase()===key.toLowerCase());
    if(find('FileType')?.[1]!=='Loudspeakers'||find('Format')?.[1]!=='4.1'||find('LengthUnit')?.[1]!=='m')throw Error('Expected AFMG XLD 4.1: FileType Loudspeakers and LengthUnit m.');
    const sources:Entity[]=[];let block:string[][]=[];
    const finish=()=>{
        if(!block.length)return;
        const get=(key:string)=>block.find(row=>row[0].toLowerCase()===key.toLowerCase())?.slice(1);
        const label=get('Label')?.[0],pos=get('Position'),angles=get('Ver/Hor/Rot'),delay=get('Delay/Align'),filter=get('dB 1m'),model=get('Speaker')?.[0];
        if(!label||pos?.length!==3||angles?.length!==3||!model||delay?.length!==2||filter?.length!==21)throw Error('Each XLD source needs Label, Position, Ver/Hor/Rot, Speaker, Delay/Align and 21 dB 1m values.');
        const e=blankSource(label,pos.map(v=>finite(v,'XLD position')) as Vec3),s=e.source!;
        e.rotation=easeRotation(...angles.map(v=>finite(v,'XLD angle')) as [number,number,number]);
        s.delayMs=finite(delay[0],'XLD delay')+finite(delay[1],'XLD alignment')/1000;
        s.directivity='balloon';s.reference=filename;
        s.attenuation=BANDS.map(f=>f<100||f>10000?null:-finite(filter[BANDS.filter(v=>v>=100&&v<=10000).indexOf(f)],'XLD relative gain'));
        s.imported={file:filename,format:'xld',modelName:model,levelBasis:'Relative to speaker maximum; not absolute sound power',raw:structuredClone(block)};
        validateSource(s);sources.push(e);block=[];
    };
    for(const row of rows){if(row[0]==='Label'){finish();block=[row];}else if(block.length)block.push(row);}
    finish();if(!sources.length||sources.length>200)throw Error('XLD must contain 1–200 sources.');
    return {sources,models:[],unit:'m',convention:'EASE · −Y at 0°; converted',warnings:[
        'XLD contains model-relative filter levels, not absolute Lw. Power remains blank until you supply calibrated sound power.',
        'Speaker names, original angles, phase and filter rows are retained. Link their model files; GLL/SPK decoding needs a native adapter.',
        'The 21 filter bands cover 100 Hz–10 kHz. Unspecified end bands remain blank. No coordinates are mirrored.'
    ]};
}
export function parseSourceSpectrum(text:string):{power:Spectrum;attenuation:Spectrum} {
    const rows=matrix(text),first=rows[0]||[],hasHeader=!Number.isFinite(Number(first[0])),header=hasHeader?rows.shift()!.map(v=>v.toLowerCase()):['frequency_hz','lw_db'];
    const fi=header.findIndex(h=>/^(frequency_hz|frequency|hz)$/.test(h)),pi=header.findIndex(h=>/^(lw_db|lw|sound_power_db)$/.test(h)),ai=header.indexOf('attenuation_db');
    if(fi<0||pi<0)throw Error('Use frequency_hz,lw_db headers. SPL at 1 m or model-relative gain is not sound power.');
    const power:Spectrum=BANDS.map(()=>null),attenuation:Spectrum=BANDS.map(()=>0),seen=new Set<number>();
    if(!rows.length)throw Error('No spectrum values found.');
    for(const row of rows){const f=finite(row[fi]||'','Frequency'),i=BANDS.indexOf(f);if(i<0||seen.has(f))throw Error('Use unique supported frequencies from 50 Hz to 20 kHz.');seen.add(f);power[i]=row[pi]?.trim()?finite(row[pi],'Sound power'):null;if(ai>=0)attenuation[i]=row[ai]?.trim()?finite(row[ai],'Attenuation'):null;}
    validateSource({...blankSource('test',[0,0,0]).source!,power,attenuation});return {power,attenuation};
}
export async function readSourceModel(file:File):Promise<SourceModel> {
    const format=file.name.split('.').at(-1)?.toLowerCase();
    if(!['xhn','gll','spk'].includes(format||''))throw Error('Choose an I-Simpa XHN balloon or an EASE GLL/SPK model.');
    if(!file.size||file.size>8*1024*1024)throw Error('Use a non-empty model file up to 8 MB in this prototype.');
    const bytes=new Uint8Array(await file.arrayBuffer()),hash=await crypto.subtle.digest('SHA-256',bytes),sha256=[...new Uint8Array(hash)].map(n=>n.toString(16).padStart(2,'0')).join('');
    let binary='';for(let i=0;i<bytes.length;i+=16384)binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
    const model:SourceModel={id:'model-'+sha256.slice(0,16),name:file.name.replace(/\.[^.]+$/,''),filename:file.name,format:format as SourceModel['format'],sha256,dataBase64:btoa(binary),status:format==='xhn'?'decoded':'needs-reader'};
    if(format==='xhn')model.balloon=parseXhn(new TextDecoder().decode(bytes));
    return model;
}
export function parseXhn(text:string):NonNullable<SourceModel['balloon']> {
    const rows=sourceCsv(text).filter(row=>!row[0]?.startsWith(';')),data:NonNullable<SourceModel['balloon']>['rows']=[],frequencies=new Set<number>(),keys=new Set<string>();let frequency=0;
    for(const row of rows){
        if(row[0].toLowerCase()==='frequency'){frequency=finite(row[1],'XHN frequency');if(frequency<=0)throw Error('XHN frequencies must be positive.');}
        else if(/^\d+\s*(?:°|deg)?$/.test(row[0])&&frequency){
            if(row.length!==38)throw Error('XHN rows need an azimuth and 37 polar samples at 5° steps.');
            const phi=Number(row[0].replace(/[^\d.]/g,'')),key=frequency+':'+phi;
            if(phi<0||phi>360||phi%5||keys.has(key))throw Error('XHN azimuths must be unique 5° steps from 0° to 360°.');
            keys.add(key);frequencies.add(frequency);data.push({frequency,phi,values:row.slice(1).map(v=>finite(v,'XHN sample'))});
        }
    }
    if(!data.length||data.length>8000)throw Error('No supported XHN balloon data found, or file is too large.');
    for(const f of frequencies)for(let phi=0;phi<360;phi+=5)if(!keys.has(f+':'+phi))throw Error('XHN is incomplete: every frequency needs azimuths 0°–355° in 5° steps.');
    return {frequencies:[...frequencies].sort((a,b)=>a-b),rows:data,step:5};
}
