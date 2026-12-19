import {createActorMarker,setActorMarkerState,updateActorMarker,actorMarkerPresentation} from './actor-markers';
import{bitmapUrl}from'./view-image';
import {XrayTransparency} from './xray-transparency';
import {surfacePresentation} from './surface-presentation';
import {selectionIntent,type SelectionIntent} from './selection-gestures';
import {validateCameraPose,type CameraPose} from './camera-views';
import {SectionState,sectionContains,clipSectionPolygon,sectionNormal,sectionCoordinate,sectionEquation} from './section';
import * as THREE from 'three';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { TransformControls } from 'three/addons/controls/TransformControls.js';
import {receiverDirection} from './acoustic-links';
import { Entity, Kind, Project, Profile, Tool, Vec3, mat } from './domain';
import { mappingWorldSamples,mappingTriangles } from './mapping';
import { faceTriangles, geometryProtected, worldPoints, polygonNormal } from './geometry';
import { surfaceColor } from './colors';
export type View = 'iso' | 'top' | 'front' | 'right';
export interface SceneOptions {
    profile: Profile;
    filter: Kind | 'all';
    tool: Tool;
    style: 'xray' | 'solid' | 'wire';
    grid: boolean;
    snap: boolean;
    dark: boolean;
    showAim: boolean;
    colorBy: 'material' | 'group';
    issueEdges: [Vec3, Vec3][];
    reviewIds: string[];
    selectionCycling: boolean;
    showNormals?:boolean;
    faceSide?:'both'|'front'|'back';
    pickZ?:number|null;
    section?:SectionState;
}
interface Callbacks {
    pick?:(point:Vec3)=>void;
    choose?: (x:number,y:number,ids:string[],mode?:SelectionIntent)=>void;
    select: (ids: string[], mode: 'replace' | 'add' | 'toggle' | 'remove') => void;
    hover: (id: string | null, point: Vec3 | null, ids?: string[]) => void;
    context: (x: number, y: number, id: string | null, hits: string[], owner?: Document) => void;
    transform: (values: {
        id: string;
        position: Vec3;
        rotation: Vec3;
    }[]) => void;
    measure: (length: number | null) => void;
    error: (message: string) => void;
}
const rad = THREE.MathUtils.degToRad, deg = THREE.MathUtils.radToDeg;
const round = (v: number) => Math.round(v * 10000) / 10000;
export interface ResultCellMesh {id:string;pieces:Vec3[][];color:string}
export class SceneEngine {
    renderer: THREE.WebGLRenderer;
    scene = new THREE.Scene();
    camera:THREE.PerspectiveCamera|(THREE.OrthographicCamera&{fov:number;aspect:number}) = new THREE.PerspectiveCamera(42, 1, .02, 500);
    projection:'perspective'|'orthographic'='perspective';
    private orthoHeight=20;
    orbit: OrbitControls;
    transform: TransformControls;
    private groups = new Map<string, THREE.Group>();
    private pickable: THREE.Mesh[] = [];
    private ray = new THREE.Raycaster();
    private project: Project | null = null;
    private selected: string[] = [];
    private hovered: string | null = null;
    private pointPreview:THREE.Mesh|null=null;
    private cycle = 0;
    private options: SceneOptions = { profile: 'cad', filter: 'all', tool: 'select', style: 'xray', grid: true, snap: false, dark: false, showAim: true, colorBy: 'material', issueEdges: [], reviewIds: [], selectionCycling: false };
    private grid: THREE.GridHelper;
    private pivot: THREE.Group | null = null;
    private down: {
        x: number;
        y: number;
        button: number;
        time: number;
        dragged: boolean;
        lastX: number;
        lastY: number;
    } | null = null;
    private dragBox: HTMLDivElement;
    private hoverPoint: Vec3 | null = null;
    private frame = 0;
    private frameOwner: Window = window;
    private renderRequested = true;
    private contextAvailable = true;
    private intersectsViewport = true;
    private intersectionObserver: IntersectionObserver | null = null;
    private visibilityDocument: Document;
    private xrayTransparency: XrayTransparency;
    private xrayErrorReported=false;
    private resizeObserver: ResizeObserver;
    private pixelRatioQuery: MediaQueryList|null=null;
    private pixelRatioChanged=()=>{this.watchPixelRatio();this.resize()};
    private ownerResized=()=>{this.watchPixelRatio();this.resize()};
    private watchPixelRatio(){this.pixelRatioQuery?.removeEventListener('change',this.pixelRatioChanged);const owner=this.host.ownerDocument.defaultView||window;this.pixelRatioQuery=owner.matchMedia('(resolution: '+owner.devicePixelRatio+'dppx)');this.pixelRatioQuery.addEventListener('change',this.pixelRatioChanged)}
    private isTransforming = false;
    private measureStart: THREE.Vector3 | null = null;
    private measureLine: THREE.Line | null = null;
    private lastMiddle = 0;
    private disposed = false;
    private spacePressed = false;
    private navigationDrag = false;
    private pointerInside = false;
    private gestureScale = 1;
    private diagnosticLines: THREE.Group | null = null;
    private diagnosticKey = '';
    private diagnosticMaterial: LineMaterial | null = null;
    private selectionOutline: THREE.Group | null = null;
    private cursor: { clientX:number; clientY:number } | null = null;
    private resultMesh:THREE.Mesh<THREE.BufferGeometry,THREE.MeshBasicMaterial>|null=null;
    private resultSelection:THREE.LineSegments|null=null;
    private resultGeometryKey='';
    private resultFaceIds:string[]=[];
    private resultCells:ResultCellMesh[]=[];
    private sectionPlane=new THREE.Plane();
    private sectionDrawing:THREE.Group|null=null;
    private cycleAnchor: { clientX:number; clientY:number } | null = null;
    constructor(private host: HTMLElement, private cb: Callbacks, view: View = 'iso',private navigationNamespace='model') {
        this.visibilityDocument = host.ownerDocument;
        this.frameOwner=host.ownerDocument.defaultView||window;
        this.renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, preserveDrawingBuffer: true });
        this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
        this.renderer.localClippingEnabled = true;
        this.renderer.outputColorSpace = THREE.SRGBColorSpace;
        this.xrayTransparency=new XrayTransparency(this.renderer);
        this.host.appendChild(this.renderer.domElement);
        this.renderer.domElement.tabIndex = 0;
        this.renderer.domElement.setAttribute('aria-label', '3D model viewport. Click to select; right-drag to orbit; right-click and release for context menu; two-finger scroll to pan; pinch to zoom.');
        this.camera.up.set(0, 0, 1);
        this.camera.position.set(12, -10, 9);
        this.orbit = new OrbitControls(this.camera, this.renderer.domElement);
        this.orbit.target.set(4, 3, 1.4);
        this.orbit.enableDamping = true;
        this.orbit.dampingFactor = .13;
        this.orbit.zoomToCursor = true;
        this.orbit.minDistance = 1;
        this.orbit.maxDistance = 100;
        this.orbit.mouseButtons.LEFT = null as never;
        this.orbit.mouseButtons.MIDDLE = THREE.MOUSE.PAN;
        this.orbit.mouseButtons.RIGHT = null as never;
        this.scene.add(new THREE.HemisphereLight(0xffffff, 0x788599, 2.3));
        const light = new THREE.DirectionalLight(0xffffff, 2.2);
        light.position.set(6, -4, 12);
        this.scene.add(light);
        this.grid = new THREE.GridHelper(24, 96, 0xa1aeb9, 0xc9d2db);
        this.grid.rotation.x = Math.PI / 2;
        this.grid.position.set(4, 3, -.025);
        (this.grid.material as THREE.Material).transparent = true;
        (this.grid.material as THREE.Material).depthWrite = false;
        (this.grid.material as THREE.Material).opacity = .16;
        this.scene.add(this.grid);
        const axes = new THREE.AxesHelper(1.25);
        axes.position.set(0, 0, .015);
        this.scene.add(axes);
        this.transform = new TransformControls(this.camera, this.renderer.domElement);
        this.transform.setSpace('world');
        this.transform.setSize(.78);
        this.scene.add(this.transform.getHelper());
        this.transform.addEventListener('dragging-changed', event => { this.orbit.enabled = !event.value; if (event.value)
            this.isTransforming = true; });
        this.transform.addEventListener('mouseUp', () => { if (this.pivot) {
            const updates = this.selected.map(id => { const obj = this.groups.get(id)!; const position = new THREE.Vector3(), quaternion = new THREE.Quaternion(); obj.getWorldPosition(position); obj.getWorldQuaternion(quaternion); const entity = this.project!.entities.find(e => e.id === id)!; const rotation = new THREE.Euler().setFromQuaternion(quaternion, entity.kind === 'source' ? 'ZXY' : 'XYZ'); return { id, position: position.toArray().map(round) as Vec3, rotation: [deg(rotation.x), deg(rotation.y), deg(rotation.z)].map(round) as Vec3 }; });
            this.cb.transform(updates);
        } setTimeout(() => this.isTransforming = false, 0); });
        this.dragBox = document.createElement('div');
        this.dragBox.className = 'selection-rectangle';
        this.host.appendChild(this.dragBox);
        const canvas = this.renderer.domElement;canvas.dataset.isimpaNavigation="true";
        canvas.addEventListener('pointerdown', this.pointerDown, true);
        canvas.addEventListener('pointermove', this.pointerMove);
        canvas.addEventListener('pointerup', this.pointerUp);
        canvas.addEventListener('pointercancel', this.navigationBlur);
        canvas.addEventListener('keydown', this.navigationKeyDown);
        canvas.addEventListener('keyup', this.navigationKeyUp);
        canvas.addEventListener('pointerleave', this.pointerLeave);
        canvas.addEventListener('contextmenu', this.contextMenu);
        canvas.addEventListener('isimpa-native-wheel', this.nativeWheel);
        canvas.addEventListener('wheel', this.wheel, { capture: true, passive: false });
        window.addEventListener('keydown', this.navigationKeyDown);
        window.addEventListener('keyup', this.navigationKeyUp);
        this.frameOwner.addEventListener('blur', this.navigationBlur);
        this.frameOwner.addEventListener('resize',this.ownerResized);
        window.addEventListener('isimpa-panel-mounted', this.panelMoved);
        canvas.addEventListener('webglcontextlost', this.contextLost);
        canvas.addEventListener('webglcontextrestored', this.contextRestored);
        this.orbit.addEventListener('change', this.requestRender);
        this.transform.addEventListener('change', this.requestRender);
        this.scene.addEventListener('childadded', this.requestRender);
        this.scene.addEventListener('childremoved', this.requestRender);
        this.visibilityDocument.addEventListener('visibilitychange', this.requestRender);
        canvas.addEventListener('gesturestart', this.gestureStart, { passive: false });
        canvas.addEventListener('gesturechange', this.gestureChange, { passive: false });
        canvas.addEventListener('gestureend', this.gestureEnd, { passive: false });
        this.resizeObserver = new ResizeObserver(() => this.resize());
        this.observeHost();
        this.resize();
        this.view(view);
        this.requestRender();
    }
    private syncDocumentOwner() {
        const document = this.renderer.domElement.ownerDocument;
        const owner = document.defaultView || window;
        if (owner === this.frameOwner && document === this.visibilityDocument) return;
        this.frameOwner.cancelAnimationFrame(this.frame); this.frame = 0;
        this.frameOwner.removeEventListener('blur', this.navigationBlur);
        this.frameOwner.removeEventListener('resize', this.ownerResized);
        this.visibilityDocument.removeEventListener('visibilitychange', this.requestRender);
        this.frameOwner = owner; this.visibilityDocument = document;
        owner.addEventListener('blur', this.navigationBlur);
        owner.addEventListener('resize', this.ownerResized);
        document.addEventListener('visibilitychange', this.requestRender);
        this.navigationBlur(); this.observeHost();
    }
    private panelMoved = () => {
        if (this.disposed) return;
        this.syncDocumentOwner(); this.resize(); this.requestRender();
    };
    private observeHost() {
        this.resizeObserver.disconnect(); this.intersectionObserver?.disconnect();
        const owner = this.host.ownerDocument.defaultView || window;
        this.resizeObserver = new owner.ResizeObserver(() => this.resize());
        this.resizeObserver.observe(this.host);
        this.watchPixelRatio();
        this.intersectsViewport = true;
        if (owner.IntersectionObserver) {
            this.intersectionObserver = new owner.IntersectionObserver(entries => {
                this.intersectsViewport = entries.some(entry => entry.isIntersecting);
                if (this.intersectsViewport) this.requestRender();
            });
            this.intersectionObserver.observe(this.host);
        }
    }
    private contextLost = (event: Event) => {
        event.preventDefault(); this.contextAvailable = false;
        this.frameOwner.cancelAnimationFrame(this.frame); this.frame = 0;
        this.cb.error('The browser paused the 3D context. Waiting for graphics recovery.');
    };
    private contextRestored = () => { if (!this.disposed) { this.contextAvailable = true; this.cb.error(''); this.requestRender(); } };
    /** Scene owners call this after mutating an existing object's appearance. */
    requestRender = () => {
        if (this.disposed) return;
        this.syncDocumentOwner();
        this.renderRequested = true;
        if (this.frame || !this.contextAvailable || this.visibilityDocument.hidden || !this.intersectsViewport || !this.host.clientWidth || !this.host.clientHeight) return;
        this.frameOwner = this.renderer.domElement.ownerDocument.defaultView || window;
        this.frame = this.frameOwner.requestAnimationFrame(this.animate);
    };
    private resize() { const w = this.host.clientWidth, h = this.host.clientHeight; if (w < 1 || h < 1)
        return; this.renderer.setPixelRatio(Math.min(this.renderer.domElement.ownerDocument.defaultView?.devicePixelRatio || 1, 2)); this.renderer.setSize(w, h, false); this.camera.aspect = w / h; this.updateProjection(); this.diagnosticMaterial?.resolution.set(w,h); this.requestRender(); }
    private renderScene(){this.camera.updateMatrixWorld(true);this.scene.updateMatrixWorld(true);this.scene.traverse(object=>{if(object.userData.actorMarker)updateActorMarker(object,this.camera,this.host.clientHeight)});try{if(!this.xrayTransparency.render(this.scene,this.camera))this.renderer.render(this.scene,this.camera);if(this.xrayErrorReported){this.xrayErrorReported=false;this.cb.error('')}}catch(error){if(!this.xrayErrorReported){this.xrayErrorReported=true;this.cb.error(error instanceof Error?error.message:String(error))}this.renderer.render(this.scene,this.camera)}}
    private animate = () => {
        this.frame = 0;
        if (this.disposed) return;
        this.syncDocumentOwner();
        if (this.disposed || !this.contextAvailable || this.visibilityDocument.hidden || !this.intersectsViewport || !this.host.clientWidth || !this.host.clientHeight) return;
        const changed = this.orbit.update();
        if (this.renderRequested || changed) {
            this.renderRequested = false; this.renderScene();
            this.renderer.domElement.dispatchEvent(new Event('isimpa-view-changed'));
        }
        if (changed) this.requestRender();
    };
    private clearPivot() { this.transform.detach(); if (this.pivot) {
        for (const obj of this.groups.values())
            if (obj.parent === this.pivot)
                this.scene.attach(obj);
        this.scene.remove(this.pivot);
        this.pivot = null;
    } }
    private disposeGroup(group: THREE.Object3D) { group.traverse(obj => { const mesh = obj as THREE.Mesh; if (mesh.geometry)
        mesh.geometry.dispose(); if (mesh.material) {
        const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
        materials.forEach(m => { const mapped = m as THREE.MeshBasicMaterial; if (mapped.map)
            mapped.map.dispose(); m.dispose(); });
    } }); }
    private navigationMode:'orbit'|'look'='orbit';
    private normalDrawing:THREE.Group|null=null;
    sync(project: Project, selection: string[], options: SceneOptions) {
        this.requestRender();
        const rebuild = this.project !== project || this.options.dark !== options.dark || this.options.showAim !== options.showAim || this.options.colorBy !== options.colorBy;
        const dimensionsChanged = JSON.stringify([this.project?.dimensions, this.project?.origin]) !== JSON.stringify([project.dimensions, project.origin]);
        const sectionChanged=JSON.stringify(this.options.section)!==JSON.stringify(options.section);
        this.options = options;
        const section=options.section,sign=section?.keep==='below'?-1:1;
        this.sectionPlane.normal.fromArray(section?sectionNormal(section.axis):[0,0,1]).multiplyScalar(sign);
        this.sectionPlane.constant=-(section?.position||0)*sign;
        if(sectionChanged){this.hovered=null;this.cycle=0;this.cycleAnchor=null;this.cb.hover(null,null,[]);this.clearMeasure();}
        if(options.tool==='pick-point'&&!this.pointPreview){this.pointPreview=new THREE.Mesh(new THREE.SphereGeometry(.16,16,12),new THREE.MeshBasicMaterial({color:0xd49b3e,transparent:true,opacity:.75,depthTest:false,depthWrite:false}));this.pointPreview.renderOrder=1000;this.pointPreview.visible=false;this.scene.add(this.pointPreview);}
        if(options.tool!=='pick-point'&&this.pointPreview)this.pointPreview.visible=false;
        this.project = project;
        this.selected = selection;
        this.grid.visible = options.grid;
        this.scene.background = new THREE.Color(options.dark ? '#17232d' : '#f0f4f8');
        (this.grid.material as THREE.Material).opacity = options.dark ? .2 : .16;
        this.orbit.mouseButtons.RIGHT = null as never;
        this.transform.setTranslationSnap(options.snap ? .25 : null);
        this.transform.setRotationSnap(options.snap ? rad(15) : null);
        this.clearPivot();
        if (dimensionsChanged) {
            this.scene.remove(this.grid);
            this.grid.geometry.dispose();
            (this.grid.material as THREE.Material).dispose();
            const span = Math.ceil(Math.max(...project.dimensions) * 1.6);
            this.grid = new THREE.GridHelper(span, span, 0xa1aeb9, 0xc9d2db);
            this.grid.rotation.x = Math.PI / 2;
            this.grid.position.set((project.origin?.[0] || 0) + project.dimensions[0] / 2, (project.origin?.[1] || 0) + project.dimensions[1] / 2, (project.origin?.[2] || 0) - .035);
            (this.grid.material as THREE.Material).transparent = true;
        (this.grid.material as THREE.Material).depthWrite = false;
            (this.grid.material as THREE.Material).opacity = .16;
            this.grid.visible = options.grid;
            this.scene.add(this.grid);
        }
        if (rebuild) {
            for (const group of this.groups.values()) {
                this.scene.remove(group);
                this.disposeGroup(group);
            }
            this.groups.clear();
            this.pickable = [];
            for (const e of project.entities) {
                const group = this.makeObject(e);
                group.position.fromArray(e.position);
                group.rotation.order = e.kind === 'source' ? 'ZXY' : 'XYZ';
                group.rotation.set(...e.rotation.map(rad) as Vec3,e.kind==='source'?'ZXY':'XYZ');
                group.userData.id = e.id;
                this.groups.set(e.id, group);
                this.scene.add(group);
            }
        }
        this.renderer.domElement.style.cursor = options.tool === 'pan' ? 'grab' : options.tool === 'orbit' ? 'grab' : options.tool === 'zoom' ? 'zoom-in' : options.tool === 'measure' ? 'crosshair' : 'default';
        this.updateHighlights();
        this.attachTransform();
        this.scene.updateMatrixWorld(true);
        const key = JSON.stringify(options.issueEdges);
        if (key !== this.diagnosticKey) {
            this.diagnosticKey = key;
            if (this.diagnosticLines) { this.scene.remove(this.diagnosticLines); this.disposeGroup(this.diagnosticLines); this.diagnosticLines = null; this.diagnosticMaterial = null; }
            if (options.issueEdges.length) {
                this.diagnosticLines=new THREE.Group();
                this.diagnosticMaterial=new LineMaterial({color:0xe13e2d,linewidth:4,depthTest:false,depthWrite:false,transparent:true,opacity:1});
                this.diagnosticMaterial.resolution.set(this.host.clientWidth,this.host.clientHeight);
                const line=new LineSegments2(new LineSegmentsGeometry().setPositions(options.issueEdges.flat(2)),this.diagnosticMaterial);line.renderOrder=1500;line.frustumCulled=false;this.diagnosticLines.add(line);
                const ends=new THREE.Points(new THREE.BufferGeometry().setFromPoints(options.issueEdges.flat().map(p=>new THREE.Vector3(...p))),new THREE.PointsMaterial({color:0xe13e2d,size:8,sizeAttenuation:false,depthTest:false,depthWrite:false}));ends.renderOrder=1501;this.diagnosticLines.add(ends);this.scene.add(this.diagnosticLines);
            }
        }
        for(const e of project.entities.filter(e=>e.kind==='surface'))this.groups.get(e.id)?.traverse(o=>{if(!(o instanceof THREE.Mesh))return;const material=o.material;if(material)for(const m of Array.isArray(material)?material:[material]){m.userData.originalSide??=m.side;const base=m.userData.originalSide;m.visible=!(options.faceSide==='front'&&base===THREE.BackSide||options.faceSide==='back'&&base===THREE.FrontSide);m.side=base===THREE.DoubleSide?(options.faceSide==='front'?THREE.FrontSide:options.faceSide==='back'?THREE.BackSide:THREE.DoubleSide):base;}});
        this.clipObject(this.diagnosticLines);
        if(rebuild||sectionChanged)this.drawSection();
        if(this.normalDrawing){this.scene.remove(this.normalDrawing);this.disposeGroup(this.normalDrawing);this.normalDrawing=null;}
        if(options.showNormals){const group=new THREE.Group();group.name='Selected surface normals';
            for(const face of project.entities.filter(e=>e.kind==='surface'&&e.visible&&selection.includes(e.id))){
                const points=worldPoints(face),normal=polygonNormal(points).normalize();if(normal.lengthSq()<.5||!points.length)continue;
                const centre=points.reduce((sum,p)=>sum.add(new THREE.Vector3(...p)),new THREE.Vector3()).divideScalar(points.length);if(!this.kept(centre))continue;
                const length=Math.max(.4,Math.min(2.4,Math.max(...project.dimensions)*.06));
                const arrow=new THREE.Group();arrow.position.copy(centre);arrow.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),normal);arrow.userData.faceId=face.id;
                const material=new THREE.MeshBasicMaterial({color:0x9b3d72,transparent:true,opacity:1,depthTest:false,depthWrite:false});
                const shaft=new THREE.Mesh(new THREE.CylinderGeometry(length*.025,length*.025,length*.72,12),material);shaft.position.y=length*.36;
                const head=new THREE.Mesh(new THREE.ConeGeometry(length*.085,length*.28,16),material);head.position.y=length*.86;
                const anchor=new THREE.Mesh(new THREE.SphereGeometry(length*.04,12,8),material);
                arrow.add(shaft,head,anchor);arrow.traverse(object=>object.renderOrder=1500);group.add(arrow);
            }this.normalDrawing=group;this.scene.add(group);this.clipObject(group);
        }
    }
    private kept(point:THREE.Vector3){return !this.options.section?.enabled||sectionContains(point.toArray() as Vec3,this.options.section);}
    private clipObject(root:THREE.Object3D|null){
        const planes=this.options.section?.enabled?[this.sectionPlane]:[];
        root?.traverse(object=>{const m=(object as THREE.Mesh).material;if(!m)return;for(const material of Array.isArray(m)?m:[m]){const changed=material.clippingPlanes?.length!==planes.length;material.clippingPlanes=planes;if(material instanceof THREE.ShaderMaterial)material.clipping=true;if(changed)material.needsUpdate=true;}});
    }
    private clippedPoints(mesh:THREE.Mesh){
        const geometry=mesh.geometry,attribute=geometry.getAttribute('position'),index=geometry.index,points:THREE.Vector3[]=[];
        if(!attribute)return points;
        for(let i=0;i<(index?.count||attribute.count);i+=3){
            const triangle=[0,1,2].map(j=>new THREE.Vector3().fromBufferAttribute(attribute,index?index.getX(i+j):i+j).applyMatrix4(mesh.matrixWorld).toArray() as Vec3);
            const clipped=this.options.section?.enabled?clipSectionPolygon(triangle,this.options.section):triangle;
            points.push(...clipped.map(p=>new THREE.Vector3(...p)));
        }
        return points;
    }
    private drawSection(){
        if(this.sectionDrawing){this.scene.remove(this.sectionDrawing);this.disposeGroup(this.sectionDrawing);this.sectionDrawing=null;}
        const section=this.options.section,project=this.project;if(!section?.enabled||!project)return;
        const group=new THREE.Group(),segments:number[]=[];
        for(const e of project.entities.filter(e=>e.kind==='surface'&&e.visible)){
            const mesh=this.groups.get(e.id)?.children.find(c=>c.userData.pick) as THREE.Mesh|undefined;if(!mesh)continue;
            const geometry=mesh.geometry,attribute=geometry.getAttribute('position'),index=geometry.index;
            for(let i=0;i<(index?.count||attribute.count);i+=3){
                const triangle=[0,1,2].map(j=>new THREE.Vector3().fromBufferAttribute(attribute,index?index.getX(i+j):i+j).applyMatrix4(mesh.matrixWorld).toArray() as Vec3);
                if(triangle.every(p=>Math.abs(sectionCoordinate(p,section.axis)-section.position)<1e-7))continue;
                const boundary=clipSectionPolygon(triangle,section).filter(p=>Math.abs(sectionCoordinate(p,section.axis)-section.position)<1e-7);
                if(boundary.length===2&&Math.hypot(...boundary[0].map((v,j)=>v-boundary[1][j]))>1e-7)segments.push(...boundary.flat());
            }
        }
        if(segments.length)group.add(new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute(segments,3)),new THREE.LineBasicMaterial({color:0x2476c7})));
        if(section.showPlane){
            const normal=new THREE.Vector3(...sectionNormal(section.axis));
            const reference=Math.abs(normal.z)>.9?new THREE.Vector3(0,1,0):new THREE.Vector3(0,0,1),u=reference.cross(normal).normalize(),v=normal.clone().cross(u).normalize();
            const origin=project.origin||[0,0,0],corners:THREE.Vector3[]=[];
            for(const x of [origin[0],origin[0]+project.dimensions[0]])for(const y of [origin[1],origin[1]+project.dimensions[1]])for(const z of [origin[2],origin[2]+project.dimensions[2]])corners.push(new THREE.Vector3(x,y,z));
            const us=corners.map(p=>p.dot(u)),vs=corners.map(p=>p.dot(v)),padU=Math.max(.02,(Math.max(...us)-Math.min(...us))*.02),padV=Math.max(.02,(Math.max(...vs)-Math.min(...vs))*.02),loU=Math.min(...us)-padU,hiU=Math.max(...us)+padU,loV=Math.min(...vs)-padV,hiV=Math.max(...vs)+padV;
            const vertices=[[loU,loV],[hiU,loV],[hiU,hiV],[loU,hiV]].map(([a,b])=>normal.clone().multiplyScalar(section.position).addScaledVector(u,a).addScaledVector(v,b));
            const shape=new THREE.BufferGeometry().setFromPoints(vertices);shape.setIndex([0,1,2,0,2,3]);shape.computeVertexNormals();
            const fill=new THREE.Mesh(shape,new THREE.MeshBasicMaterial({color:0x4c96cc,transparent:true,opacity:.08,side:THREE.DoubleSide,depthWrite:false}));group.add(fill);
            group.add(new THREE.LineSegments(new THREE.EdgesGeometry(shape),new THREE.LineBasicMaterial({color:0x4c96cc,transparent:true,opacity:.65})));
        }
        this.sectionDrawing=group;this.scene.add(group);
    }
    private label(text: string, color = '#456076') { const canvas = document.createElement('canvas'); canvas.width = 192; canvas.height = 64; const ctx = canvas.getContext('2d')!; ctx.fillStyle = color; ctx.font = '600 40px -apple-system, BlinkMacSystemFont, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(text, 96, 32); const texture = new THREE.CanvasTexture(canvas); texture.colorSpace=THREE.SRGBColorSpace; const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, depthTest: false, transparent: true, sizeAttenuation: false })); sprite.scale.set(.078, .026, 1); sprite.renderOrder = 50; return sprite; }
    private makeObject(e: Entity) {
        const group = new THREE.Group();
        const color = e.kind === 'surface' ? surfaceColor(e, this.project!, this.options.colorBy) : e.kind === 'source' ? actorMarkerPresentation('source').fill : e.kind === 'mapping' ? '#4397be' : e.kind === 'receiver' ? actorMarkerPresentation('receiver').fill : '#9b8dba';
        if (e.kind === 'source' || e.kind === 'receiver') {
            const rotation = new THREE.Euler(...e.rotation.map(rad) as Vec3);
            const direction = e.kind === 'source' ? [0,1,0] : receiverDirection(e, this.project!)?.map(v=>v);
            const localDirection = direction ? (e.kind === 'source' ? direction : new THREE.Vector3(...direction as Vec3).applyQuaternion(new THREE.Quaternion().setFromEuler(rotation).invert()).toArray()) : null;
            const marker = createActorMarker(e.kind, color, localDirection, e.id, this.selected.includes(e.id), this.options.showAim);
            marker.traverse(part=>{if((part as THREE.Mesh).isMesh)this.pickable.push(part as THREE.Mesh)});
            group.add(marker);
            const label=this.label(e.kind==='source'?'S'+String(this.project!.entities.filter(x=>x.kind==='source').findIndex(x=>x.id===e.id)+1).padStart(2,'0'):e.name.replace('Receiver ','R'),actorMarkerPresentation(e.kind,undefined,this.options.dark).label);
            label.position.z=.45;label.userData.pointLabel=true;group.add(label);
            const stem=new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(),new THREE.Vector3(0,0,-e.position[2]).applyQuaternion(new THREE.Quaternion().setFromEuler(new THREE.Euler(...e.rotation.map(rad) as Vec3,e.kind==='source'?'ZXY':'XYZ')).invert())]),new THREE.LineDashedMaterial({color:'#8299aa',dashSize:.08,gapSize:.06,transparent:true,opacity:.45}));
            stem.computeLineDistances();stem.userData.actorPositionStem=true;group.add(stem);
            if(e.kind==='source'){const up=new THREE.ArrowHelper(new THREE.Vector3(0,0,1),new THREE.Vector3(),.85,0x438bb5,.15,.08);up.userData.actorLegacyAim=true;group.add(up)}
            return group;
        }
        let geometry: THREE.BufferGeometry;
        if (e.kind === 'surface' || e.kind === 'mapping') {
            const w = e.size?.[0] || 1, h = e.size?.[1] || 1;
            if (e.polygon) {
                geometry = new THREE.BufferGeometry();
                if(e.kind==='mapping'&&e.mappingHoles?.length)geometry.setAttribute('position',new THREE.Float32BufferAttribute(mappingTriangles(e).flat(2),3));else{geometry.setAttribute('position', new THREE.Float32BufferAttribute(e.polygon.flat(), 3));geometry.setIndex(faceTriangles(e.polygon).flat());}
                geometry.computeVertexNormals();
            }
            else if (e.cutout || e.id === 'north') {
                const shape = new THREE.Shape();
                shape.moveTo(-w / 2, -h / 2);
                shape.lineTo(w / 2, -h / 2);
                shape.lineTo(w / 2, h / 2);
                shape.lineTo(-w / 2, h / 2);
                shape.closePath();
                const hole = new THREE.Path();
                hole.moveTo(-1.5, -.8);
                hole.lineTo(-1.5, 1.2);
                hole.lineTo(2.5, 1.2);
                hole.lineTo(2.5, -.8);
                hole.closePath();
                shape.holes.push(hole);
                geometry = new THREE.ShapeGeometry(shape);
            }
            else
                geometry = new THREE.PlaneGeometry(w, h);
            if (!e.polygon && e.axis === 'y')
                geometry.rotateX(Math.PI / 2);
            if (!e.polygon && e.axis === 'x') {
                geometry.rotateX(Math.PI / 2);
                geometry.rotateZ(Math.PI / 2);
            }
        }
        else if (e.kind === 'volume'){
            if(e.zoneHull?.length){const vertices=e.zoneHull.flatMap(points=>faceTriangles(points).flatMap(tri=>tri.flatMap(i=>points[i])));geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.Float32BufferAttribute(vertices,3));geometry.computeVertexNormals();}else geometry = new THREE.BoxGeometry(...(e.size || [1, 1, 1]));
        }
        else
            geometry = new THREE.SphereGeometry(.1, 16, 12);
        // Demonstration symbols only: do not add physical faces or duplicate fitting interactions.
        if(e.id==='equipment-field'&&e.kind==='volume'&&!e.binding&&!e.zoneHull){
            for(const x of [-2.5,0,2.5])for(const y of [-.9,.9]){
                const symbol=new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(1.2,.9,1.8)),new THREE.LineBasicMaterial({color:'#738b91',transparent:true,opacity:.65}));
                symbol.position.set(x,y,-.6);group.add(symbol);
            }
            const label=this.label('Equipment area · schematic','#526e76');label.position.set(0,0,(e.size?.[2]||3)/2+.35);group.add(label);
        }
        if (e.kind === 'mapping') { const points=new THREE.Points(new THREE.BufferGeometry().setFromPoints((e.samplingPoints||[]).map(p=>new THREE.Vector3(...p))),new THREE.PointsMaterial({color:'#258db6',size:.06,transparent:true,opacity:.65,depthTest:false}));points.renderOrder=15;group.add(points); }
        const material = new THREE.MeshStandardMaterial({ color, roughness: .85, metalness: 0, side: THREE.DoubleSide, transparent: true });
        const mesh = new THREE.Mesh(geometry, material);mesh.userData.xraySurface=e.kind==='surface';
        mesh.userData = { id: e.id, base: color, pick: true };
        group.add(mesh);
        this.pickable.push(mesh);
        if (e.kind === 'surface' || e.kind === 'mapping' || e.kind === 'volume') {
            const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geometry, 20), new THREE.LineBasicMaterial({ color: '#7890a2', transparent: true, opacity: .65 }));
            edges.userData.edge = true;
            group.add(edges);
        }
        return group;
    }
    private updateHighlights() {
        this.requestRender();
        const selectionColor = this.options.profile === 'ease' ? '#38a178' : '#237bd0';
        for (const e of this.project?.entities || []) {
            const group = this.groups.get(e.id)!;
            const selected = this.selected.includes(e.id), hovered = this.hovered === e.id;
            group.visible = (e.visible || selected)&&(!['source','receiver'].includes(e.kind)||this.kept(new THREE.Vector3(...e.position)));
            group.traverse(child => { if(child.userData.actorMarker)setActorMarkerState(child,selected,this.options.showAim,e.enabled); if(child.userData.actorPositionStem)child.visible=selected; if(child.userData.actorLegacyAim)child.visible=selected||this.options.showAim; if ((child as THREE.Points).isPoints) { ((child as THREE.Points).material as THREE.PointsMaterial).opacity = e.enabled ? .65 : .12; } if (child.userData.pointLabel)
                child.visible = e.kind === 'source' || selected || hovered; if ((child as THREE.Mesh).isMesh && child.userData.pick && !child.userData.actorPart) {
                child.userData.xrayEnabled=e.kind==='surface'&&this.options.style==='xray';
                const material = (child as THREE.Mesh).material as THREE.MeshStandardMaterial;
                material.color.set(child.userData.base);
                if (selected && hovered)
                    material.color.lerp(new THREE.Color('#d49b3e'), .65);
                else if (selected)
                    material.color.lerp(new THREE.Color(selectionColor), .5);
                else if (hovered)
                    material.color.lerp(new THREE.Color('#65b5ed'), .45);
                let opacity = e.kind === 'surface' ? surfacePresentation({role:e.role,style:this.options.style}).opacity : e.kind === 'mapping' ? .14 : e.kind === 'volume' ? .13 : 1;
                if (this.options.style === 'wire' && e.kind === 'surface')
                    opacity = .015;
                if (selected)
                    opacity = e.kind === 'surface' ? .48 : e.kind === 'mapping' ? .24 : .85;
                if (!e.visible)
                    opacity = .10;
                material.opacity = this.options.reviewIds.includes(e.id) ? .025 : e.enabled ? opacity : Math.min(opacity, selected ? .28 : .055);
                material.depthWrite = opacity > .8;
            } if ((child as THREE.LineSegments).isLineSegments && child.userData.edge) {
                const m = (child as THREE.LineSegments).material as THREE.LineBasicMaterial;
                m.color.set(hovered && selected ? '#d49b3e' : selected ? selectionColor : hovered ? '#65b5ed' : this.options.dark ? '#7893a5' : '#7f95a5');
                m.opacity = this.navigationNamespace==='results'?.2:e.enabled?(selected?1:.6):.2;
            } });
        }
        if(this.selectionOutline){this.scene.remove(this.selectionOutline);this.disposeGroup(this.selectionOutline);this.selectionOutline=null;}
        const outlined=this.hovered?[this.hovered]:this.selected.length<=12?this.selected:[];
        if(outlined.length){this.scene.updateMatrixWorld(true);this.selectionOutline=new THREE.Group();for(const id of outlined){const original=this.groups.get(id)?.children.find(c=>c.userData.pick) as THREE.Mesh|undefined;if(!original||!this.groups.get(id)?.visible)continue;const fill=new THREE.Mesh(original.geometry.clone(),new THREE.MeshBasicMaterial({color:0x1687dc,transparent:true,opacity:.16,depthTest:false,depthWrite:false,side:THREE.DoubleSide}));fill.matrixAutoUpdate=false;fill.matrix.copy(original.matrixWorld);fill.renderOrder=800;const edge=new THREE.LineSegments(new THREE.EdgesGeometry(original.geometry,20),new THREE.LineBasicMaterial({color:0x087cdb,depthTest:false,depthWrite:false}));edge.matrixAutoUpdate=false;edge.matrix.copy(original.matrixWorld);edge.renderOrder=801;this.selectionOutline.add(fill,edge);}this.scene.add(this.selectionOutline);}
        for(const group of this.groups.values())this.clipObject(group);this.clipObject(this.selectionOutline);
    }
    private attachTransform() { if (!['move', 'rotate'].includes(this.options.tool) || !this.selected.length)
        return; const editable = this.selected.map(id => this.project?.entities.find(e => e.id === id)).filter(e => e && !e.locked && !geometryProtected(e)) as Entity[]; if (editable.length !== this.selected.length)
        return; if(this.options.section?.enabled&&editable.some(e=>{const group=this.groups.get(e.id),mesh=group?.children.find(c=>c.userData.pick) as THREE.Mesh|undefined;return !group?.visible||!mesh||!this.clippedPoints(mesh).length}))return; this.pivot = new THREE.Group(); const center = new THREE.Vector3(); editable.forEach(e => center.add(new THREE.Vector3(...e.position))); center.divideScalar(editable.length); this.pivot.position.copy(center); this.scene.add(this.pivot); editable.forEach(e => this.pivot!.attach(this.groups.get(e.id)!)); this.transform.setMode(this.options.tool === 'move' ? 'translate' : 'rotate'); this.transform.attach(this.pivot); }
    private local(event: {
        clientX: number;
        clientY: number;
    }) { const rect = this.renderer.domElement.getBoundingClientRect(); return { x: event.clientX - rect.left, y: event.clientY - rect.top, w: rect.width, h: rect.height }; }
    private hits(event: {
        clientX: number;
        clientY: number;
    }) { const p = this.local(event); this.ray.setFromCamera(new THREE.Vector2(p.x / p.w * 2 - 1, -p.y / p.h * 2 + 1), this.camera); this.scene.updateMatrixWorld(true); const hits = this.ray.intersectObjects(this.pickable, false).filter(hit => { const e = this.project?.entities.find(e => e.id === hit.object.userData.id),materials=(hit.object as THREE.Mesh).material,material=Array.isArray(materials)?materials[hit.face?.materialIndex||0]:materials; return material?.visible!==false && e && e.visible && this.groups.get(e.id)?.visible && this.kept(hit.point) && !e.locked && (this.options.filter === 'all' || this.options.filter === e.kind); }); const unique = hits.filter((hit, i) => hits.findIndex(x => x.object.userData.id === hit.object.userData.id) === i); if (this.options.filter === 'all')
        unique.sort((a, b) => { const ak = this.project!.entities.find(e => e.id === a.object.userData.id)!.kind, bk = this.project!.entities.find(e => e.id === b.object.userData.id)!.kind; return (ak === 'source' || ak === 'receiver' ? 0 : 1) - (bk === 'source' || bk === 'receiver' ? 0 : 1) || a.distance - b.distance; }); return unique; }
    private pointOnPlane():Vec3|null {
        const z=this.options.pickZ;if(z===null||z===undefined)return null;
        const hit=this.ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0,0,1),-z),new THREE.Vector3());
        if(!hit)return null;
        const point=hit.toArray() as Vec3;if(this.options.snap){point[0]=Math.round(point[0]*4)/4;point[1]=Math.round(point[1]*4)/4;}point[2]=z;return point;
    }
    private selectionMode(event:{ctrlKey:boolean;metaKey:boolean;shiftKey:boolean;altKey:boolean},box=false):SelectionIntent{return selectionIntent(event,box);}
    private pointerDown = (event: PointerEvent) => {
        if (event.button === 2) {
            event.preventDefault();
            // Own this gesture so tiny click jitter does not move the camera,
            // and neither OrbitControls nor transform handles consume it.
            const canvas = this.renderer.domElement;
            canvas.focus({ preventScroll: true });
            canvas.setPointerCapture(event.pointerId);
            this.transform.enabled = false;
            this.down = { x: event.clientX, y: event.clientY, button: 2, time: performance.now(), dragged: false, lastX: event.clientX, lastY: event.clientY };
            return;
        }
        this.navigationDrag = false; this.orbit.mouseButtons.LEFT = null as never; if (event.button === 0 && (event.altKey || this.spacePressed || ['pan', 'orbit', 'zoom'].includes(this.options.tool))) {
        this.navigationDrag = true;
        this.transform.enabled = false;
        this.orbit.mouseButtons.LEFT = (this.spacePressed || this.options.tool === 'pan') && !event.altKey ? THREE.MOUSE.PAN : this.options.tool === 'zoom' && !event.altKey ? THREE.MOUSE.DOLLY : THREE.MOUSE.ROTATE;
        this.renderer.domElement.style.cursor = 'grabbing';
    } if (event.button === 1)
        this.orbit.mouseButtons.MIDDLE = THREE.MOUSE.PAN; if (event.button !== 0 && event.button !== 1)
        return; this.renderer.domElement.focus({ preventScroll: true }); this.down = { x: event.clientX, y: event.clientY, button: event.button, time: performance.now(), dragged: false, lastX: event.clientX, lastY: event.clientY }; this.dragBox.style.display = 'none'; };
    private pointerMove = (event: PointerEvent) => {
        this.cursor={clientX:event.clientX,clientY:event.clientY};
        if(this.cycleAnchor&&Math.hypot(event.clientX-this.cycleAnchor.clientX,event.clientY-this.cycleAnchor.clientY)>5){this.cycle=0;this.cycleAnchor=null;}
        this.pointerInside = true;
        if (this.down?.button === 2) {
            const down = this.down;
            // Latch the drag: returning to the starting point is still a drag.
            if (down.dragged || Math.hypot(event.clientX - down.x, event.clientY - down.y) > 5) {
                down.dragged = true;
                this.renderer.domElement.style.cursor = 'grabbing';
                this.orbitBy(event.clientX - down.lastX, event.clientY - down.lastY);
                down.lastX = event.clientX;
                down.lastY = event.clientY;
            }
            return;
        }
        if (this.isTransforming || this.transform.dragging || this.navigationDrag)
            return;
        const hits = this.hits(event);
        const hit = hits[this.cycle % Math.max(1, hits.length)];
        const id = hit?.object.userData.id || null;
        this.hoverPoint = hit ? hit.point.toArray().map(round) as Vec3 : null;
        if (this.hovered !== id) {
            this.hovered = id;
            this.updateHighlights();
        }
        if(this.options.tool==='pick-point'){
            const point=this.pointOnPlane();if(this.pointPreview){this.pointPreview.visible=!!point&&this.kept(new THREE.Vector3(...point));if(point)this.pointPreview.position.fromArray(point);}
            this.requestRender();this.cb.hover(null,point,[]);this.renderer.domElement.style.cursor='crosshair';return;
        }
        this.cb.hover(id, this.hoverPoint, hits.map(h=>h.object.userData.id));
        if (this.down?.button === 0 && this.options.tool === 'select' && event.pointerType !== 'touch') {
            const distance = Math.hypot(event.clientX - this.down.x, event.clientY - this.down.y);
            if (distance > 5) {
                const rect = this.host.getBoundingClientRect();
                const crossing = event.clientX < this.down.x;
                Object.assign(this.dragBox.style, { display: 'block', left: Math.min(event.clientX, this.down.x) - rect.left + 'px', top: Math.min(event.clientY, this.down.y) - rect.top + 'px', width: Math.abs(event.clientX - this.down.x) + 'px', height: Math.abs(event.clientY - this.down.y) + 'px' });
                this.dragBox.dataset.mode = crossing ? 'crossing' : 'window';
            }
        }
    };
    private pointerUp = (event: PointerEvent) => {
        const down = this.down;
        this.down = null;
        this.dragBox.style.display = 'none';
        if (down?.button === 2) {
            this.transform.enabled = true;
            const canvas = this.renderer.domElement;
            if (canvas.hasPointerCapture(event.pointerId))
                canvas.releasePointerCapture(event.pointerId);
            canvas.style.cursor = ['pan', 'orbit'].includes(this.options.tool) ? 'grab' : this.options.tool === 'zoom' ? 'zoom-in' : this.options.tool === 'measure' ? 'crosshair' : 'default';
            if (!down.dragged) {
                const hits = this.hits(event);
                const hit = hits[this.cycle % Math.max(1, hits.length)];
                this.cb.context(event.clientX, event.clientY, hit?.object.userData.id || null, hits.map(h => h.object.userData.id), canvas.ownerDocument);
            }
            return;
        }
        if (this.navigationDrag) {
            this.navigationDrag = false;
            this.transform.enabled = true;
            this.orbit.mouseButtons.LEFT = null as never;
            this.renderer.domElement.style.cursor = ['pan', 'orbit'].includes(this.options.tool) ? 'grab' : this.options.tool === 'zoom' ? 'zoom-in' : 'default';
            return;
        }
        if (!down || this.isTransforming || this.transform.dragging)
            return;
        const distance = Math.hypot(event.clientX - down.x, event.clientY - down.y);
        if (down.button === 1) {
            if (distance < 5 && performance.now() - this.lastMiddle < 400)
                this.fit();
            this.lastMiddle = performance.now();
            return;
        }
        const hits = this.hits(event);
        const hit = hits[this.cycle % Math.max(1, hits.length)];
        if(this.options.tool==='pick-point'){
            if(distance<5){const point=this.pointOnPlane();if(point){if(this.kept(new THREE.Vector3(...point)))this.cb.pick?.(point);else this.cb.error('This point is outside the section. Move the section or show the whole model.');}else this.cb.error('This view is parallel to the placement plane. Use Top or an oblique view.');}return;
        }
        if (this.options.tool === 'measure') {
            if (distance < 5) {
                const point = hit?.point || this.ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 0, 1), 0), new THREE.Vector3());
                if (point&&this.kept(point))
                    this.measurePoint(point.clone());
            }
            return;
        }
        if (distance > 5 && this.options.tool === 'select') {
            this.boxSelect(down.x, down.y, event.clientX, event.clientY, this.selectionMode(event, true));
            return;
        }
        if (distance < 5) {
            if(this.options.tool==='select'&&this.options.selectionCycling&&!this.cycleAnchor&&hits.length>1&&this.cb.choose){this.cb.choose(event.clientX,event.clientY,hits.map(h=>h.object.userData.id),this.selectionMode(event));return;}
            if (hit)
                this.cb.select([hit.object.userData.id], this.selectionMode(event));
            else
                this.cb.select([], this.selectionMode(event));
        }
    };
    private boxSelect(x1: number, y1: number, x2: number, y2: number, mode: 'replace' | 'add' | 'toggle' | 'remove') {
        const rect = this.renderer.domElement.getBoundingClientRect(), left = Math.min(x1, x2) - rect.left, right = Math.max(x1, x2) - rect.left, top = Math.min(y1, y2) - rect.top, bottom = Math.max(y1, y2) - rect.top, crossing = x2 < x1;
        const ids: string[] = [];
        for (const e of this.project?.entities || []) {
            if (!e.visible || e.locked || (this.options.filter !== 'all' && e.kind !== this.options.filter))
                continue;
            const group = this.groups.get(e.id)!;
            const mesh = group.children.find(c => c.userData.pick) as THREE.Mesh;
            if(!group.visible)continue;
            if(this.options.section?.enabled){
                const points=this.clippedPoints(mesh).map(p=>p.project(this.camera));if(!points.length||points.every(p=>p.z>1||p.z< -1))continue;
                const xs=points.map(p=>(p.x+1)/2*rect.width),ys=points.map(p=>(1-p.y)/2*rect.height),l=Math.min(...xs),r=Math.max(...xs),t=Math.min(...ys),b=Math.max(...ys);
                if(crossing?r>=left&&l<=right&&b>=top&&t<=bottom:l>=left&&r<=right&&t>=top&&b<=bottom)ids.push(e.id);continue;
            }
            const box = new THREE.Box3().setFromObject(mesh);
            const points = [];
            for (const x of [box.min.x, box.max.x])
                for (const y of [box.min.y, box.max.y])
                    for (const z of [box.min.z, box.max.z])
                        points.push(new THREE.Vector3(x, y, z).project(this.camera));
            if (points.every(p => p.z > 1 || p.z < -1))
                continue;
            const xs = points.map(p => (p.x + 1) / 2 * rect.width), ys = points.map(p => (1 - p.y) / 2 * rect.height);
            const l = Math.min(...xs), r = Math.max(...xs), t = Math.min(...ys), b = Math.max(...ys);
            if (crossing ? r >= left && l <= right && b >= top && t <= bottom : l >= left && r <= right && t >= top && b <= bottom)
                ids.push(e.id);
        }
        this.cb.select(ids, mode);
    }
    private pointerLeave = (event:PointerEvent) => { this.pointerInside = false; if((event.relatedTarget as Element)?.closest?.('[data-viewport-picker]'))return; if (!this.down) {
        this.hovered = null;
        this.cycle = 0;
        this.cb.hover(null, null);
        this.updateHighlights();
    } };
    private contextMenu = (event: MouseEvent) => event.preventDefault();
    private navigationKeyDown = (event: KeyboardEvent) => {
        const target=((event as KeyboardEvent & {panelTarget?:HTMLElement}).panelTarget||event.target) as HTMLElement;
        if(!this.renderer.domElement.getClientRects().length||target.closest?.('input,textarea,select,button,a,dialog,[contenteditable=true],[role=button],[role=menu]'))return;
        if(event.code==='Space'&&event.shiftKey&&this.pointerInside&&this.cursor){event.preventDefault();event.stopPropagation();if(event.repeat)return;const hits=this.hits(this.cursor);if(hits.length){this.cycle=(this.cycle+1)%hits.length;this.cycleAnchor={...this.cursor};const hit=hits[this.cycle];this.hovered=hit.object.userData.id;this.hoverPoint=hit.point.toArray() as Vec3;this.updateHighlights();this.cb.hover(this.hovered,this.hoverPoint,hits.map(h=>h.object.userData.id));}return;} if (event.code === 'Space' && (this.pointerInside || target === this.renderer.domElement)) {
        this.spacePressed = true;
        event.preventDefault();
    } };
    private navigationKeyUp = (event: KeyboardEvent) => { if (event.code === 'Space')
        this.spacePressed = false; };
    private navigationBlur = () => { this.spacePressed = false; this.navigationDrag = false; this.down = null; this.dragBox.style.display = 'none'; this.transform.enabled = true; this.renderer.domElement.style.cursor = ['pan', 'orbit'].includes(this.options.tool) ? 'grab' : this.options.tool === 'zoom' ? 'zoom-in' : this.options.tool === 'measure' ? 'crosshair' : 'default'; };
    private gestureStart = (event: Event) => { event.preventDefault(); this.gestureScale = (event as Event & {
        scale: number;
    }).scale || 1; };
    private gestureChange = (event: Event) => { event.preventDefault(); const gesture = event as Event & {
        scale: number;
        clientX: number;
        clientY: number;
    }; if (!Number.isFinite(gesture.scale) || gesture.scale <= 0)
        return; const rect = this.renderer.domElement.getBoundingClientRect(); this.zoomAt(gesture.clientX || rect.left + rect.width / 2, gesture.clientY || rect.top + rect.height / 2, Math.log(this.gestureScale / gesture.scale) / .008); this.gestureScale = gesture.scale; };
    private gestureEnd = (event: Event) => { event.preventDefault(); this.gestureScale = 1; };
    private nativeWheel = (event: Event) => {const d=(event as CustomEvent).detail;if(d.mode==='zoom'&&!this.spacePressed){this.zoomAt(d.clientX,d.clientY,-d.deltaY*8)}else{this.wheel(new WheelEvent('wheel',{clientX:d.clientX,clientY:d.clientY,deltaX:-d.deltaX,deltaY:-d.deltaY,cancelable:true}))}};
    private wheel = (event: WheelEvent) => {
        event.preventDefault();
        event.stopImmediatePropagation();
        if (event.ctrlKey || event.metaKey) {
            this.zoomAt(event.clientX, event.clientY, event.deltaY);
            return;
        }
        const factor = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? this.host.clientHeight : 1;
        // Browser demo is explicitly trackpad-only: every unmodified scroll
        // vector pans in 2D; pinch / modifier-wheel above remains zoom.
        const distance = this.camera.position.distanceTo(this.orbit.target);
        const units = (this.projection==='orthographic'?this.orthoHeight:2 * distance * Math.tan(rad(this.camera.fov / 2))) / Math.max(1, this.host.clientHeight);
        const right = new THREE.Vector3().setFromMatrixColumn(this.camera.matrixWorld, 0), up = new THREE.Vector3().setFromMatrixColumn(this.camera.matrixWorld, 1);
        const offset = right.multiplyScalar(event.deltaX * factor * units).add(up.multiplyScalar(-event.deltaY * factor * units));
        this.camera.position.add(offset);
        this.orbit.target.add(offset);
        this.orbit.update();
    };
    private zoomAt(x: number, y: number, delta: number) {
        const p = this.local({ clientX: x, clientY: y });
        const pointer = new THREE.Vector2(p.x / p.w * 2 - 1, -p.y / p.h * 2 + 1);
        const normal = this.camera.getWorldDirection(new THREE.Vector3());
        const plane = new THREE.Plane().setFromNormalAndCoplanarPoint(normal, this.orbit.target);
        this.ray.setFromCamera(pointer, this.camera);
        const before = this.ray.ray.intersectPlane(plane, new THREE.Vector3())?.clone();
        const offset = this.camera.position.clone().sub(this.orbit.target);
        const distance = THREE.MathUtils.clamp(offset.length() * Math.exp(THREE.MathUtils.clamp(delta * .008, -.8, .8)), this.orbit.minDistance, this.orbit.maxDistance);
        if(this.projection==='orthographic'){this.orthoHeight=THREE.MathUtils.clamp(this.orthoHeight*Math.exp(THREE.MathUtils.clamp(delta*.008,-.8,.8)),.01,10000);this.updateProjection();}else this.camera.position.copy(this.orbit.target.clone().add(offset.setLength(distance)));
        this.orbit.update();
        this.camera.updateMatrixWorld(true);
        if (before) {
            this.ray.setFromCamera(pointer, this.camera);
            const after = this.ray.ray.intersectPlane(plane, new THREE.Vector3());
            if (after) {
                const correction = before.sub(after);
                this.camera.position.add(correction);
                this.orbit.target.add(correction);
                this.orbit.update();
            }
        }
    }
    zoom(factor: number) { const r = this.renderer.domElement.getBoundingClientRect(); this.zoomAt(r.left + r.width / 2, r.top + r.height / 2, Math.log(1 / factor) / .008); }
    private measurePoint(point: THREE.Vector3) { if (this.measureLine) {
        this.scene.remove(this.measureLine);
        this.disposeGroup(this.measureLine);
        this.measureLine = null;
    } if (!this.measureStart) {
        this.measureStart = point;
        this.cb.measure(null);
    }
    else {
        const length = this.measureStart.distanceTo(point);
        this.measureLine = new THREE.Line(new THREE.BufferGeometry().setFromPoints([this.measureStart, point]), new THREE.LineBasicMaterial({ color: 0xce8b26, depthTest: false }));
        this.measureLine.renderOrder = 80;
        this.scene.add(this.measureLine);this.clipObject(this.measureLine);
        this.cb.measure(length);
        this.measureStart = null;
    } }
    clearMeasure() { this.measureStart = null; if (this.measureLine) {
        this.scene.remove(this.measureLine);
        this.disposeGroup(this.measureLine);
        this.measureLine = null;
    } this.cb.measure(null); }
    view(view: View) { this.navigationMode='orbit'; const d = this.project?.dimensions || [22, 26, 8.4]; const target = new THREE.Vector3((this.project?.origin?.[0] || 0) + d[0] / 2, (this.project?.origin?.[1] || 0) + d[1] / 2, (this.project?.origin?.[2] || 0) + d[2] / 3); this.orbit.target.copy(target); const direction = view === 'top' ? [0, 0, 1] : view === 'front' ? [0, -1, 0] : view === 'right' ? [1, 0, 0] : [1, -1, .8]; this.orient(direction as Vec3); this.fit(); }
    orient(direction: Vec3) { const normal = new THREE.Vector3(...direction).normalize(); const distance = Math.max(2, this.camera.position.distanceTo(this.orbit.target)); this.camera.up.set(0, 0, 1); if (Math.abs(normal.z) > .999)
        this.camera.up.set(0, 1, 0); this.camera.position.copy(this.orbit.target.clone().addScaledVector(normal, distance)); this.orbit.enableRotate = true; this.camera.lookAt(this.orbit.target); this.orbit.update(); }
    turn(horizontal: number, vertical: number) { const normal = this.camera.position.clone().sub(this.orbit.target).normalize(); if (horizontal)
        normal.applyAxisAngle(this.camera.up.clone().normalize(), horizontal * Math.PI / 2); if (vertical) {
        const right = new THREE.Vector3().setFromMatrixColumn(this.camera.matrixWorld, 0).normalize();
        normal.applyAxisAngle(right, -vertical * Math.PI / 2);
    } this.orient(normal.toArray() as Vec3); }
    roll(direction: number) { const look = this.camera.getWorldDirection(new THREE.Vector3()); this.camera.up.applyAxisAngle(look, -direction * Math.PI / 2); this.camera.lookAt(this.orbit.target); this.orbit.update(); }
    orbitBy(dx: number, dy: number) { if(this.navigationMode==='look'){const direction=this.orbit.target.clone().sub(this.camera.position),distance=direction.length();direction.normalize().applyAxisAngle(new THREE.Vector3(0,0,1),-dx*.012);const right=direction.clone().cross(new THREE.Vector3(0,0,1)).normalize();const proposed=direction.clone().applyAxisAngle(right,-dy*.012);if(Math.abs(proposed.z)<.995)direction.copy(proposed);this.orbit.target.copy(this.camera.position.clone().addScaledVector(direction,distance));this.camera.lookAt(this.orbit.target);this.orbit.update();return;}
 const normal = this.camera.position.clone().sub(this.orbit.target); const distance = normal.length(); normal.normalize().applyAxisAngle(new THREE.Vector3(0, 0, 1), -dx * .012); const right = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 0, 1), normal).normalize(); if (right.length() < .1)
        right.set(1, 0, 0); const proposed = normal.clone().applyAxisAngle(right, -dy * .012); if (Math.abs(proposed.z) < .995)
        normal.copy(proposed); this.camera.up.set(0, 0, 1); this.camera.position.copy(this.orbit.target.clone().addScaledVector(normal, distance)); this.camera.lookAt(this.orbit.target); this.orbit.update(); }
    preview(id: string | null) { this.hovered = id; this.updateHighlights(); }
    fit(ids?: string[]) {this.navigationMode='orbit';
        if(!ids?.length&&this.navigationNamespace==='results'&&this.resultMesh){this.fitResultCells();return;}
        this.scene.updateMatrixWorld(true);
        const box = new THREE.Box3();
        if (ids?.length) {
            ids.forEach(id => { const obj = this.groups.get(id); if (obj)
                box.expandByObject(obj); });
        }
        else {
            const origin = new THREE.Vector3(...(this.project?.origin || [0, 0, 0]));
            box.set(origin, origin.clone().add(new THREE.Vector3(...(this.project?.dimensions || [8, 6, 3.2]))));
            for (const entity of this.project?.entities || []) {
                if (!entity.visible)
                    continue;
                const group = this.groups.get(entity.id);
                const mesh = group?.children.find(c => c.userData.pick);
                if (mesh)
                    box.expandByObject(mesh);
            }
        }
        if (box.isEmpty())
            return;
        this.frameBox(box);
    }
    fitBounds(min:Vec3,max:Vec3){const box=new THREE.Box3(new THREE.Vector3(...min),new THREE.Vector3(...max));if(!box.isEmpty())this.frameBox(box);}
    fitOpenEdges() { const box=new THREE.Box3();this.options.issueEdges.flat().forEach(p=>box.expandByPoint(new THREE.Vector3(...p)));if(!box.isEmpty())this.frameBox(box.expandByScalar(.7)); }
    isNavigationDragging(){return this.navigationDrag}
    candidates() { return this.cursor?{...this.cursor,ids:this.hits(this.cursor).map(h=>h.object.userData.id)}:null; }
    private frameBox(box:THREE.Box3) {
        const center = box.getCenter(new THREE.Vector3());
        const direction = this.camera.position.clone().sub(this.orbit.target).normalize();
        const right = new THREE.Vector3().crossVectors(this.camera.up, direction).normalize();
        const up = new THREE.Vector3().crossVectors(direction, right).normalize();
        const vertical = Math.tan(rad(this.camera.fov / 2)) * .81, horizontal = vertical * this.camera.aspect;
        let distance = 2;
        for (const x of [box.min.x, box.max.x])
            for (const y of [box.min.y, box.max.y])
                for (const z of [box.min.z, box.max.z]) {
                    const p = new THREE.Vector3(x, y, z).sub(center);
                    distance = Math.max(distance, p.dot(direction) + Math.max(Math.abs(p.dot(right)) / horizontal, Math.abs(p.dot(up)) / vertical));
                }
        if(this.projection==='orthographic'){
            let height=.1;for(const x of [box.min.x,box.max.x])for(const y of [box.min.y,box.max.y])for(const z of [box.min.z,box.max.z]){const p=new THREE.Vector3(x,y,z).sub(center);height=Math.max(height,2*Math.abs(p.dot(up))/.81,2*Math.abs(p.dot(right))/(this.camera.aspect*.81));}this.orthoHeight=height;this.updateProjection();
        }
        this.orbit.target.copy(center);
        this.camera.position.copy(center.clone().addScaledVector(direction, distance));
        this.orbit.update();
    }
    private updateProjection(){this.requestRender();if(this.camera instanceof THREE.OrthographicCamera){this.camera.top=this.orthoHeight/2;this.camera.bottom=-this.orthoHeight/2;this.camera.left=-this.orthoHeight*this.camera.aspect/2;this.camera.right=-this.camera.left;}this.camera.updateProjectionMatrix();}
    setProjection(mode:'perspective'|'orthographic'){
        if(mode===this.projection)return;
        const old=this.camera,distance=old.position.distanceTo(this.orbit.target),fov=42;
        if(mode==='orthographic')this.orthoHeight=2*distance*Math.tan(rad(fov/2));
        const next=mode==='orthographic'?Object.assign(new THREE.OrthographicCamera(-1,1,1,-1,.02,10000),{fov,aspect:old.aspect}):new THREE.PerspectiveCamera(fov,old.aspect,.02,10000);
        next.position.copy(old.position);next.up.copy(old.up);next.quaternion.copy(old.quaternion);
        if(mode==='perspective')next.position.copy(this.orbit.target.clone().add(old.position.clone().sub(this.orbit.target).normalize().multiplyScalar(this.orthoHeight/(2*Math.tan(rad(fov/2))))));
        this.camera=next;this.projection=mode;this.orbit.object=next;this.transform.camera=next;this.updateProjection();this.orbit.update();next.updateMatrixWorld(true);
    }
    setResultCells(cells:ResultCellMesh[],selectedId:string) {
        this.requestRender();
        const key=JSON.stringify(cells.map(cell=>[cell.id,cell.pieces]));
        this.resultCells=cells;
        if(key!==this.resultGeometryKey){
            this.resultGeometryKey=key;this.resultFaceIds=[];
            if(this.resultMesh){this.scene.remove(this.resultMesh);this.resultMesh.geometry.dispose();this.resultMesh.material.dispose();}
            const positions:number[]=[];
            for(const cell of cells)for(const piece of cell.pieces)for(let i=1;i<piece.length-1;i++){positions.push(...piece[0],...piece[i],...piece[i+1]);this.resultFaceIds.push(cell.id)}
            const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));geometry.computeBoundingSphere();
            this.resultMesh=new THREE.Mesh(geometry,new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-1}));
            this.resultMesh.name='Captured mapping cells';this.resultMesh.renderOrder=20;this.scene.add(this.resultMesh);
        }
        if(this.resultMesh){const palette=new Map(cells.map(cell=>[cell.id,new THREE.Color(cell.color)])),colors:number[]=[];for(const id of this.resultFaceIds){const color=palette.get(id)!;for(let i=0;i<3;i++)colors.push(color.r,color.g,color.b)}const attribute=this.resultMesh.geometry.getAttribute('color') as THREE.BufferAttribute|undefined;if(attribute?.array.length===colors.length){(attribute.array as Float32Array).set(colors);attribute.needsUpdate=true}else this.resultMesh.geometry.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));}
        if(this.resultSelection){this.scene.remove(this.resultSelection);this.resultSelection.geometry.dispose();(this.resultSelection.material as THREE.Material).dispose();this.resultSelection=null;}
        const selected=cells.find(cell=>cell.id===selectedId);
        if(selected){const edges=selected.pieces.flatMap(piece=>piece.flatMap((point,i)=>[...point,...piece[(i+1)%piece.length]]));this.resultSelection=new THREE.LineSegments(new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute(edges,3)),new THREE.LineBasicMaterial({color:'#173b55',depthTest:false}));this.resultSelection.renderOrder=1000;this.scene.add(this.resultSelection);}
    }
    pickResultCell(clientX:number,clientY:number):string|null {
        if(!this.resultMesh)return null;const rect=this.renderer.domElement.getBoundingClientRect();this.ray.setFromCamera(new THREE.Vector2((clientX-rect.left)/rect.width*2-1,-(clientY-rect.top)/rect.height*2+1),this.camera);this.resultMesh.updateMatrixWorld(true);const hit=this.ray.intersectObject(this.resultMesh,false)[0];return hit?.faceIndex!==undefined&&hit.faceIndex!==null?this.resultFaceIds[hit.faceIndex]||null:null;
    }
    fitResultCells(){const box=new THREE.Box3();for(const cell of this.resultCells)for(const piece of cell.pieces)for(const point of piece)box.expandByPoint(new THREE.Vector3(...point));if(!box.isEmpty())this.frameBox(box.expandByScalar(.3));}
    private navigationKey(){return 'isimpa-navigation:'+(this.navigationNamespace==='model'?'':this.navigationNamespace+':')+this.project?.name;}
    saveHome(){localStorage.setItem(this.navigationKey(),JSON.stringify({position:this.camera.position.toArray(),target:this.orbit.target.toArray(),up:this.camera.up.toArray(),height:this.projection==='orthographic'?this.orthoHeight:2*this.camera.position.distanceTo(this.orbit.target)*Math.tan(rad(21))}));}
    resetHome(){localStorage.removeItem(this.navigationKey());this.view('iso');}
    home(){this.navigationMode='orbit';try{const value=JSON.parse(localStorage.getItem(this.navigationKey())||'null');if(value&&[value.position,value.target,value.up].every(a=>Array.isArray(a)&&a.length===3&&a.every(Number.isFinite))){this.camera.position.fromArray(value.position);this.camera.up.fromArray(value.up);this.orbit.target.fromArray(value.target);if(Number.isFinite(value.height)&&value.height>0)this.orthoHeight=value.height;this.updateProjection();this.camera.lookAt(this.orbit.target);this.orbit.update();return;}}catch{}this.view('iso');}
    exportViewImage(width:number,format:'png'|'jpeg'|'bmp'='png',requestedHeight?:number){
        const size=this.renderer.getSize(new THREE.Vector2()),ratio=this.renderer.getPixelRatio(),aspect=this.camera.aspect,height=requestedHeight??Math.round(width*size.y/size.x);if(!Number.isInteger(width)||width<320||width>4096||!Number.isInteger(height)||height<240||height>4096)throw Error('Use an integer width from 320 to 4096 px, with height no greater than 4096 px.');
        try{this.renderer.setPixelRatio(1);this.renderer.setSize(width,height,false);this.camera.aspect=width/height;this.updateProjection();this.renderScene();const out=document.createElement('canvas');out.width=width;out.height=height;const ctx=out.getContext('2d')!;ctx.drawImage(this.renderer.domElement,0,0);if(this.options.section?.enabled){const text='Section · '+sectionEquation(this.options.section);ctx.font='14px sans-serif';ctx.fillStyle='#ffffffee';ctx.fillRect(10,10,ctx.measureText(text).width+20,28);ctx.fillStyle='#24445f';ctx.fillText(text,20,29);}return format==='bmp'?bitmapUrl(out):out.toDataURL(format==='png'?'image/png':'image/jpeg',.92);}finally{this.renderer.setPixelRatio(ratio);this.renderer.setSize(size.x,size.y,false);this.camera.aspect=aspect;this.updateProjection();this.renderScene();}
    }
    private designPlayback:THREE.Group|null=null;
    setDesignPlayback(kind:'particles'|'intensity',time:number){
        this.requestRender();
        if(!this.project)return;const size=this.project.dimensions,origin=this.project.origin||[0,0,0];
        if(this.designPlayback?.userData.kind!==kind){if(this.designPlayback){this.scene.remove(this.designPlayback);this.disposeGroup(this.designPlayback)}const group=new THREE.Group();group.name='Design playback fixture';group.userData.kind=kind;if(kind==='particles'){const points=new THREE.Points(new THREE.BufferGeometry().setAttribute('position',new THREE.BufferAttribute(new Float32Array(36),3)),new THREE.PointsMaterial({color:0xb76b26,size:7,sizeAttenuation:false,depthTest:false,depthWrite:false,transparent:true,opacity:1}));points.renderOrder=1800;group.add(points)}else for(let i=0;i<30;i++){const arrow=new THREE.ArrowHelper(new THREE.Vector3(1,0,0),new THREE.Vector3(),Math.max(...size)*.055,0x337f87);arrow.traverse(o=>{o.renderOrder=1800;const m=(o as THREE.Mesh).material;if(m&&!Array.isArray(m)){m.depthTest=false;m.depthWrite=false;m.transparent=true;m.opacity=1}});group.add(arrow)}this.designPlayback=group;this.scene.add(group)}
        if(kind==='particles'){const positions=(this.designPlayback.children[0] as THREE.Points).geometry.getAttribute('position');for(let i=0;i<12;i++){const phase=time*Math.PI+i*.71;positions.setXYZ(i,origin[0]+size[0]*(.5+.43*Math.sin(phase)),origin[1]+size[1]*(.5+.43*Math.cos(phase*.83+i*.2)),origin[2]+size[2]*(.25+.2*Math.sin(phase*.61)))}positions.needsUpdate=true;}else this.designPlayback.children.forEach((object,i)=>{object.position.set(origin[0]+size[0]*(.1+(i%6)/5*.8),origin[1]+size[1]*(.1+Math.floor(i/6)/4*.8),origin[2]+size[2]*.3);(object as THREE.ArrowHelper).setDirection(new THREE.Vector3(Math.cos(time*Math.PI+i*.27),Math.sin(time*Math.PI+i*.27),.15).normalize())});
    }
    savedViewState():CameraPose{return {position:this.camera.position.toArray() as Vec3,target:this.orbit.target.toArray() as Vec3,up:this.camera.up.toArray() as Vec3,projection:this.projection,height:this.orthoHeight,navigation:this.navigationMode};}
    restoreViewState(p:CameraPose){validateCameraPose(p);this.setProjection(p.projection);this.navigationMode=p.navigation;this.camera.position.fromArray(p.position);this.camera.up.fromArray(p.up);this.orbit.target.fromArray(p.target);this.orthoHeight=p.height;this.updateProjection();this.camera.lookAt(this.orbit.target);this.orbit.update();}
    lookFrom(position:Vec3,direction:Vec3){const v=new THREE.Vector3(...direction);if(v.length()<1e-8)throw Error('Use a non-zero look direction.');this.restoreViewState({position:[...position],target:new THREE.Vector3(...position).add(v.normalize()).toArray() as Vec3,up:Math.abs(v.z)>.99?[0,1,0]:[0,0,1],projection:'perspective',height:1,navigation:'look'});}
    cameraState() { return { position: this.camera.position.toArray(), target: this.orbit.target.toArray() }; }
    dispose() { if(this.disposed)return;this.frameOwner.removeEventListener('blur',this.navigationBlur);this.frameOwner.removeEventListener('resize',this.ownerResized);this.pixelRatioQuery?.removeEventListener('change',this.pixelRatioChanged);this.disposed=true;this.frameOwner.cancelAnimationFrame(this.frame);this.frame=0;this.intersectionObserver?.disconnect();this.visibilityDocument.removeEventListener('visibilitychange',this.requestRender);this.scene.removeEventListener('childadded',this.requestRender);this.scene.removeEventListener('childremoved',this.requestRender);this.orbit.removeEventListener('change',this.requestRender);this.transform.removeEventListener('change',this.requestRender);if(this.designPlayback)this.disposeGroup(this.designPlayback);if(this.normalDrawing)this.disposeGroup(this.normalDrawing);if(this.sectionDrawing){this.scene.remove(this.sectionDrawing);this.disposeGroup(this.sectionDrawing);}if(this.resultMesh){this.resultMesh.geometry.dispose();this.resultMesh.material.dispose();}if(this.resultSelection){this.resultSelection.geometry.dispose();(this.resultSelection.material as THREE.Material).dispose();}if(this.pointPreview){this.scene.remove(this.pointPreview);this.disposeGroup(this.pointPreview);this.pointPreview=null;}this.disposed = true; this.frameOwner.cancelAnimationFrame(this.frame); this.resizeObserver.disconnect(); this.clearPivot(); this.orbit.dispose(); this.transform.dispose(); const c = this.renderer.domElement; c.removeEventListener('pointerdown', this.pointerDown, true); c.removeEventListener('pointermove', this.pointerMove); c.removeEventListener('pointerup', this.pointerUp); c.removeEventListener('pointercancel', this.navigationBlur); c.removeEventListener('keydown', this.navigationKeyDown); c.removeEventListener('keyup', this.navigationKeyUp); c.removeEventListener('pointerleave', this.pointerLeave); c.removeEventListener('contextmenu', this.contextMenu); c.removeEventListener('isimpa-native-wheel',this.nativeWheel);c.removeEventListener('wheel', this.wheel, true); window.removeEventListener('keydown', this.navigationKeyDown); window.removeEventListener('keyup', this.navigationKeyUp); window.removeEventListener('blur', this.navigationBlur); window.removeEventListener('isimpa-panel-mounted', this.panelMoved); c.removeEventListener('webglcontextlost', this.contextLost);c.removeEventListener('webglcontextrestored',this.contextRestored); c.removeEventListener('gesturestart', this.gestureStart); c.removeEventListener('gesturechange', this.gestureChange); c.removeEventListener('gestureend', this.gestureEnd); for (const g of this.groups.values())
        this.disposeGroup(g); if(this.selectionOutline)this.disposeGroup(this.selectionOutline);if(this.diagnosticLines)this.disposeGroup(this.diagnosticLines);this.xrayTransparency.dispose();this.renderer.dispose();this.renderer.forceContextLoss(); c.remove(); this.dragBox.remove(); }
}
