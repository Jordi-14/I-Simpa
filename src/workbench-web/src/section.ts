import type {Project,Vec3} from './domain';

export type SectionAxis='x'|'y'|'z'|'xy'|'xz'|'yz'|'xny'|'xnz'|'ynz';
type DiagonalAxis=Exclude<SectionAxis,'x'|'y'|'z'>;
export interface SectionState {
 enabled:boolean;
 axis:SectionAxis;
 /** Signed perpendicular metres: sectionNormal(axis) dot worldPoint. */
 position:number;
 keep:'below'|'above';
 showPlane:boolean;
}
type SectionProject=Pick<Project,'origin'|'dimensions'>;
const diagonalScale=Math.SQRT1_2;
const normals:Record<SectionAxis,Vec3>={x:[1,0,0],y:[0,1,0],z:[0,0,1],xy:[diagonalScale,-diagonalScale,0],xz:[diagonalScale,0,-diagonalScale],yz:[0,diagonalScale,-diagonalScale],xny:[diagonalScale,diagonalScale,0],xnz:[diagonalScale,0,diagonalScale],ynz:[0,diagonalScale,diagonalScale]};
const labels:Record<SectionAxis,string>={x:'X',y:'Y',z:'Z',xy:'X = Y',xz:'X = Z',yz:'Y = Z',xny:'X = −Y',xnz:'X = −Z',ynz:'Y = −Z'};
const diagonalPairs:Record<DiagonalAxis,[string,string,boolean?]>={xy:['X','Y'],xz:['X','Z'],yz:['Y','Z'],xny:['X','Y',true],xnz:['X','Z',true],ynz:['Y','Z',true]};

/** Unit world normal; callers receive a copy they may safely transform. */
export function sectionNormal(axis:SectionAxis):Vec3 {return [...normals[axis]] as Vec3;}
export function isDiagonalSection(axis:SectionAxis):axis is DiagonalAxis {return axis!=='x'&&axis!=='y'&&axis!=='z';}
export function sectionLabel(axis:SectionAxis):string {return labels[axis];}

/** Signed perpendicular coordinate in metres, with subtraction/addition before scaling. */
export function sectionCoordinate(point:Vec3,axis:SectionAxis):number {
 switch(axis){
  case 'x':return point[0];case 'y':return point[1];case 'z':return point[2];
  case 'xy':return (point[0]-point[1])*diagonalScale;
  case 'xz':return (point[0]-point[2])*diagonalScale;
  case 'yz':return (point[1]-point[2])*diagonalScale;
  case 'xny':return (point[0]+point[1])*diagonalScale;
  case 'xnz':return (point[0]+point[2])*diagonalScale;
  case 'ynz':return (point[1]+point[2])*diagonalScale;
 }
}

/** Project every world bounding-box corner onto the same unit plane normal. */
export function sectionRange(project:SectionProject,axis:SectionAxis):{min:number;max:number} {
 const origin=project.origin??[0,0,0],values:number[]=[];
 for(const x of [origin[0],origin[0]+project.dimensions[0]])
  for(const y of [origin[1],origin[1]+project.dimensions[1]])
   for(const z of [origin[2],origin[2]+project.dimensions[2]])values.push(sectionCoordinate([x,y,z],axis));
 // Imported coordinates may carry sub-nanometre noise at world zero. Keep
 // literal zero equality planes reachable without changing any model vertices.
 const cleanZero=(value:number)=>Math.abs(value)<1e-9?0:value;
 return {min:cleanZero(Math.min(...values)),max:cleanZero(Math.max(...values))};
}

/** Equality planes start at literal zero only when it cuts through the model interior. */
export function sectionInitialPosition(project:SectionProject,axis:SectionAxis):number {
 const range=sectionRange(project,axis);
 return isDiagonalSection(axis)&&range.min<0&&range.max>0?0:range.min+(range.max-range.min)/2;
}
export function defaultSection(project:SectionProject):SectionState {
 return {enabled:false,axis:'z',position:sectionInitialPosition(project,'z'),keep:'below',showPlane:false};
}

/** Readable kept-side equation; nonzero diagonal offsets use the normalized coordinate. */
export function sectionEquation(state:SectionState):string {
 const comparison=state.keep==='below'?'≤':'≥',position=String(+state.position.toFixed(6));
 if(isDiagonalSection(state.axis)){
  const [first,second,negativeSecond]=diagonalPairs[state.axis];
  if(state.position===0)return first+' '+comparison+' '+(negativeSecond?'−':'')+second;
  return '('+first+(negativeSecond?' + ':' − ')+second+')/√2 '+comparison+' '+position+' m';
 }
 return sectionLabel(state.axis)+' '+comparison+' '+position+' m';
}

/** Points on the plane remain visible on either side. Tolerance is in metres. */
export function sectionContains(point:Vec3,state:SectionState,tolerance=1e-7):boolean {
 if(!state.enabled)return true;
 const delta=sectionCoordinate(point,state.axis)-state.position;
 return state.keep==='below'?delta<=tolerance:delta>=-tolerance;
}

/**
 * Intersect one CONVEX polygon with the selected section half-space.
 * Use individual triangles for concave faces; this does not split concave rings
 * or create a physical cap. Inputs must contain finite world coordinates.
 * Winding is retained, and the input vertices/state are never mutated.
 * Empty or boundary-only intersections have no polygon and return [].
 */
export function clipSectionPolygon(points:Vec3[],state:SectionState):Vec3[] {
 if(points.length<3)return [];
 if(!state.enabled)return points.map(point=>[...point] as Vec3);
 const normal=sectionNormal(state.axis),direction=state.keep==='below'?-1:1;
 const distance=(point:Vec3)=>(sectionCoordinate(point,state.axis)-state.position)*direction;
 const result:Vec3[]=[];
 const same=(a:Vec3,b:Vec3)=>a.every((value,index)=>Math.abs(value-b[index])<=1e-9);
 const append=(point:Vec3)=>{if(!result.length||!same(result[result.length-1],point))result.push([...point] as Vec3)};
 let previous=points[points.length-1],previousDistance=distance(previous);
 for(const current of points){
  const currentDistance=distance(current),previousInside=previousDistance>=0,currentInside=currentDistance>=0;
  if(previousInside!==currentInside){
   const ratio=previousDistance/(previousDistance-currentDistance);
   const crossing=previous.map((value,index)=>value+(current[index]-value)*ratio) as Vec3;
   // Remove interpolation roundoff along the unit normal, preserving world tangents.
   const residual=sectionCoordinate(crossing,state.axis)-state.position;
   normal.forEach((value,index)=>crossing[index]-=value*residual);
   append(crossing);
  }
  if(currentInside)append(current);
  previous=current;previousDistance=currentDistance;
 }
 if(result.length>1&&same(result[0],result[result.length-1]))result.pop();
 return result.length>=3?result:[];
}
