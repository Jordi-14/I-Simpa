import * as THREE from 'three';

// Order-independent, bounded-memory X-ray compositing. Optical depth adds, so
// equal-colour layers have exact combined coverage; mixed colours are averaged.
// This is an inspection display, not a physical glass/refraction simulation.
export class XrayTransparency {
 private base:THREE.WebGLRenderTarget;
 private accumulation:THREE.WebGLRenderTarget;
 private screen=new THREE.Scene();
 private camera=new THREE.OrthographicCamera(-1,1,1,-1,0,1);
 private composite:THREE.ShaderMaterial;
 private quad:THREE.Mesh;
 private variants=new Map<THREE.Material,{material:THREE.MeshStandardMaterial;release:()=>void}>();
 private resolution=new THREE.Vector2(1,1);
 private supported:boolean;
 constructor(private renderer:THREE.WebGLRenderer){
  this.supported=renderer.extensions.has('EXT_color_buffer_float');
  this.base=new THREE.WebGLRenderTarget(1,1,{type:THREE.HalfFloatType,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter,depthBuffer:true});
  this.base.texture.colorSpace=THREE.LinearSRGBColorSpace;
  this.base.depthTexture=new THREE.DepthTexture(1,1,THREE.UnsignedIntType);
  this.accumulation=new THREE.WebGLRenderTarget(1,1,{type:THREE.HalfFloatType,minFilter:THREE.NearestFilter,magFilter:THREE.NearestFilter,depthBuffer:false});
  this.accumulation.texture.colorSpace=THREE.LinearSRGBColorSpace;
  this.composite=new THREE.ShaderMaterial({
   uniforms:{baseColor:{value:this.base.texture},baseDepth:{value:this.base.depthTexture},accumulation:{value:this.accumulation.texture}},
   vertexShader:'varying vec2 vUv; void main(){vUv=uv;gl_Position=vec4(position.xy,0.0,1.0);}',
   fragmentShader:`uniform sampler2D baseColor,baseDepth,accumulation; varying vec2 vUv;
    void main(){vec4 base=texture2D(baseColor,vUv),sum=texture2D(accumulation,vUv);float cover=1.0-exp(-sum.a);
    vec3 average=sum.rgb/max(sum.a,0.00001);gl_FragColor=vec4(mix(base.rgb,average,cover),base.a);
    gl_FragDepth=texture2D(baseDepth,vUv).r;
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    }`,depthWrite:true,depthTest:true,depthFunc:THREE.AlwaysDepth,blending:THREE.NoBlending
  });
  this.quad=new THREE.Mesh(new THREE.PlaneGeometry(2,2),this.composite);this.quad.frustumCulled=false;this.screen.add(this.quad);
 }
 private variant(source:THREE.MeshStandardMaterial){
  let entry=this.variants.get(source);
  if(!entry){
   const material=new THREE.MeshStandardMaterial();
   material.onBeforeCompile=shader=>{
    shader.uniforms.xrayBaseDepth={value:this.base.depthTexture};shader.uniforms.xrayResolution={value:this.resolution};
    shader.fragmentShader='uniform sampler2D xrayBaseDepth; uniform vec2 xrayResolution;\n'+shader.fragmentShader;
    shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',`
     if(gl_FragCoord.z>texture2D(xrayBaseDepth,gl_FragCoord.xy/xrayResolution).r+0.000001)discard;
     float opticalDepth=-log(max(1.0-clamp(diffuseColor.a,0.0,0.9999),0.0001));
     gl_FragColor=vec4(max(outgoingLight,vec3(0.0))*opticalDepth,opticalDepth);
    `).replace('#include <tonemapping_fragment>','').replace('#include <colorspace_fragment>','').replace('#include <fog_fragment>','').replace('#include <premultiplied_alpha_fragment>','').replace('#include <dithering_fragment>','');
   };
   material.customProgramCacheKey=()=> 'xray-optical-depth-v1';
   const release=()=>{material.dispose();this.variants.delete(source);source.removeEventListener('dispose',release)};
   source.addEventListener('dispose',release);entry={material,release};this.variants.set(source,entry);
  }
  const m=entry.material;m.copy(source);m.transparent=true;m.depthWrite=false;m.depthTest=false;m.forceSinglePass=true;m.toneMapped=false;
  m.blending=THREE.CustomBlending;m.blendEquation=THREE.AddEquation;m.blendSrc=THREE.OneFactor;m.blendDst=THREE.OneFactor;
  m.blendEquationAlpha=THREE.AddEquation;m.blendSrcAlpha=THREE.OneFactor;m.blendDstAlpha=THREE.OneFactor;
  return m;
 }
 render(scene:THREE.Scene,camera:THREE.Camera):boolean{
  const surfaces:THREE.Mesh<THREE.BufferGeometry,THREE.MeshStandardMaterial>[]=[],others:THREE.Object3D[]=[],foreground:THREE.Object3D[]=[];
  scene.traverseVisible(object=>{
   const drawable=object as THREE.Mesh;if(!drawable.material)return;
   const material=drawable.material;
   if(object.userData.xraySurface&&object.userData.xrayEnabled!==false&&!Array.isArray(material)&&material instanceof THREE.MeshStandardMaterial&&material.transparent&&!material.depthWrite&&material.opacity>0&&material.opacity<.85)surfaces.push(drawable as typeof surfaces[number]);
   else {
    others.push(object);
    const materials=Array.isArray(material)?material:[material];
    if((object as THREE.Sprite).isSprite||materials.every(m=>!m.depthTest)||((object as THREE.Line).isLine&&object.type!=='GridHelper'))foreground.push(object);
   }
  });
  if(!surfaces.length)return false;
  if(!this.supported)throw Error('Stable X-ray transparency is unavailable on this graphics device. Use Shaded or Wireframe.');
  const renderer=this.renderer,size=renderer.getDrawingBufferSize(new THREE.Vector2());
  if(!size.equals(this.resolution)){this.resolution.copy(size);this.base.setSize(size.x,size.y);this.accumulation.setSize(size.x,size.y)}
  const target=renderer.getRenderTarget(),autoClear=renderer.autoClear,clearColor=renderer.getClearColor(new THREE.Color()).clone(),clearAlpha=renderer.getClearAlpha(),background=scene.background;
  const originals=surfaces.map(mesh=>mesh.material);
  try{
   // Ordinary background/opaque geometry establishes visibility and depth.
   surfaces.forEach(o=>o.visible=false);foreground.forEach(o=>o.visible=false);
   renderer.autoClear=true;renderer.setRenderTarget(this.base);renderer.render(scene,camera);
   // Sum surface colour and optical thickness without any object-order operator.
   others.forEach(o=>o.visible=false);surfaces.forEach((o,i)=>{o.visible=true;o.material=this.variant(originals[i])});scene.background=null;
   renderer.setRenderTarget(this.accumulation);renderer.setClearColor(0,0);renderer.clear();renderer.render(scene,camera);
   // Composite in linear colour, then draw normal contours/markers on top.
   renderer.autoClear=false;renderer.setRenderTarget(target);renderer.clear();renderer.render(this.screen,this.camera);
   surfaces.forEach((o,i)=>{o.visible=false;o.material=originals[i]});foreground.forEach(o=>o.visible=true);
   renderer.render(scene,camera);
  }finally{
   surfaces.forEach((o,i)=>{o.visible=true;o.material=originals[i]});others.forEach(o=>o.visible=true);
   scene.background=background;renderer.autoClear=autoClear;renderer.setClearColor(clearColor,clearAlpha);renderer.setRenderTarget(target);
  }
  return true;
 }
 dispose(){for(const [source,entry]of this.variants){source.removeEventListener('dispose',entry.release);entry.material.dispose()}this.variants.clear();this.base.dispose();this.accumulation.dispose();this.quad.geometry.dispose();this.composite.dispose()}
}
