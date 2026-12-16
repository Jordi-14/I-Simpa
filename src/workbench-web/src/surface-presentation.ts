import type {Entity} from './domain';
/** Shared display policy. These hints never alter acoustic geometry or inputs. */
export function surfacePresentation({role,style,selected=false,visible=true,enabled=true,review=false}:{role?:Entity['role'];style:'xray'|'solid'|'wire';selected?:boolean;visible?:boolean;enabled?:boolean;review?:boolean}){
 let opacity=style==='xray'?(role==='roof'?.045:role==='tier'||role==='stage'||role==='balcony'?.78:role==='treatment'?.7:role==='floor'?.52:role==='glazing'?.12:.18):.93;
 if(style==='wire')opacity=.015;
 if(selected)opacity=.48;
 if(!visible)opacity=.10;
 return {opacity:review?.025:enabled?opacity:Math.min(opacity,selected?.28:.055),depthWrite:opacity>.8};
}
