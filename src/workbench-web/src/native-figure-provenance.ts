/** Embed the captured measurement definition in a standard PNG iTXt chunk. */
export function pngWithProvenance(png:Uint8Array,metadata:unknown):Uint8Array {
 const signature=[137,80,78,71,13,10,26,10];
 if(!signature.every((v,i)=>png[i]===v))throw Error('Invalid PNG figure');
 const view=new DataView(png.buffer,png.byteOffset,png.byteLength);let end=8;
 while(end+12<=png.length){const size=view.getUint32(end);if(size>png.length-end-12)throw Error('Truncated PNG figure');if(String.fromCharCode(...png.slice(end+4,end+8))==='IEND')break;end+=size+12;}
 if(end+12!==png.length)throw Error('Missing PNG end chunk');
 const text=new TextEncoder().encode('I-Simpa provenance\0\0\0\0\0'+JSON.stringify(metadata));
 const chunk=new Uint8Array(text.length+12),header=new DataView(chunk.buffer);header.setUint32(0,text.length);chunk.set([105,84,88,116],4);chunk.set(text,8);
 let crc=0xffffffff;
 for(const byte of chunk.slice(4,-4)){crc^=byte;for(let bit=0;bit<8;bit++)crc=crc&1?0xedb88320^(crc>>>1):crc>>>1;}
 header.setUint32(chunk.length-4,(crc^0xffffffff)>>>0);
 const output=new Uint8Array(png.length+chunk.length);output.set(png.slice(0,end));output.set(chunk,end);output.set(png.slice(end),end+chunk.length);return output;
}
