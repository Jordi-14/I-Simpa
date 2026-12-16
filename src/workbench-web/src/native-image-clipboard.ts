import {desktop} from './desktop-bridge';
import type { SceneEngine } from './scene';

export async function copyViewImage(scene: Pick<SceneEngine, 'exportViewImage'>, width: number, height: number) {
    if(desktop()){const blob=await (await fetch(scene.exportViewImage(width,'png',height))).blob();const bytes=new Uint8Array(await blob.arrayBuffer());let text='';for(let i=0;i<bytes.length;i+=32768)text+=String.fromCharCode(...bytes.subarray(i,i+32768));await desktop()!.request('clipboard-png',{base64:btoa(text)});return;}
    if (!navigator.clipboard?.write || typeof ClipboardItem === 'undefined')
        throw Error('Image copying is not available in this browser.');
    const image = fetch(scene.exportViewImage(width, 'png', height)).then(response => response.blob());
    try { await navigator.clipboard.write([new ClipboardItem({ 'image/png': image })]); }
    catch (error) {
        if (error instanceof DOMException && error.name === 'NotAllowedError')
            throw Error('Image copying was blocked. Allow clipboard access for this app and try again.');
        throw error;
    }
}
