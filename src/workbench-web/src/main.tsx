import {workbenchMenu} from './workbench-menus';
import {ContextMenu} from './context-menu';
import {ModelRibbon,ResultsRibbon} from './workbench-chrome';
import {resultFrequencyLabel,queryBands} from './analysis';
import {NativeWorkbench} from './native-workbench';
import {selectionIntent,type SelectionIntent} from './selection-gestures';
import {savedReflectionStudy} from './reflection-study';
import {hasEnergyResponse} from './response-comparison-data';
import {industrialStudy} from './industrial-demo';
import {MappingExclusions} from './mapping-exclusions';
import {LibraryTools} from './library-tools';
import {GeometryTools} from './geometry-tools';
import {MeshingEditor,SignalRoutingEditor} from './native-settings';
import {ViewTools} from './view-tools';
import {ResultCatalog,ReferenceData,ChartTools} from './result-tools';
import {ParameterStudies} from './parameter-studies';
import {ExpertTools} from './expert-tools';
import {PreferencesTools} from './preferences-tools';
import {GroupOrganizer,ReceiverPropertiesEditor,SceneBindingEditor} from './model-tools';
import {modelCreateCommands,projectDataCommands} from './model-commands';
import {FittingZoneEditor} from './fitting-zone';
import {CalculationManager} from './calculation-manager';
import {activeCalculation,createCalculation,tickCalculation,stopCalculation,recoverCalculations,calculationLogText,type CalculationRecord,type DemoCase} from './calculation-jobs';
import {AdvancedInputsEditor,AdvancedResults} from './advanced-calculation';
import {advancedStudy,advancedCases,captureAdvanced,calculationRecoveryStudy,type AdvancedKind} from './advanced-model';
import {ResponseComparison} from './response-comparison';
import {StudyReport} from './study-report';
import {defaultSection,SectionState,sectionEquation} from './section';
import {SectionControls} from './section-controls';
import {ProjectProvider,useLifecycle} from './project-context';
import {ProjectManager} from './project-manager';
import {CadReviewDialog} from './cad-review';
import {LifecycleGuide} from './lifecycle-guide';
import {useDraftRegistration,pendingDrafts} from './drafts';
import {exampleStudy} from './domain';
import {createStudy} from './study-model';
import {blankProject} from './project-primitives';
import './project-lifecycle.css';
import {responseDuration,syntheticEnergyResponse} from './synthetic-response';
import {scalarComparisonProblem} from './result-comparison';
import {calculationRequest,calculationGroups} from './calculation-plan';
import {resultColor} from './result-mapping';
import {CalculateWorkspace,CalculationDetails,CalculationProjectReference,CalculationFocus,CalculationSection,scrollToCalculationSection,requestProblems} from './calculation';
import { createTwoShoeboxProject } from './two-shoebox';
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { createRoot } from 'react-dom/client';
import { BANDS, bandLabel, clone, captureProjectInputs, doc, Entity, initialProject, issues, Kind, mat, materials, MATERIALS, parseNumber, Profile, Project, Run, seedRuns, shared, syntheticRun, Tool, Vec3, Workspace, receiverComparisonProblem } from './domain';
import { Button, Field, Icon, IconName, ObjectTable, ObjectTree, Properties, Spectrum, useDocument } from './components';
import { DemoJob, DemoJobPanel, ReceiverProbe, CompareWorkspace, metricLabel, metricUnit, resultSamples, filteredSamples, Query, ResultProperties, ResultsWorkspace, RunHistory, queryForRun, resultSupportsMetric, availableResultMetrics, hasEchogram, showingEchogram, defaultLegend, resultValue } from './analysis';
import { SceneEngine, SceneOptions, View } from './scene';
import { NavigationCube } from './navigation-cube';
import { analyseGeometry, geometryProtected, worldPoints } from './geometry';
import { RoomProperties } from './room-properties';
import { SourceEditor, SourceRequest } from './source-editor';
import { MappingReceiverDialog } from './mapping-receiver';
import { GeometryReview } from './geometry-review';
import { MaterialBrowser } from './material-browser';
import { DockablePanel, PanelControls, PanelProvider, usePanels, activePanelDocument } from './docking';
import './styles.css';
import './compact-ui.css';
interface Preferences {
    profile: Profile;
    dock: 'left' | 'right';
    dark: boolean;
    pinned: boolean;
    treeWidth: number;
    calculationWidth: number;
    calculationProjectWidth: number;
    calculationDock: 'left' | 'right';
    resultsDock: 'left' | 'right';
    resultsWidth: number;
    resultsCatalogWidth: number;
    mappingProbeOpen: boolean;
    pointProbeOpen: boolean;
    propsWidth: number;
    tableHeight: number;
    tableVisible: boolean;
    worksheetOpen: boolean;
    colorBy: 'material' | 'group';
    selectionCycling: boolean;
    grid: boolean;
    snap: boolean;
}
const defaults: Preferences = { profile: 'cad', dock: 'right', dark: false, pinned: true, treeWidth: 225, propsWidth: 300, calculationWidth: 340, calculationProjectWidth: 260, calculationDock: 'right', resultsDock: 'right', resultsWidth: 320, resultsCatalogWidth: 260, mappingProbeOpen: false, pointProbeOpen: true, tableHeight: 220, tableVisible: true, worksheetOpen: false, colorBy: 'material', selectionCycling: false, grid: true, snap: false };
function loadPrefs() { try {
    return { ...defaults, ...JSON.parse(localStorage.getItem('isimpa-lab-v2-preferences') || '{}'), profile: 'cad' as Profile, dark: false };
}
catch {
    return defaults;
} }
const download = (name: string, text: string, type = 'text/plain') => { const blob = new Blob([text], { type }); const url = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = url; a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000); };
const errorText = (e: unknown) => e instanceof Error ? e.message : String(e);
function Viewport({project,selection,options,view,label,onReady,onContext,onHover,onMeasure,onError,onTransform,onPick,onSectionChange}:{
 project:Project;selection:string[];options:SceneOptions;view:View;label:string;onSectionChange?:(section:SectionState)=>void;onReady?:(engine:SceneEngine|null)=>void;onPick?:(point:Vec3)=>void;onContext:(x:number,y:number,id:string|null,hits:string[],owner?:Document)=>void;onHover:(id:string|null,point:Vec3|null)=>void;onMeasure:(length:number|null)=>void;onError:(text:string)=>void;onTransform:(values:{id:string;position:Vec3;rotation:Vec3}[])=>void;
}) {
 const host=useRef<HTMLDivElement>(null),root=useRef<HTMLDivElement>(null),engine=useRef<SceneEngine|null>(null);
 const [sectionOpen,setSectionOpen]=useState(false);
 const [error,setError]=useState(''),[navigationEngine,setNavigationEngine]=useState<SceneEngine|null>(null),[caption,setCaption]=useState(label),[overlaps,setOverlaps]=useState<string[]>([]),[picker,setPicker]=useState<{ids:string[];x:number;y:number;mode:SelectionIntent}|null>(null);
 const callbacks=useRef({onReady,onContext,onHover,onMeasure,onError,onTransform,onPick});callbacks.current={onReady,onContext,onHover,onMeasure,onError,onTransform,onPick};
 const choose=(x:number,y:number,ids:string[],mode:SelectionIntent='replace')=>{const rect=root.current!.getBoundingClientRect();setPicker({ids,mode,x:Math.max(4,Math.min(rect.width-290,x-rect.left+10)),y:Math.max(36,Math.min(rect.height-280,y-rect.top+8))})};
 useEffect(()=>{if(!host.current)return;try{const e=new SceneEngine(host.current,{select:(ids,mode)=>{setPicker(null);doc.select(ids,mode)},choose,hover:(id,point,ids=[])=>{callbacks.current.onHover(id,point);setOverlaps(old=>old.join('|')===ids.join('|')?old:ids)},context:(x,y,id,hits,owner)=>callbacks.current.onContext(x,y,id,hits,owner),pick:point=>callbacks.current.onPick?.(point),transform:v=>callbacks.current.onTransform(v),measure:v=>callbacks.current.onMeasure(v),error:text=>{setError(text);callbacks.current.onError(text)}},view);engine.current=e;setNavigationEngine(e);callbacks.current.onReady?.(e);return()=>{callbacks.current.onReady?.(null);e.dispose();engine.current=null}}catch(e){setError('3D could not start. Enable WebGL or try Chrome.');callbacks.current.onError(errorText(e))}},[]);
 useEffect(()=>engine.current?.sync(project,selection,options),[project,selection,options]);useEffect(()=>engine.current?.view(view),[view]);
 useEffect(()=>{setPicker(null);setOverlaps([]);},[JSON.stringify(options.section)]);
 useEffect(()=>setSectionOpen(false),[project.projectId]);
 useEffect(()=>{if(!picker)return;const owner=root.current!.ownerDocument.defaultView||window;const escape=(e:KeyboardEvent)=>{if(e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation();setPicker(null);engine.current?.preview(null)}};const outside=(e:PointerEvent)=>{if(!(e.target as Element)?.closest?.('[data-viewport-picker]')){setPicker(null);engine.current?.preview(null)}};owner.addEventListener('keydown',escape,true);owner.addEventListener('pointerdown',outside,true);return()=>{owner.removeEventListener('keydown',escape,true);owner.removeEventListener('pointerdown',outside,true)}},[picker]);
 return <div className="model-viewport"> {sectionOpen&&onSectionChange&&options.section&&<SectionControls project={project} section={options.section} onChange={onSectionChange} onClose={()=>{setSectionOpen(false);root.current?.querySelector<HTMLButtonElement>('.section-toggle')?.focus({preventScroll:true})}}/> }<div key="canvas" ref={root} className="viewport" data-viewport={label}><div className="viewport-label"><span>{caption}</span><span>{options.style==='xray'?'X-ray':options.style==='wire'?'Wireframe':'Shaded'} · World XYZ</span>{onSectionChange&&options.section&&<Button className="section-toggle" active={options.section.enabled} aria-expanded={sectionOpen} title="Section / clipping controls" onClick={()=>{setSectionOpen(!sectionOpen);if(!sectionOpen&&!options.section!.enabled)onSectionChange({...options.section!,enabled:true})}}>Section</Button>}</div>
 {!sectionOpen&&onSectionChange&&options.section?.enabled&&<div className="section-badge"><button onClick={()=>setSectionOpen(true)} title={sectionEquation(options.section)+' · Open section controls'}>Section · {sectionEquation(options.section)}</button><Button icon="close" title="Show whole model" onClick={()=>onSectionChange({...options.section!,enabled:false})}/></div>}<div ref={host} className="webgl-host"/>{options.selectionCycling&&overlaps.length>1&&!picker&&<button className="overlap-badge" data-viewport-picker title="Choose among overlapping objects. Shift+Space cycles candidates." onClick={event=>{const c=engine.current?.candidates();if(c)choose(c.clientX,c.clientY,c.ids,selectionIntent(event))}}><Icon name="layers" size={13}/>{overlaps.length} under cursor · Choose</button>}{options.issueEdges.length>0&&<button className="enclosure-badge" onClick={()=>{if(options.section&&onSectionChange)onSectionChange({...options.section,enabled:false});engine.current?.fitOpenEdges()}}><i/>{options.reviewIds.length?'Preview opening':'Open enclosure'} · {options.issueEdges.length} edges · Locate</button>}
 {picker&&<div className="viewport-picker" data-viewport-picker role="dialog" aria-label="Choose object under cursor" style={{left:picker.x,top:picker.y}}><header><strong>Choose object · {picker.ids.length}</strong><Button icon="close" title="Cancel object selection" onClick={()=>{setPicker(null);engine.current?.preview(null)}}/></header><p>Hover to preview through other surfaces.</p><div>{picker.ids.map((id,i)=>{const e=project.entities.find(e=>e.id===id)!;return <button key={id} data-pick-object={id} onMouseEnter={()=>engine.current?.preview(id)} onFocus={()=>engine.current?.preview(id)} onClick={event=>{doc.select([id],event.shiftKey||event.ctrlKey||event.metaKey?selectionIntent(event):picker.mode);engine.current?.preview(null);setPicker(null)}}><small>{i+1}</small><span><strong>{e.name}</strong><em>{e.kind==='surface'?'Surface':e.kind==='mapping'?'Mapping surface':e.kind==='receiver'?'Point receiver':'Source'} · {e.layer}</em></span></button>})}</div></div>}
 {error&&<div className="viewport-error"><Icon name="warning"/><strong>3D viewport unavailable</strong><span>{error}</span></div>}<div className="axis-legend"><b className="axis-z">Z up</b><span><b className="axis-x">X</b><b className="axis-y">Y</b></span></div>{navigationEngine&&<NavigationCube engine={navigationEngine} onCaption={setCaption}/>}</div></div>;
}
type Dialog = 'mapping-exclusions'|'libraries'|'geometry-tools'|'meshing'|'signals'|'named-views'|'result-catalog'|'reference-data'|'chart-tools'|'parameter-studies'|'extensions'|'preferences'|'groups'|'receiver-properties'|'scene-binding'|'mapping-from-surfaces'|'normals' | 'fitting-zone' | 'array' | 'material' | 'transform' | 'selection-set' | 'checks' | 'help' | 'point-receiver' | 'plan-receiver' | 'recovery' | 'room-primitive' | null;
function App() {
    const lifecycle=useLifecycle();
    const snapshot = useDocument(), { project, selection, study } = snapshot;
    const panels = usePanels();
    const geometry = useMemo(() => analyseGeometry(project), [project]);
    const [section,setSection]=useState<SectionState>(()=>defaultSection(project));
    useEffect(()=>setSection(defaultSection(project)),[study.id,JSON.stringify([project.origin,project.dimensions])]);
    const [prefs, setPrefs] = useState<Preferences>(loadPrefs);
    const [sourceRequest,setSourceRequest]=useState<SourceRequest>({serial:0,mode:'inspect'}),[pickZ,setPickZ]=useState<number|null>(null),[pickLabel,setPickLabel]=useState('Pick point');
    const pickHandler=useRef<((point:Vec3)=>void)|null>(null);
    const cancelSourcePick=()=>{pickHandler.current=null;setPickZ(null);setTool(old=>old==='pick-point'?'select':old);};
    const [nativeMode,setNativeMode]=useState(()=>new URLSearchParams(location.search).has('native'));
    const nativeModeRef=useRef(nativeMode);nativeModeRef.current=nativeMode;
    const [workspace, setWorkspaceState] = useState<Workspace>(() => location.hash==='#simulate'?'calculate':location.hash==='#compare'?'results':['model','calculate','results'].includes(location.hash.slice(1))?location.hash.slice(1) as Workspace:'model');
    const [resultsMode,setResultsMode]=useState<'single'|'compare'|'response'>(()=>location.hash==='#compare'?'compare':'single');
    const comparing=workspace==='results'&&resultsMode==='compare';
    const [activityOpen,setActivityOpen]=useState(false);
    const [calculationFocus,setCalculationFocus]=useState<CalculationFocus>({section:'outputs'});
    const [calculationOverlayOpen,setCalculationOverlayOpen]=useState(false);
    const [resultsDetailsOverlayOpen,setResultsDetailsOverlayOpen]=useState(false);
    const [narrowCalculation,setNarrowCalculation]=useState(()=>matchMedia('(max-width:1000px)').matches);
    useEffect(()=>{const media=matchMedia('(max-width:1000px)');const update=()=>setNarrowCalculation(media.matches);media.addEventListener('change',update);return()=>media.removeEventListener('change',update)},[]);
    const [tool, setTool] = useState<Tool>('select'), [filter, setFilter] = useState<Kind | 'all'>('all'), [style, setStyle] = useState<'xray' | 'solid' | 'wire'>('xray'), [view, setView] = useState<View>('iso'), [split, setSplit] = useState(false), [showAim, setShowAim] = useState(true), [propertiesOpen, setPropertiesOpen] = useState(false), [objectsOpen, setObjectsOpen] = useState(false);
    const runs=useMemo(()=>study.runs.filter(r=>!study.runPresentation?.[r.id]?.archived).map(r=>study.runPresentation?.[r.id]?.name?{...r,name:study.runPresentation[r.id].name!}:r),[study.runs,study.runPresentation]);
    const [cadMode,setCadMode]=useState<'import'|'update'|null>(null);
    const [query, setQuery] = useState<Query>(() => {const initial:Query={runId:runs[0]?.id||'',receiverId:'',area:'all',domain:'mapping',mappingId:'all',view:'spectrum',metric:'total',band:1000,min:50,max:85};return runs[0]?queryForRun(runs[0],initial,true):initial});
    const [leftId, setLeftId] = useState(runs[0]?.id||''), [rightId, setRightId] = useState(runs[1]?.id||runs[0]?.id||'');
    const [comparisonDisplay,setComparisonDisplay]=useState<'side'|'overlay'|'difference'>('side');
    const [differenceLimits,setDifferenceLimits]=useState<Record<Query['metric'],{min:number;max:number}>>({direct:{min:-10,max:10},total:{min:-10,max:10},t20:{min:-.5,max:.5},c50:{min:-10,max:10}});
    const visibleQuery=comparing&&comparisonDisplay==='difference'?{...query,...differenceLimits[query.metric]}:query;
    const updateComparisonQuery=(next:Query)=>{if(comparisonDisplay==='difference'){const changed=next.metric!==query.metric;if(!changed)setDifferenceLimits(old=>({...old,[next.metric]:{min:next.min,max:next.max}}));setQuery({...next,...(changed?defaultLegend(next.metric):{min:query.min,max:query.max})});}else setQuery(next)};

    const [jobs,setJobs]=useState<CalculationRecord[]>(()=>recoverCalculations(study.calculations||[])),[lastRunId,setLastRunId]=useState(''),[reportOpen,setReportOpen]=useState(false);
    const jobsRef=useRef(jobs),jobOwner=useRef(study.id);const job=jobs.at(-1),busy=jobs.some(activeCalculation);
    const commitJobs=(next:CalculationRecord[],persist=true)=>{jobsRef.current=next;setJobs(next);if(persist)doc.updateStudyRecords({calculations:next})};
    useEffect(()=>{
        const restore=()=>{const owner=doc.getSnapshot().study;jobOwner.current=owner.id;const next=recoverCalculations(owner.calculations||[]);jobsRef.current=next;setJobs(next);setReportOpen(false);if(JSON.stringify(next)!==JSON.stringify(owner.calculations||[]))doc.updateStudyRecords({calculations:next});};
        restore();window.addEventListener('isimpa-project-opened',restore);return()=>window.removeEventListener('isimpa-project-opened',restore);
    },[study.id]);
    const timer = useRef<ReturnType<typeof setInterval> | null>(null);
    const primary = useRef<SceneEngine | null>(null), secondary = useRef<SceneEngine | null>(null);
    const [toast, setToast] = useState(''), [toastError, setToastError] = useState(false);
    const toastTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
    const [hover, setHover] = useState<{
        id: string | null;
        point: Vec3 | null;
    }>({ id: null, point: null });
    const [toastOwner, setToastOwner] = useState<Document>(document);
    const [measurement, setMeasurement] = useState<number | null>(null);
    const [dialog, setDialog] = useState<Dialog>(()=>snapshot.recoveryNotice?'recovery':null);
    const [context, setContext] = useState<{
        x: number;
        y: number;
        hits: string[];
        menu?: string;
        ownerDocument?: Document;
    } | null>(null);
    const [command, setCommand] = useState('');
    const commandRef = useRef<HTMLInputElement>(null), fileRef = useRef<HTMLInputElement>(null);
    const lastAction = useRef('select');
    const selected = selection.map(id => project.entities.find(e => e.id === id)).filter(Boolean) as Entity[];
    useEffect(() => { document.documentElement.dataset.theme = prefs.dark ? 'dark' : 'light'; document.documentElement.dataset.profile = prefs.profile; try {
        localStorage.setItem('isimpa-lab-v2-preferences', JSON.stringify(prefs));
    }
    catch { } }, [prefs]);
    const notify = (text: string, error = false) => { setToastOwner(activePanelDocument()); setToast(text); setToastError(error); if (toastTimer.current)
        clearTimeout(toastTimer.current); toastTimer.current = setTimeout(() => setToast(''), error ? 5500 : 3000); };
    useEffect(() => { setToast(''); setToastError(false); }, [project]);
    const runSafe = (fn: () => void) => { try {
        fn();
    }
    catch (e) {
        notify(errorText(e), true);
    } };
    const go = (target: Workspace|'simulate'|'compare') => {if(pendingDrafts().some(d=>d.id.startsWith('native-transport-'))){notify('Store or discard the native transport options before changing workspace.',true);return;}goDirect(target)};
    const goDirect = (target: Workspace|'simulate'|'compare') => { const next=target==='simulate'?'calculate':target==='compare'?'results':target;if(target==='compare')setResultsMode('compare');if(next!=='model')cancelSourcePick();setWorkspaceState(next); location.hash = next; setContext(null); setPropertiesOpen(false); setObjectsOpen(false); };
    useEffect(() => { const fn = () => { const raw=location.hash.slice(1);const next=raw==='simulate'?'calculate':raw==='compare'?'results':raw;if(raw==='compare')setResultsMode('compare');if(['model','calculate','results'].includes(next)){setWorkspaceState(next as Workspace);if(raw==='simulate'||raw==='compare')history.replaceState(null,'','#'+next);} }; window.addEventListener('hashchange', fn); return () => window.removeEventListener('hashchange', fn); }, []);
    useEffect(() => () => { if (timer.current)
        clearInterval(timer.current); if (toastTimer.current)
        clearTimeout(toastTimer.current); }, []);
    useEffect(()=>{const beforeUnload=(e:BeforeUnloadEvent)=>{if(jobsRef.current.some(activeCalculation)){e.preventDefault();e.returnValue='';}};window.addEventListener('beforeunload',beforeUnload);return()=>window.removeEventListener('beforeunload',beforeUnload)},[]);
    const [showNormals,setShowNormals]=useState(false);const [faceSide,setFaceSide]=useState<'both'|'front'|'back'>('both');
    const sceneOptions = useMemo<SceneOptions>(() => ({ faceSide,showNormals, profile: prefs.profile, filter, tool, style, grid: prefs.grid, snap: prefs.snap, dark: prefs.dark, showAim, pickZ, section, colorBy: prefs.colorBy, selectionCycling:prefs.selectionCycling, reviewIds:snapshot.pendingImpact?.ids||[], issueEdges: snapshot.pendingImpact?.after.openEdges || geometry.openEdges }), [faceSide,showNormals,prefs.profile, prefs.grid, prefs.snap, prefs.dark, prefs.colorBy, prefs.selectionCycling, filter, tool, style, showAim, pickZ, section, geometry, snapshot.pendingImpact]);
    const splitOptions = useMemo<SceneOptions>(() => ({ ...sceneOptions, tool: sceneOptions.tool==='pick-point'?'pick-point':'select' }), [sceneOptions]);
    useEffect(()=>{if(!panels.layout.sources.open||workspace!=='model')cancelSourcePick();},[panels.layout.sources.open,workspace]);
    const revealCalculationSection=(section:CalculationSection)=>{if(workspace!=='calculate')go('calculate');setCalculationFocus({section});setTimeout(()=>scrollToCalculationSection(section),60)};
    const calculationDetailsVisible=panels.layout.calculation.open&&(panels.layout.calculation.mode!=='docked'||!narrowCalculation||calculationOverlayOpen);
    const toggleCalculationDetails=()=>{
        const state=panels.layout.calculation;
        if(state.mode==='window'&&state.open){panels.openWindow('calculation');return;}
        if(state.mode==='docked'&&matchMedia('(max-width:1000px)').matches){const open=!state.open||!calculationOverlayOpen;setCalculationOverlayOpen(open);panels.show('calculation');if(open)panels.set('calculation-project',{open:false});}
        else panels.set('calculation',{open:!state.open});
    };
    const resultsDetailsVisible=panels.layout['result-details'].open&&(panels.layout['result-details'].mode!=='docked'||!narrowCalculation||resultsDetailsOverlayOpen);
    const resultProbeOpen=query.domain==='mapping'?prefs.mappingProbeOpen:prefs.pointProbeOpen;
    const toggleResultProbe=()=>{const state=panels.layout.probe;if(state.mode==='window'&&state.open){panels.openWindow('probe');return;}panels.show('probe');setPrefs(p=>({...p,[query.domain==='mapping'?'mappingProbeOpen':'pointProbeOpen']:!state.open||!resultProbeOpen}));};
    const closeResultProbe=()=>{panels.set('probe',{open:true,mode:'docked'});setPrefs(p=>({...p,[query.domain==='mapping'?'mappingProbeOpen':'pointProbeOpen']:false}));};
    const toggleResultsDetails=()=>{const state=panels.layout['result-details'];if(state.mode==='window'&&state.open){panels.openWindow('result-details');return;}if(state.mode==='docked'&&matchMedia('(max-width:1000px)').matches){const open=!state.open||!resultsDetailsOverlayOpen;setResultsDetailsOverlayOpen(open);panels.show('result-details');if(open)panels.set('run-history',{open:false});}else panels.set('result-details',{open:!state.open});};
    const action = (name: string) => {
        setContext(null);
        if(pickHandler.current)cancelSourcePick();
        if (['select','move','rotate','pan','orbit','zoom','transform','copy','array','measure','hide','isolate','show-all','fit','fit-selection'].includes(name))
            lastAction.current = name;
        runSafe(() => {
            switch (name) {
                case 'select':
                    setTool('select');
                    primary.current?.clearMeasure();
                    break;
                case 'move':
                case 'rotate':
                case 'pan':
                case 'orbit':
                case 'zoom':
                    go('model');
                    setTool(name);
                    break;
                case 'transform':
                    if (!selection.length)
                        throw Error('Select objects before entering a transformation.');
                    setDialog('transform');
                    break;
                case 'geometry-editing': {
                    const surfaces=selected.filter(e=>e.kind==='surface');
                    if(!surfaces.length)throw Error('Select a surface before changing geometry protection.');
                    const protect=!surfaces.some(geometryProtected);
                    doc.patch(surfaces.map(e=>e.id),{geometryProtected:protect},protect?'Protect surface geometry':'Allow surface geometry edits');
                    break;
                }
                case 'copy':
                    if (!selection.length)
                        throw Error('Select one or more objects to copy.');
                    doc.duplicate(selection);
                    notify('Copied ' + selection.length + ' objects · offset 0.50 m on X');
                    break;
                case 'array':
                    go('model');
                    setDialog('array');
                    break;
                case 'measure':
                    go('model');
                    setTool('measure');
                    primary.current?.clearMeasure();
                    notify('Pick two points in the model to measure the distance.');
                    break;
                case 'material':
                    panels.show('materials');
                    break;
                case 'hide':
                    if (selection.length)
                        doc.commit('Hide selected objects', p => p.entities.forEach(e => { if (selection.includes(e.id))
                            e.visible = false; }), []);
                    else
                        throw Error('Select objects to hide.');
                    break;
                case 'isolate':
                    if (selection.length)
                        doc.isolate(selection);
                    else
                        throw Error('Select objects to isolate.');
                    break;
                case 'show-all':
                    doc.showAll();
                    break;
                case 'fit':
                    primary.current?.fit();
                    secondary.current?.fit();
                    break;
                case 'fit-selection':
                    if (selection.length) {
                        primary.current?.fit(selection);
                        secondary.current?.fit(selection);
                    }
                    else
                        throw Error('Select objects to zoom to.');
                    break;
                case 'undo':
                    doc.undo();
                    break;
                case 'redo':
                    doc.redo();
                    break;
                case 'delete':
                    if (selection.length)
                        doc.delete(selection);
                    break;
                case 'similar': {
                    const e = selected[0];
                    if (!e)
                        throw Error('Select an object first.');
                    doc.select(project.entities.filter(x => x.kind === e.kind && (e.kind !== 'surface' || x.material === e.material)).map(x => x.id));
                    break;
                }
                case 'store-set':
                    if (!selection.length)
                        throw Error('Select objects before storing a set.');
                    setDialog('selection-set');
                    break;
                case 'checks':
                    setDialog('checks');
                    break;
                case 'help':
                    setDialog('help');
                    break;
                case 'viewport-panel':
                    panels.float('viewport');
                    break;
                case 'probe-panel':
                    panels.float('probe');
                    break;
                case 'job-panel':
                    panels.float('job');
                    break;
                case 'source':
                case 'new-source':
                case 'source-line':
                case 'import-sources':
                    go('model');panels.show('sources');setSourceRequest(old=>({serial:old.serial+1,mode:name==='new-source'?'new':name==='source-line'?'line':name==='import-sources'?'import':'inspect',id:selected.find(e=>e.kind==='source')?.id}));break;
                case 'native-project':lifecycle.perform(()=>{history.replaceState(null,'',location.pathname+'?native=1');setNativeMode(true)});break;
                case 'saved-reflection-example':lifecycle.perform(async()=>{await lifecycle.activate(await savedReflectionStudy());action('inspect-saved-reflections')});break;
                case 'inspect-saved-reflections':{const r=doc.getSnapshot().study.runs.find(r=>r.reflections);if(r){setQuery(q=>queryForRun(r,{...q,runId:r.id,domain:'points',view:'echogram',receiverId:r.samples[0]?.id||''}));panels.set('probe',{open:false});panels.set('result-details',{open:false});setResultsMode('single');go('results')}break;}
                case 'industrial-example':lifecycle.perform(async()=>{await lifecycle.activate(industrialStudy());go('model')});break;
                case 'mapping-exclusions':setDialog('mapping-exclusions');break;
                case 'chart-tools':{const r=runs.find(r=>r.id===query.runId);if(workspace==='results'&&r?.reflections){setQuery(q=>queryForRun(r,{...q,domain:'points',view:'echogram'}));setResultsMode('single');go('results');requestAnimationFrame(()=>document.querySelector('.reflection-toolbar')?.scrollIntoView({block:'nearest'}));}else setDialog('chart-tools');break;}
                case 'libraries':case 'geometry-tools':case 'meshing':case 'signals':case 'named-views':case 'result-catalog':case 'reference-data':case 'parameter-studies':case 'extensions':case 'preferences':setDialog(name);break;
                case 'faces-both':setFaceSide('both');break;case 'faces-front':setFaceSide('front');break;case 'faces-back':setFaceSide('back');break;
                case 'groups':case 'receiver-properties':case 'scene-binding':case 'mapping-from-surfaces':go('model');setDialog(name);break;
                case 'normal-visibility':setShowNormals(v=>!v);break;
                case 'aim-visibility':setShowAim(v=>!v);break;
                case 'reverse-normals':go('model');setDialog('normals');break;
                case 'point-receiver':
                    go('model');setDialog('point-receiver');break;
                case 'fitting-zone':go('model');if(selected.some(e=>e.kind==='volume'))doc.select([]);setDialog('fitting-zone');break;
                case 'edit-fitting-zone':setDialog('fitting-zone');break;
                case 'plan-receiver':
                    go('model');setDialog('plan-receiver');break;
                case 'room':
                    go('model'); panels.show('room');
                    break;
                case 'project-panel':
                    panels.show(workspace==='calculate'?'calculation-project':workspace==='results'?'run-history':'project');if(workspace==='results')setResultsDetailsOverlayOpen(false);if(workspace==='calculate'&&matchMedia('(max-width:1000px)').matches)setCalculationOverlayOpen(false);setObjectsOpen(true);
                    break;
                case 'reset-panels':
                    panels.reset();
                    break;
                case 'properties':
                    if(workspace==='calculate'){panels.show('calculation');setCalculationOverlayOpen(true);if(matchMedia('(max-width:1000px)').matches)panels.set('calculation-project',{open:false});}else if(workspace==='results'){panels.show('result-details');setResultsDetailsOverlayOpen(true);if(matchMedia('(max-width:1000px)').matches)panels.set('run-history',{open:false});}else{panels.show('properties');setPropertiesOpen(true);}
                    break;
                case 'table':
                    setPrefs(p => ({ ...p, tableVisible: !p.tableVisible }));
                    break;
                case 'dock-left':
                    if(workspace==='calculate'){panels.dock('calculation');setPrefs(p=>({...p,calculationDock:'left'}));}else if(workspace==='results'){panels.dock('result-details');setPrefs(p=>({...p,resultsDock:'left'}));}else{panels.dock('properties');setPrefs(p=>({...p,dock:'left',pinned:true}));}
                    break;
                case 'dock-right':
                    if(workspace==='calculate'){panels.dock('calculation');setPrefs(p=>({...p,calculationDock:'right'}));}else if(workspace==='results'){panels.dock('result-details');setPrefs(p=>({...p,resultsDock:'right'}));}else{panels.dock('properties');setPrefs(p=>({...p,dock:'right',pinned:true}));}
                    break;
                case 'grid':
                    setPrefs(p => ({ ...p, grid: !p.grid }));
                    break;
                case 'snap':
                    setPrefs(p => ({ ...p, snap: !p.snap }));
                    break;
                case 'save':
                    lifecycle.perform(()=>lifecycle.saveFile());break;
                case 'save-as':lifecycle.perform(()=>lifecycle.setManager('save-as'));break;
                case 'new-project':lifecycle.perform(()=>lifecycle.setManager('new'));break;
                case 'projects':lifecycle.perform(()=>lifecycle.setManager('recent'));break;
                case 'scenarios':lifecycle.perform(()=>lifecycle.setManager('scenarios'));break;
                case 'recovery':lifecycle.perform(()=>lifecycle.setManager('recovery'));break;
                case 'geometry-references':lifecycle.setManager('references');break;
                case 'original-imports':lifecycle.setManager('assets');break;
                case 'examples':lifecycle.perform(()=>lifecycle.setManager('examples'));break;
                case 'calculation-recovery-example':lifecycle.perform(async()=>{await lifecycle.activate(calculationRecoveryStudy());go('calculate');setActivityOpen(true);panels.show('job')});break;
                case 'advanced-coherent':case 'advanced-decay':case 'advanced-sti':case 'advanced-paths':case 'advanced-directional':case 'advanced-wave':lifecycle.perform(async()=>{await lifecycle.activate(advancedStudy(name.replace('advanced-','') as AdvancedKind));go('calculate')});break;
                case 'import-geometry':case 'update-geometry':
                    lifecycle.perform(()=>{go('model');setCadMode(name==='import-geometry'?'import':'update')});break;
                case 'model':go('model');break;
                case 'calculate':go('calculate');break;
                case 'select-roof-demo':go('model');doc.select(project.sets.find(s=>s.id==='ceiling-treatment')?.ids||[]);panels.show('properties');setTimeout(()=>primary.current?.fit(doc.getSnapshot().selection),80);break;
                case 'create-room':go('model');setDialog('room-primitive');break;
                case 'open':lifecycle.open();break;
                case 'two-shoebox':
                    lifecycle.perform(()=>lifecycle.activate(createStudy(blankProjectFromBoxes())));break;
                case 'ease-materials':
                    notify('Applied EASE front/rear assignments to '+doc.applyEaseMaterials()+' surfaces. Undo restores previous assignments.');go('model');panels.show('room');break;
                case 'baseline':lifecycle.perform(()=>lifecycle.activate(exampleStudy()));break;
                case 'treatment': {
                    const p = initialProject();
                    p.scenario = 'Ceiling treatment';
                    p.entities.filter(e => p.sets.find(s => s.id === 'ceiling-treatment')?.ids.includes(e.id)).forEach(e => e.material = 'panel');
                    lifecycle.perform(()=>lifecycle.activate(exampleStudy(p,false)));
                    break;
                }
                case 'screenshot': {
                    const canvas=primary.current?.renderer.domElement;
                    if(canvas){
                        primary.current!.renderer.render(primary.current!.scene,primary.current!.camera);
                        const out=document.createElement('canvas');out.width=canvas.width;out.height=canvas.height;
                        const ctx=out.getContext('2d')!;ctx.drawImage(canvas,0,0);
                        if(section.enabled){ctx.font='14px sans-serif';const text='Section view · '+sectionEquation(section);ctx.fillStyle='#ffffffee';ctx.fillRect(10,10,ctx.measureText(text).width+20,30);ctx.fillStyle='#24445f';ctx.fillText(text,20,30);}
                        const a=document.createElement('a');a.href=out.toDataURL('image/png');a.download=section.enabled?'isimpa-section-view.png':'isimpa-prototype-model.png';a.click();
                    }
                    break;
                }
                case 'repeat':
                    action(lastAction.current);
                    break;
            }
        });
    };
    const actionsRef = useRef({ action, go, workspace, tool });
    actionsRef.current = { action, go, workspace, tool };
    useEffect(()=>{lifecycle.registerAction(action);lifecycle.registerNavigationGuard(()=>{if(jobsRef.current.some(activeCalculation))throw Error('Cancel active or queued calculations before opening another project. Their captured inputs and logs stay in this project.');});});
    useDraftRegistration('geometry-review',!!snapshot.pendingImpact,{label:'Enclosure change awaiting review',discard:()=>doc.cancelGeometryChange(),edit:()=>{lifecycle.setManager(null);go('model')}});
    const previousStudy=useRef(study.id);
    useEffect(()=>{if(previousStudy.current!==study.id){previousStudy.current=study.id;setDialog(null);setResultsMode('single');setLastRunId('');setActivityOpen(false);setCadMode(null);setTool('select');setView('iso');setSourceRequest(old=>({serial:old.serial+1,mode:'inspect'}));setQuery(q=>runs[0]?queryForRun(runs[0],q,true):{...q,runId:'',receiverId:''});setLeftId(runs[0]?.id||'');setRightId(runs[1]?.id||runs[0]?.id||'');setTimeout(()=>primary.current?.fit(),120);}},[study.id]);
    useEffect(()=>{if(workspace!=='results'||resultsMode!=='single')return;const active=runs.find(r=>r.id===query.runId);if(active&&!active.advancedPreview){const next=queryForRun(active,query);if(JSON.stringify(next)!==JSON.stringify(query))setQuery(next)}},[workspace,resultsMode,runs,query]);
    useEffect(()=>{if(runs.length){if(!runs.some(run=>run.id===query.runId))setQuery(q=>queryForRun(runs[0],q,true));if(!leftId)setLeftId(runs[0].id);if(!rightId||rightId===leftId&&runs.length===2)setRightId(runs[1]?.id||runs[0].id);}},[runs]);

    useEffect(() => {
        const key = (event: KeyboardEvent) => {
            if(nativeModeRef.current)return;
            const target = ((event as KeyboardEvent & { panelTarget?: HTMLElement }).panelTarget || event.target) as HTMLElement;
            if((event.ctrlKey||event.metaKey)&&['s','o','n'].includes(event.key.toLowerCase())){
                if(target.closest?.('dialog')){event.preventDefault();return;}
                event.preventDefault();target.blur?.();const command=event.key.toLowerCase();setTimeout(()=>actionsRef.current.action(command==='s'?event.shiftKey?'save-as':'save':command==='o'?'open':'new-project'),0);return;
            }
            if (target.closest?.('input,textarea,select,[contenteditable=true],dialog'))
                return;
            const current = actionsRef.current;
            if (event.key === 'Escape') {
                event.preventDefault();
                setContext(null);
                setDialog(null);
                setPropertiesOpen(false);
                current.action('select');
                setCalculationOverlayOpen(false);setResultsDetailsOverlayOpen(false);
                if(current.workspace==='model')doc.select([]);
                return;
            }
            if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'z') {
                event.preventDefault();
                current.action(event.shiftKey ? 'redo' : 'undo');
                return;
            }
            if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'y') {
                event.preventDefault();
                current.action('redo');
                return;
            }
            if (event.key === '/') {
                event.preventDefault();
                (document.getElementById('object-search') as HTMLInputElement)?.focus();
                return;
            }
            if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
                event.preventDefault();
                if(current.workspace==='calculate')(document.querySelector('[aria-label="Find calculation objects"]') as HTMLInputElement)?.focus();else commandRef.current?.focus();
                return;
            }
            if ((event.key === 'Enter' || event.key === ' ') && target.closest?.('button,a,[role=button]')) return;
        if (current.workspace !== 'model' || event.ctrlKey || event.metaKey || event.altKey)
                return;
            const map: Record<string, string> = { m: 'move', r: 'rotate', c: 'copy', a: 'array', v: 'select', h: 'pan', o: 'orbit', z: 'zoom', f: 'fit-selection', Delete: 'delete', Backspace: 'delete', Enter: 'repeat', F3: 'snap', F7: 'grid' };
            const command = map[event.key] || map[event.key.toLowerCase()];
            if (command) {
                event.preventDefault();
                current.action(command);
            }
        };
        window.addEventListener('keydown', key);
        return () => window.removeEventListener('keydown', key);
    }, []);
    useEffect(() => { const close = (event: PointerEvent) => { if (!(event.target as HTMLElement).closest('.context-menu,.menu-button,.command-menu-trigger'))
        setContext(null); }; const owner=context?.ownerDocument?.defaultView;window.addEventListener('pointerdown',close);if(owner&&owner!==window)owner.addEventListener('pointerdown',close);return()=>{window.removeEventListener('pointerdown',close);owner?.removeEventListener('pointerdown',close)}; }, [context?.ownerDocument]);
    const onTransform = (values: {
        id: string;
        position: Vec3;
        rotation: Vec3;
    }[]) => runSafe(() => doc.commit((tool === 'rotate' ? 'Rotate' : 'Move') + ' ' + values.length + ' objects', p => values.forEach(value => { const e = p.entities.find(e => e.id === value.id)!; if (e.locked)
        throw Error('Selection contains a locked object.'); e.position = value.position; e.rotation = value.rotation; })));
    const onContext = (x: number, y: number, id: string | null, hits: string[], owner?: Document) => {
        const current=doc.getSnapshot().selection;
        if(id&&!hits.some(hit=>current.includes(hit)))doc.select([id]);
        setContext({x,y,hits,ownerDocument:owner});
    };
    const onHover = (id: string | null, point: Vec3 | null) => setHover(old => old.id === id && JSON.stringify(old.point) === JSON.stringify(point) ? old : { id, point });
    const inspectRun=(id:string)=>{const run=doc.getSnapshot().study.runs.find(r=>r.id===id);if(!run){notify('This result is unavailable.',true);return;}if(doc.getSnapshot().study.runPresentation?.[id]?.archived)doc.updateStudyRecords({runPresentation:{...doc.getSnapshot().study.runPresentation,[id]:{...doc.getSnapshot().study.runPresentation?.[id],archived:false}}});setLastRunId(id);setQuery(q=>queryForRun(run,q,true));setActivityOpen(false);panels.set('job',{open:false});setResultsMode('single');go('results');};
    const showActivity=()=>{setActivityOpen(true);panels.show('job');};
    const enqueue=(input:Project,demoCase:DemoCase='success',retryOf?:string)=>{
        const problems=[...requestProblems(input),...issues(input).filter(i=>i.level==='error').map(i=>i.text)];if(problems.length){notify(problems[0],true);return;}
        if(jobsRef.current.length>=100){notify('Archive/export and remove old calculation records before adding more than 100.',true);return;}
        const captured=captureProjectInputs(input);captured.projectId=doc.getSnapshot().study.id;
        const existing=[...doc.getSnapshot().study.runs,...jobsRef.current].map(r=>Number(r.name.match(/^Run\s+(\d+)/)?.[1]||0));const name='Run '+String(Math.max(0,...existing)+1).padStart(2,'0');
        commitJobs([...jobsRef.current,createCalculation(captured,name,demoCase,retryOf)]);showActivity();
    };
    const captureDesign=()=>runSafe(()=>{const run=captureAdvanced(doc.getSnapshot().project);doc.addRun(run);inspectRun(run.id);});
    const onRun=()=>project.designInputs?captureDesign():enqueue(doc.getSnapshot().project);
    const onCancel=(id?:string)=>{const next=jobsRef.current.map(j=>(id?j.id===id:activeCalculation(j))?stopCalculation(j,'cancelled'):j);commitJobs(next);notify('Calculation stopped. Captured inputs and logs retained.');};
    const retryJob=(id:string,inputs:'captured'|'current')=>{const record=jobsRef.current.find(j=>j.id===id);if(record)enqueue(inputs==='captured'?record.project:doc.getSnapshot().project,'success',id);};
    useEffect(()=>{
        timer.current=setInterval(()=>{
            if(jobOwner.current!==doc.getSnapshot().study.id)return;
            const records=jobsRef.current;let index=records.findIndex(j=>activeCalculation(j)&&j.status!=='queued');if(index<0)index=records.findIndex(j=>j.status==='queued');if(index<0)return;
            const previous=records[index];let nextJob=tickCalculation(previous);const next=records.map((j,i)=>i===index?nextJob:j);
            if(nextJob.status==='complete'){
                try{const result=syntheticRun(nextJob.project,nextJob.name);nextJob={...nextJob,resultId:result.id};next[index]=nextJob;doc.adoptCalculationRun(result,next);jobsRef.current=next;setJobs(next);setLastRunId(result.id);notify('Demo complete · synthetic results ready.');}
                catch(error){next[index]={...nextJob,status:'failed',progress:94,resultId:undefined,failure:{message:errorText(error),action:'Inspect the output log and retry after correcting the request.'},logs:[...nextJob.logs,{at:new Date().toISOString(),level:'error',stage:'failed',message:errorText(error)}]};commitJobs(next);}
            }else commitJobs(next,previous.status!==nextJob.status||previous.logs.length!==nextJob.logs.length);
        },250);return()=>{if(timer.current)clearInterval(timer.current);timer.current=null;};
    },[]);
    const inspectLastRun=()=>{if(lastRunId)inspectRun(lastRunId);};
    const exportResults = () => { if(!runs.length){notify('Capture a run before exporting results.',true);return;}const run = runs.find(r => r.id === (comparing ? leftId : query.runId)) || runs[0], other = runs.find(r => r.id === rightId) || runs[1]; 
        if(!comparing&&run.reflections){window.dispatchEvent(new CustomEvent('isimpa-export-reflections',{detail:'values'}));return;}
        if(!comparing&&showingEchogram(run,query)){const sample=run.samples.find(sample=>sample.id===query.receiverId);if(!sample){notify('Select a point receiver before exporting its echogram.',true);return;}const rows=syntheticEnergyResponse(run,sample,query.band),header=[['I-Simpa prototype — SYNTHETIC DATA, not acoustic simulation output'],['Quantity: relative energy echogram; band: '+resultFrequencyLabel(query)],['Receiver: '+sample.name+'; XYZ (m): '+sample.position.join(', ')],['Captured response duration: '+responseDuration(run)+' s; normalization: peak energy = 1 / 0 dB'],['Calculation approach: '+(run.calculationPlan?.find(group=>group.outputs.includes('echogram'))?.label||'Legacy synthetic response')],['Time (s)','Energy / peak','Displayed level relative to peak (dB; floor -80)']];const csv=[...header,...rows.map(row=>[row.time,row.energy,row.levelDb])].map(row=>row.map(value=>'"'+String(value).replaceAll('"','""')+'"').join(',')).join('\r\n');download('isimpa-synthetic-echogram.csv',csv,'text/csv');notify('Selected synthetic echogram exported as CSV.');return;}
        if(!resultSupportsMetric(run,query.metric,query.band)){notify('This run has no selected scalar dataset to export.',true);return;}
        const comparisonProblem=comparing?queryBands(query).map(b=>scalarComparisonProblem(run,other,query.metric,b)).find(Boolean)||null:null;
        const header=[
            'I-Simpa prototype 02 — SYNTHETIC DATA, not acoustic simulation output',
            `Quantity: ${metricLabel(query.metric)}; band: ${resultFrequencyLabel(query)}; units: ${metricUnit(query.metric)}`,
            `Selected nominal Hz: ${queryBands(query).join("; ")}; ${query.frequencySelection?"energy sum":"single band"}`,
            `Reference run: ${run.name}; scenario: ${run.scenario}; ID: ${run.id}`,
            `Calculation approach: ${run.calculationPlan?.find(group=>group.outputs.includes(query.metric))?.label||'Legacy demo'}`,
            `Receiver domain: ${query.domain==='mapping'?'mapping surfaces':'point receivers'}; groups: ${query.domain==='mapping'&&query.mappingGroups!==undefined?JSON.stringify(query.mappingGroups):query.area||'all'}; surface: ${query.mappingId||'all'}`,
        ];
        if(comparing)header.push(
            `Alternative run: ${other.name}; scenario: ${other.scenario}; ID: ${other.id}`,
            `Alternative approach: ${other.calculationPlan?.find(group=>group.outputs.includes(query.metric))?.label||'Legacy demo'}`,
            'Difference: alternative minus reference; compatible captured samples only; no resampling',
            'Comparison status: '+(comparisonProblem||'Dataset definitions compatible within the synthetic preview scope'),
        );
        const rows:(string|number)[][]=comparing?
            [['Receiver','Receiver ID','Mapping surface ID','X (m)','Y (m)','Z (m)','Reference','Alternative','Difference','Comparison status'],
             ...filteredSamples(run,query).map(a=>{
                const b=resultSamples(other,query).find(sample=>sample.id===a.id),reason=comparisonProblem||receiverComparisonProblem(a,b);
                return [a.name,a.id,a.mappingId||'',...a.position,resultValue(a,query),b&&resultSupportsMetric(other,query.metric,query.band)?resultValue(b,query):'Unavailable',!reason?resultValue(b!,query)-resultValue(a,query):'Unavailable',reason||'Matched'];
             })]:
            [['Receiver','Receiver ID','Mapping surface ID','X (m)','Y (m)','Z (m)','Cell area (m²)','Value'],
             ...filteredSamples(run,query).map(sample=>[sample.name,sample.id,sample.mappingId||'',...sample.position,sample.cellArea??'',resultValue(sample,query)])];
        const csv=[...header.map(value=>[value]),...rows].map(row=>row.map(value=>String.fromCharCode(34)+String(value).replaceAll(String.fromCharCode(34),String.fromCharCode(34,34))+String.fromCharCode(34)).join(',')).join('\r\n');
        download('isimpa-synthetic-'+(comparing?'comparison':'results')+'.csv',csv,'text/csv');notify('Synthetic values exported as CSV.');
    };
    const exportFigure=()=>runSafe(()=>{
        if(!runs.length)throw Error('Capture a run before exporting a figure.');
        if(!comparing&&runs.find(r=>r.id===query.runId)?.reflections){window.dispatchEvent(new CustomEvent('isimpa-export-reflections',{detail:'svg'}));return;}
        if(comparing&&comparisonDisplay==='difference'){
            const reason=scalarComparisonProblem(runs.find(run=>run.id===leftId)||runs[0],runs.find(run=>run.id===rightId)||runs[1],query.metric,query.band);
            if(reason)throw Error('Difference unavailable: '+reason);
        }
        const rendered=document.querySelector<HTMLCanvasElement>('.result-map-3d canvas');
        if(!comparing&&rendered&&rendered.clientWidth>0&&rendered.clientHeight>0){
            const scale=rendered.width/rendered.clientWidth,header=60*scale,footer=70*scale,figure=document.createElement('canvas');figure.width=rendered.width;figure.height=rendered.height+header+footer;
            const context=figure.getContext('2d')!;context.fillStyle='#fff';context.fillRect(0,0,figure.width,figure.height);context.drawImage(rendered,0,header);
            context.fillStyle='#19384e';context.font=`600 ${18*scale}px sans-serif`;context.fillText(metricLabel(query.metric)+' · '+resultFrequencyLabel(query)+' · 3D mapping',20*scale,26*scale);
            const run=runs.find(candidate=>candidate.id===query.runId)||runs[0];context.font=`${12*scale}px sans-serif`;context.fillText(run.name+' · '+run.scenario+' · SYNTHETIC DEMO',20*scale,47*scale);
            const y=figure.height-footer;context.fillText('Captured cells clipped to each receiver polygon',20*scale,y+28*scale);context.fillText('Synthetic preview · '+filteredSamples(run,query).length+' calculated cells',20*scale,y+49*scale);
            const x=figure.width-200*scale,gradient=context.createLinearGradient(x,0,x+170*scale,0);for(const t of [0,.5,1])gradient.addColorStop(t,resultColor(query.min+t*(query.max-query.min),query.min,query.max));context.fillStyle=gradient;context.fillRect(x,y+17*scale,170*scale,10*scale);context.fillStyle='#19384e';context.fillText(query.min+' '+metricUnit(query.metric),x,y+47*scale);context.fillText(query.max+' '+metricUnit(query.metric),x+125*scale,y+47*scale);
            const link=document.createElement('a');link.download='result-3d-figure.png';link.href=figure.toDataURL('image/png');link.click();notify('3D figure exported as PNG.');return;
        }

        const response=!comparing&&showingEchogram(runs.find(run=>run.id===query.runId)||runs[0],query);
        const maps=Array.from(document.querySelectorAll(comparing?'.comparison-maps .heatmap>svg':response?'.primary-response .echogram>svg':'.result-canvas .heatmap>svg')) as SVGSVGElement[];
        if(!maps.length)throw Error('Open a captured result before exporting a figure.');
        const overlay=comparing&&!!document.querySelector('.comparison-maps.overlay');
        const ns='http://www.w3.org/2000/svg',figure=document.createElementNS(ns,'svg');figure.setAttribute('xmlns',ns);figure.setAttribute('viewBox','0 0 '+(700*(overlay?1:maps.length))+' 700');
        const title=document.createElementNS(ns,'text');title.setAttribute('x','20');title.setAttribute('y','25');title.setAttribute('font-size','16');title.textContent=(comparing&&comparisonDisplay==='difference'?'Difference · alternative minus reference':comparing?'Comparison':'Result')+' · '+(response?'Energy echogram':metricLabel(query.metric))+' · '+resultFrequencyLabel(query)+' · SYNTHETIC DEMO';figure.appendChild(title);
        maps.forEach((map,i)=>{const copy=map.cloneNode(true) as SVGSVGElement;const originals=[map,...Array.from(map.querySelectorAll('*'))],copies=[copy,...Array.from(copy.querySelectorAll('*'))];copies.forEach((element,j)=>{const style=getComputedStyle(originals[j]);for(const key of ['fill','stroke','stroke-width','font-size','font-family','opacity'])element.setAttribute(key,style.getPropertyValue(key));});copy.setAttribute('x',String(overlay?0:i*700));if(overlay&&i===1)copy.setAttribute('opacity','0.5');copy.setAttribute('y','45');copy.setAttribute('width','700');copy.setAttribute('height','520');figure.appendChild(copy);});
        if(!response){const defs=document.createElementNS(ns,'defs'),gradient=document.createElementNS(ns,'linearGradient');gradient.id='export-legend';for(const t of [0,.5,1]){const stop=document.createElementNS(ns,'stop');stop.setAttribute('offset',String(t));stop.setAttribute('stop-color',resultColor(visibleQuery.min+t*(visibleQuery.max-visibleQuery.min),visibleQuery.min,visibleQuery.max));gradient.appendChild(stop)}defs.appendChild(gradient);figure.appendChild(defs);const rect=document.createElementNS(ns,'rect');rect.setAttribute('x','20');rect.setAttribute('y','585');rect.setAttribute('width','180');rect.setAttribute('height','10');rect.setAttribute('fill','url(#export-legend)');figure.appendChild(rect);const limits=document.createElementNS(ns,'text');limits.setAttribute('x','20');limits.setAttribute('y','615');limits.setAttribute('font-size','13');limits.textContent=visibleQuery.min+' to '+visibleQuery.max+' '+metricUnit(query.metric);figure.appendChild(limits);}
        const context=document.createElementNS(ns,'text');context.setAttribute('x','20');context.setAttribute('y','655');context.setAttribute('font-size','12');context.textContent=Array.from(document.querySelectorAll('.view-caption')).map(e=>e.textContent).join(' | ');figure.appendChild(context);
        download('result-figure.svg',new XMLSerializer().serializeToString(figure),'image/svg+xml');
    });
    const dockSide=workspace==='calculate'?prefs.calculationDock:workspace==='results'?prefs.resultsDock:prefs.dock;
    const resizeDock = (side: 'left' | 'right', event: React.PointerEvent) => {
        const key=workspace==='calculate'?(side===dockSide?'calculationWidth':'calculationProjectWidth'):workspace==='results'?(side===dockSide?'resultsWidth':'resultsCatalogWidth'):(side===dockSide?'propsWidth':'treeWidth');
        if(key==='propsWidth'&&!prefs.pinned)return;
        const x=event.clientX,start=prefs[key];event.currentTarget.setPointerCapture(event.pointerId);
        const move=(e:PointerEvent)=>setPrefs(p=>({...p,[key]:Math.max(workspace==='model'?195:280,Math.min(workspace==='model'?420:460,start+(e.clientX-x)*(side==='left'?1:-1)))}));
        const up=()=>{window.removeEventListener('pointermove',move);window.removeEventListener('pointerup',up)};
        window.addEventListener('pointermove',move);window.addEventListener('pointerup',up);
    };
    const openMenu = (name: string, event: React.MouseEvent) => { const r = (event.currentTarget as HTMLElement).getBoundingClientRect(); setContext(context?.menu === name ? null : { x: r.left, y: r.bottom + 5, hits: [], menu: name }); };
    const parseCommand = () => { const text = command.trim().toLowerCase(); setCommand(''); commandRef.current?.blur(); const aliases: Record<string, string> = { m: 'move', move: 'move', r: 'rotate', rotate: 'rotate', co: 'copy', copy: 'copy', a: 'array', array: 'array', v: 'select', select: 'select', dist: 'measure', measure: 'measure', 'zoom extents': 'fit', ze: 'fit', 'zoom selection': 'fit-selection', zs: 'fit-selection', hide: 'hide', isolate: 'isolate', showall: 'show-all', properties: 'properties', material: 'material', check: 'checks', undo: 'undo', redo: 'redo', grid: 'grid', snap: 'snap', pan: 'pan', orbit: 'orbit', zoom: 'zoom' }; if (aliases[text])
        action(aliases[text]);
    else if (text)
        notify('Unknown command. Try MOVE, ROTATE, ARRAY, DIST or ZOOM EXTENTS.', true); };
    const toolbarItem = (name: string, label: string, icon: IconName, shortcut?: string) => <Button disabled={['move','rotate','copy'].includes(name) && selected.some(e=>geometryProtected(e)||e.locked||!!e.binding)} key={name} icon={icon} title={label + (shortcut ? ' (' + shortcut + ')' : '')} active={tool === name} onClick={() => action(name)}>{label}</Button>;
    const contextItems=workbenchMenu(context?.menu,workspace,{undoLabel:snapshot.undoLabel||'',redoLabel:snapshot.redoLabel||'',tableVisible:prefs.tableVisible,savedPaths:!!runs.find(r=>r.id===query.runId)?.reflections});
    if(!context?.menu&&selected.some(e=>e.kind==='source'))contextItems.splice(1,0,['source','Edit source data…','source']);
    if(!context?.menu&&selected.some(e=>e.kind==='surface'))contextItems.splice(1,0,['geometry-editing',selected.some(geometryProtected)?'Enable geometry edits':'Protect geometry',selected.some(geometryProtected)?'unlock':'lock']);
    useEffect(() => { if (import.meta.env.DEV)
        (window as unknown as {
            __lab: unknown;
        }).__lab = { lifecycle,study,jobs,store: doc, scene: primary.current, secondScene: secondary.current, workspace, tool, query, runs, action, go, setQuery, visibleQuery, comparisonDisplay }; });
    const treeState=workspace==='calculate'?panels.layout['calculation-project']:workspace==='results'?panels.layout['run-history']:panels.layout.project;
    const detailsState=workspace==='calculate'?panels.layout.calculation:workspace==='results'?panels.layout['result-details']:panels.layout[panels.right];
    const treeWidth=workspace==='calculate'?prefs.calculationProjectWidth:workspace==='results'?prefs.resultsCatalogWidth:prefs.treeWidth;
    const detailsWidth=workspace==='calculate'?prefs.calculationWidth:workspace==='results'?prefs.resultsWidth:prefs.propsWidth;
    const gridStyle={'--tree-width':(treeState.open&&treeState.mode==='docked'?treeWidth:0)+'px','--props-width':(detailsState.open&&detailsState.mode==='docked'&&(workspace!=='results'||resultsMode!=='response'&&!runs.find(r=>r.id===query.runId)?.advancedPreview)?detailsWidth:0)+'px'} as React.CSSProperties;
    const toolPrompt = tool === 'pick-point' ? pickLabel+' · click the XY plane at Z = '+pickZ+' m · Esc cancels' : tool === 'pan' ? 'PAN · scroll with two fingers, or drag · Space + drag also pans' : tool === 'orbit' ? 'ORBIT · drag to orbit · Right-drag or Option / Alt-drag works from any tool' : tool === 'zoom' ? 'ZOOM · drag up / down, pinch, or use + / −' : tool === 'select' ? 'Select objects · click replaces · ⌘/Ctrl-click toggles · Shift removes · frame: left-to-right Window / right-to-left Crossing' : tool === 'move' ? 'MOVE · drag a handle or choose Numerical input · select objects first if needed' : tool === 'rotate' ? 'ROTATE · drag a ring or choose Numerical input · angles in degrees' : measurement === null ? 'MEASURE · pick two points on the model' : 'MEASURE · distance ' + measurement.toFixed(3) + ' m · pick again to measure another distance';
    if(nativeMode)return <NativeWorkbench onExit={()=>{history.replaceState(null,'',location.pathname+'#model');setNativeMode(false)}}/>;
    return <div className={`workbench workspace-${workspace} properties-${dockSide} properties-pinned ${calculationOverlayOpen?'calculation-details-open':''} ${resultsDetailsOverlayOpen?'result-details-open':''} ${propertiesOpen ? 'properties-open' : ''} ${objectsOpen ? 'objects-open' : ''}`} style={gridStyle}>
 <header className="app-header"><a className="brand" href="#model" onClick={() => go('model')}><span><Icon name="box" size={28}/></span>I-Simpa<span className="version">1.4</span></a><div className="main-menu">{['File','Edit',...(workspace==='model'?['Create']:[]),'View','Tools','Help'].map(name => <button className="menu-button" aria-haspopup="menu" aria-expanded={context?.menu===name} key={name} onClick={e => openMenu(name, e)}>{name}</button>)}</div><div className="document-title"><button className="project-title-button" title="Open project manager" onClick={()=>action('projects')}>{study.name}</button><span>/</span><select className="editing-scenario-select" aria-label="Editing scenario" value={study.activeScenarioId} onChange={event=>lifecycle.perform(()=>doc.activateScenario(event.target.value))}>{study.scenarios.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select><span className={"project-storage-status "+lifecycle.status} title={lifecycle.error||'Local recovery is stored in this browser; Save project file creates a portable copy.'}><Icon name={lifecycle.status==='session'?'warning':'check'} size={12}/>{lifecycle.status==='saved'?'Saved in this browser':lifecycle.status==='saving'?'Saving…':'Session only'}</span></div><div className="header-right">{snapshot.recoveryNotice&&<Button icon="warning" className="recovery-status" onClick={()=>setDialog('recovery')}>Local recovery issue</Button>}<span className="dummy-badge">{workspace==='results'&&runs.find(r=>r.id===query.runId)?.reflections?'Imported paths':'Demo solver'}</span></div></header>
 <nav className="workspace-bar" aria-label="Workspaces"><div className="workspace-tabs">{(['model', 'calculate', 'results'] as Workspace[]).map((name, i) => <button key={name} data-workspace={name} className={workspace === name ? 'active' : ''} aria-current={workspace === name ? 'page' : undefined} onClick={() => go(name)}><Icon name={(['box', 'play', 'chart'] as IconName[])[i]}/>{name[0].toUpperCase() + name.slice(1)}</button>)}</div>{workspace==='results'&&<div className="workspace-context"><Icon name="lock" size={13}/>{'Captured: '+(runs.find(r=>r.id===((comparing||resultsMode==='response')?leftId:query.runId))?.scenario||'Unknown')+' / '+(runs.find(r=>r.id===((comparing||resultsMode==='response')?leftId:query.runId))?.name||'Unknown')}{(comparing||resultsMode==='response')&&' ↔ '+(runs.find(r=>r.id===rightId)?.scenario||'Unknown')+' / '+(runs.find(r=>r.id===rightId)?.name||'Unknown')}</div>}<Button icon="play" title="Calculation activity" onClick={()=>{setActivityOpen(true);panels.show('job');}}>Calculations{busy?' · '+jobs.filter(activeCalculation).length+' active':job?' · '+job.status:''}</Button>{workspace==='model'&&<div className="navigation-profile"><Icon name="select" size={14}/><span>Trackpad controls</span><Button icon="info" title="Navigation and selection controls" onClick={() => action('help')}/></div>}</nav>

 <div className="command-ribbon">{workspace==='results'?<ResultsRibbon mode={resultsMode} onMode={mode=>{if(mode==='compare')setLeftId(query.runId);setResultsMode(mode)}} canCompareValues={runs.filter(r=>!r.advancedPreview&&availableResultMetrics(r).length>0).length>=2&&!!runs.length&&!runs.find(r=>r.id===query.runId)?.advancedPreview&&!!availableResultMetrics(runs.find(r=>r.id===query.runId)||runs[0]).length} canCompareResponses={runs.filter(hasEnergyResponse).length>=2} canReport={!!study.runs.length||!!study.reportDefinitions?.length} onReport={()=>setReportOpen(true)} probeLabel={showingEchogram(runs.find(run=>run.id===query.runId)||runs[0],query)?'Receiver table':'Spectrum & values'} probeOpen={resultProbeOpen&&panels.layout.probe.open} onProbe={toggleResultProbe} historyOpen={panels.layout['run-history'].open} onHistory={()=>{panels.set('run-history',{open:!panels.layout['run-history'].open});if(narrowCalculation)setResultsDetailsOverlayOpen(false)}} detailsOpen={resultsDetailsVisible} onDetails={toggleResultsDetails} onExportValues={exportResults} onExportFigure={exportFigure} canExport={!!runs.length&&(resultsMode!=='single'||query.domain!=='mapping'||!!filteredSamples(runs.find(r=>r.id===query.runId)||runs[0],query).length)} inspectionVisible={resultsMode==='single'&&!runs.find(r=>r.id===query.runId)?.advancedPreview} detailsVisible={resultsMode!=='response'&&!runs.find(r=>r.id===query.runId)?.advancedPreview} exportsVisible={!!runs.length&&resultsMode!=='response'&&!runs.find(r=>r.id===query.runId)?.advancedPreview}/>:workspace === 'model' ? <ModelRibbon tool={tool} filter={filter} onFilter={value=>setFilter(value as Kind|'all')} onCommand={action} onMenu={openMenu} openMenu={context?.menu} canUndo={!!snapshot.undoLabel} canRedo={!!snapshot.redoLabel} disabled={Object.fromEntries(['move','rotate','copy'].map(id=>[id,selected.some(e=>geometryProtected(e)||e.locked||!!e.binding)?'Geometry is protected or locked.':undefined]))} end={<><Button icon="properties" title="Show Properties" onClick={()=>setPropertiesOpen(v=>!v)} className="show-properties"/><Button icon="layers" title="Show project objects" onClick={()=>setObjectsOpen(v=>!v)} className="show-objects"/></>}/> : <>
 <div className="ribbon-group"><Button icon="box" className="calculation-back-button" title="Back to Model" onClick={()=>go('model')}>Back to Model</Button><Button icon="checks" className="calculation-checks-button" title="Review calculation checks" onClick={()=>revealCalculationSection('review')}>Review checks</Button><Button icon="play" className="primary" disabled={!project.designInputs&&(requestProblems(project).length>0||issues(project).some(i=>i.level==='error'))} onClick={onRun}>{project.designInputs?'Capture preview':busy?'Queue demo':'Run demo'}</Button></div>
 <div className="ribbon-end calculation-panel-actions"><Button icon="undo" disabled={!snapshot.undoLabel} title={'Undo: '+(snapshot.undoLabel||'nothing')} onClick={()=>action('undo')}/><Button icon="redo" disabled={!snapshot.redoLabel} title={'Redo: '+(snapshot.redoLabel||'nothing')} onClick={()=>action('redo')}/><Button icon="layers" title="Toggle calculation project reference" aria-expanded={panels.layout['calculation-project'].open} active={panels.layout['calculation-project'].open} onClick={()=>{panels.set('calculation-project',{open:!panels.layout['calculation-project'].open});if(matchMedia('(max-width:1000px)').matches)setCalculationOverlayOpen(false);}}>Project reference</Button><Button icon="properties" title="Toggle calculation details" aria-expanded={calculationDetailsVisible} active={calculationDetailsVisible} onClick={toggleCalculationDetails}>Calculation details</Button></div>
 </>}

 </div>
 <div className="shell"><DockablePanel id="project" title="Project structure" className="objects-dock panel" activeWhenDocked={workspace==='model'}><ObjectTree onError={message=>notify(message,true)} project={project} selection={selection} profile={prefs.profile} colorBy={prefs.colorBy} onActivate={()=>{if(workspace!=='model')go('model')}} onStoreSet={()=>action('store-set')} onCreateFitting={()=>action('fitting-zone')} onCreateRoom={()=>action('create-room')} onCreatePoint={()=>action('point-receiver')} onCreateMapping={()=>action('plan-receiver')} onCreateSource={()=>action('new-source')} onSourceMenu={(x,y,owner)=>setContext({x,y,menu:'Sources',hits:[],ownerDocument:owner})}/></DockablePanel>
 <DockablePanel id="run-history" title="Run history" className="objects-dock panel results-history-dock" activeWhenDocked={workspace==='results'}><RunHistory runs={runs} selectedId={(comparing||resultsMode==='response')?leftId:query.runId} onSelect={run=>{if(comparing||resultsMode==='response')setLeftId(run.id);if(run.advancedPreview)setResultsMode('single');setQuery(query=>queryForRun(run,query));if(workspace!=='results')go('results')}}/></DockablePanel>
 <DockablePanel id="calculation-project" title="Project reference" className="objects-dock panel calculation-project-dock" activeWhenDocked={workspace==='calculate'}><CalculationProjectReference project={project} onLocate={ids=>{go('model');doc.select(ids);setTimeout(()=>primary.current?.fit(ids),80)}}/></DockablePanel><div className="dock-resize left-resize" onPointerDown={e => resizeDock('left', e)} title="Resize side panel"/>
 <main className="main-content"><div className="model-workspace" style={{display: workspace === 'model' ? 'contents' : 'none'}}><div className="viewport-toolbar"><div className="view-buttons">{(['iso', 'top', 'front', 'right'] as View[]).map(v => <button key={v} data-view={v} onClick={() => { primary.current?.view(v); setView(v); }}>{({ iso: 'Isometric', top: 'Top', front: 'Front', right: 'Right' })[v]}</button>)}</div><div className="viewport-options"><div className="navigation-tools"><Button icon="fit" title="Zoom Extents" onClick={()=>action('fit')}/><Button icon="split" active={split} title="Toggle split 3D and plan views" onClick={()=>setSplit(v=>!v)}/><Button icon="pan" active={tool === 'pan'} title="Pan · two-finger scroll or Space + drag" onClick={() => action('pan')}/><Button icon="rotate" active={tool === 'orbit'} title="Orbit · right-drag or Option / Alt + drag" onClick={() => action('orbit')}/><Button icon="zoom" title="Zoom in" onClick={() => primary.current?.zoom(1.2)}/><Button icon="zoom-out" title="Zoom out" onClick={() => primary.current?.zoom(1 / 1.2)}/></div><Button icon="layers" active={prefs.selectionCycling} title="Selection cycling · choose overlapping objects" onClick={()=>setPrefs(p=>({...p,selectionCycling:!p.selectionCycling}))}>Choose behind</Button><label className="color-mode"><span>Color by</span><select aria-label="Color by" value={prefs.colorBy} onChange={e => setPrefs(p => ({ ...p, colorBy: e.target.value as 'material' | 'group' }))}><option value="material">Material</option><option value="group">Group</option></select></label><select aria-label="Visual style" value={style} onChange={e => setStyle(e.target.value as typeof style)}><option value="xray">X-ray</option><option value="solid">Shaded</option><option value="wire">Wireframe</option></select><Button className="command-menu-trigger" active={showNormals||faceSide!=='both'} aria-haspopup="menu" aria-expanded={context?.menu==='Display'} onClick={e=>openMenu('Display',e)}>Display<Icon name="down" size={12}/></Button><PanelControls id="viewport" title="3D model"/>{(tool === 'move' || tool === 'rotate') && <Button icon="code" onClick={() => action('transform')}>Numerical input</Button>}</div></div><DockablePanel id="viewport" title="3D model" className={'viewport-area ' + (split ? 'split' : '')}><Viewport onSectionChange={setSection} project={project} selection={selection} options={sceneOptions} view={view} label={view === 'iso' ? 'Perspective' : view === 'top' ? 'Top / XY' : view === 'front' ? 'Front / XZ' : 'Right / YZ'} onReady={e => primary.current = e} onContext={onContext} onHover={onHover} onMeasure={setMeasurement} onError={text => notify(text, true)} onTransform={onTransform} onPick={point=>{const handler=pickHandler.current;cancelSourcePick();handler?.(point);}}/>{split && <Viewport onSectionChange={setSection} project={project} selection={selection} options={splitOptions} view="top" label="Plan / XY" onReady={e => secondary.current = e} onContext={onContext} onHover={onHover} onMeasure={setMeasurement} onError={text => notify(text, true)} onTransform={onTransform} onPick={point=>{const handler=pickHandler.current;cancelSourcePick();handler?.(point);}}/>}{!project.entities.length&&<div className="empty-project-actions"><h2>Start your model</h2><p>Import CAD geometry, create a simple room, or place sources for a free-field study.</p><div><Button onClick={()=>action('import-geometry')}>Import geometry…</Button><Button onClick={()=>action('create-room')}>Create room…</Button><Button onClick={()=>action('new-source')}>Add source</Button></div></div>}<div className="viewport-bottom-note"><span><Icon name="select" size={13}/>{selection.length} selected{selected.length === 1 ? ' · ' + selected[0].name : ''}</span><span>{tool === 'measure' && measurement !== null ? 'Distance: ' + measurement.toFixed(3) + ' m' : 'Two fingers: pan · Pinch: zoom · Right-drag: orbit'}</span></div></DockablePanel>{prefs.tableVisible && <DockablePanel id="worksheet" title="Edit selection" className="worksheet-host"><ObjectTable project={project} selection={selection} expanded={prefs.worksheetOpen ?? true} onExpanded={worksheetOpen => setPrefs(p => ({ ...p, worksheetOpen }))} onError={text => notify(text, true)} onRowHover={id => { primary.current?.preview(id); secondary.current?.preview(id); }} height={prefs.tableHeight} onResize={tableHeight => setPrefs(p => ({ ...p, tableHeight }))}/></DockablePanel>}</div>{workspace === 'calculate'&&project.designInputs?<AdvancedInputsEditor project={project} onCapture={captureDesign}/>:workspace === 'calculate' ? <CalculateWorkspace project={project} focus={calculationFocus} onFocus={setCalculationFocus} onExplain={next=>{setCalculationFocus(next);panels.show('calculation');if(panels.layout.calculation.mode==='window')panels.openWindow('calculation');else if(narrowCalculation){setCalculationOverlayOpen(true);panels.set('calculation-project',{open:false})}}} running={busy} onRun={onRun} onLocate={ids => { go('model'); doc.select(ids); setPropertiesOpen(true); setTimeout(() => primary.current?.fit(ids), 80); }} onError={text => notify(text, true)}/> : workspace==='results'&&!runs.length ? <div className="no-project-results"><h2>{study.runs.length?'Captured runs are archived':'No captured runs in this project'}</h2><p>{study.runs.length?'Open Result catalog to restore archived runs. Their inputs and values are still retained.':'Choose outputs, sources and receivers in Calculate. Completed runs retain their frozen inputs.'}</p><Button className="primary" icon="play" onClick={()=>study.runs.length?setDialog('result-catalog'):go('calculate')}>{study.runs.length?'Open Result catalog':'Choose outputs in Calculate'}</Button></div> : workspace==='results'&&resultsMode==='response'?<ResponseComparison runs={runs} leftId={leftId} rightId={rightId} onLeft={setLeftId} onRight={setRightId} onExport={download} band={query.band} receiverId={query.receiverId} onBand={band=>setQuery(q=>({...q,band}))} onReceiver={receiverId=>setQuery(q=>({...q,receiverId}))}/>:workspace==='results'&&!comparing&&runs.find(r=>r.id===query.runId)?.advancedPreview?<AdvancedResults run={runs.find(r=>r.id===query.runId)!} runs={runs} onSelect={id=>{const run=runs.find(r=>r.id===id)!;setQuery(q=>queryForRun(run,q,true))}}/>:workspace === 'results' && !comparing ? runs.find(r=>r.id===query.runId)?.reflections?null:<ResultsWorkspace runs={runs} query={query} onQuery={setQuery} onExport={exportResults}/> : comparing ? <CompareWorkspace runs={runs} query={visibleQuery} onQuery={updateComparisonQuery} leftId={leftId} rightId={rightId} onLeft={setLeftId} onRight={setRightId} onExport={exportResults} display={comparisonDisplay} onDisplay={setComparisonDisplay}/> : null}{runs.find(r=>r.id===query.runId)?.reflections&&<div className="persistent-reflections" style={{display:workspace==='results'&&resultsMode==='single'?'contents':'none'}}><ResultsWorkspace runs={runs} query={query} onQuery={setQuery} onExport={exportResults} active={workspace==='results'&&resultsMode==='single'}/></div>}<DockablePanel id="probe" title="Receiver plot and values" className="probe-host" activeWhenDocked={workspace==='results'&&resultsMode==='single'&&!!runs.length&&!runs.find(r=>r.id===query.runId)?.advancedPreview&&resultProbeOpen}><ReceiverProbe runs={runs} query={query} onQuery={setQuery} onClose={closeResultProbe}/></DockablePanel><DockablePanel id="job" title="Calculation" className="job-host" activeWhenDocked={activityOpen}><CalculationManager resultIds={study.runs.map(r=>r.id)} project={project} jobs={jobs} onRun={onRun} onCancel={onCancel} onRetry={retryJob} onInspect={inspectRun} onArchive={id=>commitJobs(jobsRef.current.map(j=>j.id===id?{...j,archived:!j.archived}:j))} onDelete={id=>commitJobs(jobsRef.current.filter(j=>j.id!==id||activeCalculation(j)))} onLocate={ids=>{go('model');doc.select(ids);primary.current?.fit(ids)}} onDemoCase={example=>enqueue(doc.getSnapshot().project,example)} onExportLog={id=>{const record=jobsRef.current.find(j=>j.id===id);if(record)download(record.name+'-log.txt',calculationLogText(record))}} onClose={()=>{setActivityOpen(false);panels.set('job',{open:false})}}/></DockablePanel></main>
 <div className="dock-resize right-resize" onPointerDown={e => resizeDock('right', e)} title="Resize side panel"/><DockablePanel id="properties" title="Properties" className="properties-dock panel" activeWhenDocked={workspace==='model'} onSwap={() => setPrefs(p => ({ ...p, dock: p.dock === 'right' ? 'left' : 'right' }))}>{<Properties onMappingExclusions={()=>action('mapping-exclusions')} onReceiverProperties={()=>action('receiver-properties')} onSceneBinding={()=>action('scene-binding')} onReverseNormals={()=>{setShowNormals(true);setDialog('normals')}} onFittingZone={()=>action('edit-fitting-zone')} project={project} selection={selection} dock={prefs.dock} onDock={() => setPrefs(p => ({ ...p, dock: p.dock === 'right' ? 'left' : 'right' }))} pinned={prefs.pinned} onPin={() => panels.float('properties')} onError={text => notify(text, true)} onMaterialBrowser={() => action('material')} onRoomProperties={() => action('room')} onSourceEditor={()=>action('source')} onInspectReceiver={id => { const run=runs.find(r=>r.id===query.runId&&hasEchogram(r)&&r.samples.some(s=>s.id===id))||runs.find(r=>hasEchogram(r)&&r.samples.some(s=>s.id===id)); if(!run){notify('Request Energy echogram in Calculate and run it for this point receiver.',true);return}setQuery(q=>queryForRun(run,{...q,runId:run.id,band:run.project.settings.bands.includes(q.band)?q.band:run.project.settings.bands[0]||1000,domain:'points',area:'all',mappingId:'all',receiverId:id,view:'echogram'}));panels.show('probe');setResultsMode('single');go('results'); }} onInspectMapping={id => { const run=runs.find(r=>r.id===query.runId&&r.mappingSamples?.some(s=>s.mappingId===id))||runs.find(r=>r.mappingSamples?.some(s=>s.mappingId===id));if(!run){notify('Run a demo calculation to inspect this mapping surface.',true);return}setQuery(q=>queryForRun(run,{...q,runId:run.id,band:run.project.settings.bands.includes(q.band)?q.band:run.project.settings.bands[0]||1000,domain:'mapping',area:'all',mappingId:id,receiverId:run.mappingSamples!.find(s=>s.mappingId===id)!.id,view:'spectrum'}));setResultsMode('single');go('results'); }}/>}</DockablePanel><DockablePanel id="room" title="Room Properties" className="properties-dock panel" activeWhenDocked={workspace==='model'}><RoomProperties onLocate={ids => { if(geometry.status!=='closed')setSection(s=>({...s,enabled:false}));go('model'); doc.select(ids); setTimeout(() => primary.current?.fit(ids), 80); }}/></DockablePanel><DockablePanel id="materials" title="Materials" className="properties-dock panel" activeWhenDocked={workspace==='model'}><MaterialBrowser/></DockablePanel><DockablePanel id="sources" title="Source editor" className="properties-dock panel" activeWhenDocked={workspace==='model'}><SourceEditor request={sourceRequest} onCancelPick={cancelSourcePick} onPick={(z,callback,label)=>{if(!Number.isFinite(z)){notify('Enter a finite world Z before picking.',true);return;}pickHandler.current=callback;setPickZ(z);setPickLabel(label);setTool('pick-point');notify(label+' · click the XY plane at Z = '+z+' m.');}}/></DockablePanel> <DockablePanel id="calculation" title="Calculation details" className="properties-dock panel calculation-details-dock" activeWhenDocked={workspace==='calculate'} onSwap={()=>setPrefs(p=>({...p,calculationDock:p.calculationDock==='right'?'left':'right'}))}><CalculationDetails project={project} focus={calculationFocus} onSection={revealCalculationSection}/></DockablePanel>
 <DockablePanel id="result-details" title="Result details" className="properties-dock panel results-details-dock" activeWhenDocked={workspace==='results'&&resultsMode!=='response'&&!runs.find(r=>r.id===query.runId)?.advancedPreview} onSwap={()=>setPrefs(p=>({...p,resultsDock:p.resultsDock==='right'?'left':'right'}))}><ResultProperties runs={runs} query={visibleQuery} onQuery={comparing?updateComparisonQuery:setQuery} onError={text=>notify(text,true)} compare={comparing} leftId={leftId} rightId={rightId}/></DockablePanel>
 </div>
 {workspace==='model'&&<div className="command-line"><Icon name="command" size={15}/><label htmlFor="command-input">Command:</label><form onSubmit={e => { e.preventDefault(); parseCommand(); }}><input id="command-input" ref={commandRef} value={command} onChange={e => setCommand(e.target.value)} placeholder={workspace === 'model' ? toolPrompt : 'Type a command · Ctrl/⌘ K'} autoComplete="off" spellCheck={false}/></form><span>{tool !== 'select' && <Button onClick={() => action('select')}>Esc · cancel</Button>}</span> </div>}
 <footer className="status-bar">{workspace==='calculate'?<><span>Editable calculation request</span><span className="status-spacer"/><span>Inputs are captured when a run starts</span><span>Units: m · Hz · s</span></>:workspace==='results'?<><span>Captured results · read only</span><span className="status-spacer"/><span>{resultsMode==='response'?'Point energy responses':runs.find(r=>r.id===query.runId)?.advancedPreview?'Captured design fixture':query.domain==='mapping'?'Mapping surfaces':'Point receivers'}{!runs.find(r=>r.id===query.runId)?.advancedPreview&&<> · {resultFrequencyLabel(query)}</>}</span><span>{runs.find(r=>r.id===query.runId)?.reflections?'Imported saved paths':'Synthetic preview'}</span></>:<><span className="coordinates-status">{hover.point ? hover.point.map((v, i) => <span key={i}>{['X', 'Y', 'Z'][i]} <b>{v.toFixed(3)}</b></span>) : <span>{workspace === 'model' ? (hover.id ? project.entities.find(e => e.id === hover.id)?.name : project.entities.length + ' objects · ' + selection.length + ' selected') : 'Synthetic acoustic data · no solver'}</span>}</span><span className="status-spacer"/><button className={prefs.grid ? 'active' : ''} onClick={() => action('grid')} title="Toggle model grid (F7)">Grid</button><button className={prefs.snap ? 'active' : ''} onClick={() => action('snap')} title="Snap handles to 0.25 m / 15° (F3)">Snap {prefs.snap ? '0.25 m' : ''}</button><span>UCS: World</span><span>Units: m</span><button className={prefs.tableVisible ? 'active' : ''} onClick={() => action('table')}>Edit selection</button><button onClick={() => action('help')}><Icon name="info" size={13}/>Controls</button></>}</footer>
 {toast && createPortal(<div className={'toast ' + (toastError ? 'error' : '')} role="status" aria-live="polite"><Icon name={toastError ? 'warning' : 'check'} size={17}/>{toast}<button aria-label="Dismiss message" onClick={() => setToast('')}><Icon name="close" size={15}/></button></div>, toastOwner.defaultView?.closed ? document.body : toastOwner.body)}
 {context && createPortal(<ContextMenu onClose={()=>setContext(null)} className="context-menu" style={{maxHeight:'calc(100dvh - 24px)',overflowY:'auto', left: Math.max(8, Math.min(context.x, (context.ownerDocument?.defaultView?.innerWidth || innerWidth) - 270)), top: Math.max(8, Math.min(context.y, (context.ownerDocument?.defaultView?.innerHeight || innerHeight) - 530)) }} role="menu"><div className="context-menu-title">{context.menu || (selected.length>1?selected.length+' objects selected':selected[0]?.name) || 'Model tools'}</div>{contextItems.filter(([name])=>!(context.menu==='View'&&workspace!=='model'&&['fit','fit-selection','viewport-panel','table','screenshot','named-views'].includes(name))&&!(workspace==='results'&&(resultsMode==='response'||!!runs.find(r=>r.id===query.runId)?.advancedPreview)&&['properties','dock-left','dock-right','probe-panel'].includes(name))).map(([name, label, icon]) => <button key={name} role={['normal-visibility','aim-visibility'].includes(name)?'menuitemcheckbox':name.startsWith('faces-')?'menuitemradio':'menuitem'} aria-checked={name==='normal-visibility'?showNormals:name==='aim-visibility'?showAim:name==='faces-both'?faceSide==='both':name==='faces-front'?faceSide==='front':name==='faces-back'?faceSide==='back':undefined} data-command={name} onClick={() => action(name)} disabled={['hide','isolate'].includes(name)&&!selection.length || name==='geometry-editing' && selected.some(e=>e.kind==='surface'&&e.locked) || name === 'undo' && !snapshot.undoLabel || name === 'redo' && !snapshot.redoLabel || ['copy','transform','delete'].includes(name) && selected.some(geometryProtected)}><Icon name={icon as IconName}/>{label}</button>)}{!context.menu && context.hits.length > 1 && <><div className="context-menu-title">Select behind</div>{context.hits.map(id => <button key={id} onMouseEnter={() => primary.current?.preview(id)} onFocus={() => primary.current?.preview(id)} onClick={() => { doc.select([id]); primary.current?.preview(null); setContext(null); }}><Icon name="layers"/>{project.entities.find(e => e.id === id)?.name}</button>)}</>}</ContextMenu>, context.ownerDocument?.body || document.body)}
 {snapshot.pendingImpact && <GeometryReview impact={snapshot.pendingImpact} onLocate={()=>{setSection(s=>({...s,enabled:false}));primary.current?.fitOpenEdges()}} onError={text=>notify(text,true)}/>}
 {dialog && <Modal title={dialog==='mapping-exclusions'?'Mapping exclusions':dialog==='libraries'?'Libraries':dialog==='geometry-tools'?'Geometry tools':dialog==='meshing'?'Meshing':dialog==='signals'?'Signal routing & processing':dialog==='named-views'?'Named views':dialog==='result-catalog'?'Result catalog':dialog==='reference-data'?'Reference data':dialog==='chart-tools'?'Charts & time inspection':dialog==='parameter-studies'?'Parameter studies':dialog==='extensions'?'Console & extensions':dialog==='preferences'?'Preferences':dialog==='groups'?'Groups':dialog==='receiver-properties'?'Receiver properties':dialog==='scene-binding'?'Scene binding':dialog==='mapping-from-surfaces'?'Mappings from surfaces':dialog==='normals'?'Reverse surface normals':dialog === 'fitting-zone'?'Fitting zone':dialog === 'room-primitive' ? 'Create rectangular room' : dialog === 'recovery' ? 'Local prototype recovery' : dialog === 'point-receiver' ? 'New point receiver' : dialog === 'plan-receiver' ? 'New mapping surface' : dialog === 'array' ? 'Create point receiver array' : dialog === 'material' ? 'Material browser' : dialog === 'transform' ? (tool === 'rotate' ? 'Rotate selection' : 'Move selection') : dialog === 'selection-set' ? 'Store selection set' : dialog === 'checks' ? 'Model setup checks' : 'Controls & shortcuts'} icon={dialog === 'array' ? 'array' : dialog === 'material' ? 'layers' : dialog === 'help' ? 'command' : 'properties'} onClose={() => setDialog(null)} wide={['mapping-exclusions','libraries','geometry-tools','meshing','signals','named-views','result-catalog','reference-data','chart-tools','parameter-studies','extensions','preferences','groups','scene-binding','mapping-from-surfaces'].includes(dialog)||dialog==='fitting-zone'||dialog === 'material' || dialog === 'help' || dialog === 'plan-receiver'}>{dialog==='mapping-exclusions'?<MappingExclusions project={project} initialId={selected.find(e=>e.kind==='mapping')?.id} onClose={()=>setDialog(null)}/>:dialog==='libraries'?<LibraryTools project={project} onClose={()=>setDialog(null)} onMaterialBrowser={()=>{setDialog(null);action('material')}}/>:dialog==='geometry-tools'?<GeometryTools project={project} onClose={()=>setDialog(null)} onLocate={ids=>{setDialog(null);go('model');doc.select(ids);primary.current?.fit(ids)}} onDxf={()=>{setDialog(null);action('import-geometry')}}/>:dialog==='meshing'?<MeshingEditor project={project} onClose={()=>setDialog(null)}/>:dialog==='signals'?<SignalRoutingEditor project={project} onClose={()=>setDialog(null)}/>:dialog==='named-views'?<ViewTools project={project} engine={primary.current} onClose={()=>setDialog(null)}/>:dialog==='result-catalog'?<ResultCatalog study={study} onClose={()=>setDialog(null)} onInspect={id=>{setDialog(null);inspectRun(id)}} onDownload={id=>{const asset=study.assets.find(a=>a.id===id);if(asset)void lifecycle.downloadAsset(asset)}}/>:dialog==='reference-data'?<ReferenceData study={study} onClose={()=>setDialog(null)}/>:dialog==='chart-tools'?<ChartTools study={study} runs={runs} onClose={()=>setDialog(null)}/>:dialog==='parameter-studies'?<ParameterStudies study={study} onClose={()=>setDialog(null)} onQueue={projects=>{if(jobsRef.current.length+projects.length>100)throw Error('Remove old calculation records before queuing more than 100.');for(const p of projects){const errors=[...requestProblems(p),...issues(p).filter(i=>i.level==='error').map(i=>i.text)];if(errors.length)throw Error(p.scenario+': '+errors[0]);}projects.forEach(p=>enqueue(p));}}/>:dialog==='extensions'?<ExpertTools study={study} onClose={()=>setDialog(null)} onDownload={id=>{const asset=study.assets.find(a=>a.id===id);if(asset)void lifecycle.downloadAsset(asset)}}/>:dialog==='preferences'?<PreferencesTools onClose={()=>setDialog(null)} onReset={()=>action('reset-panels')}/>:dialog==='groups'?<GroupOrganizer project={project} onClose={()=>setDialog(null)}/>:dialog==='receiver-properties'?<ReceiverPropertiesEditor project={project} initialId={selected.find(e=>e.kind==='receiver')?.id} onClose={()=>setDialog(null)}/>:dialog==='scene-binding'||dialog==='mapping-from-surfaces'?<SceneBindingEditor project={project} initialId={selected.find(e=>e.kind==='mapping'||e.kind==='volume')?.id} createMapping={dialog==='mapping-from-surfaces'} onClose={()=>setDialog(null)}/>:dialog==='normals'?<div><p>Reverse the winding of {selected.filter(e=>e.kind==='surface').length} selected surfaces. The arrows point toward each face’s front side.</p><p>Front and rear material labels stay unchanged. Reversing a two-sided panel changes which physical side receives each finish.</p>{selected.some(e=>e.geometryProtected!==false||e.locked)&&<p role="status">Unlock the surfaces and turn off Protect geometry in Properties before reversing them.</p>}<div className="modal-actions"><Button onClick={()=>setDialog(null)}>Cancel</Button><Button className="primary" disabled={!selected.length||selected.some(e=>e.kind!=='surface'||e.locked||e.geometryProtected!==false)} onClick={()=>runSafe(()=>{doc.reverseNormals(selection);setDialog(null)})}>Reverse normals</Button></div></div>:dialog==='fitting-zone'?<FittingZoneEditor entity={selected.find(e=>e.kind==='volume')} onClose={()=>setDialog(null)}/>:dialog==='room-primitive'?<RoomPrimitiveDialog onClose={()=>setDialog(null)} onError={text=>notify(text,true)}/>:dialog === 'recovery' ? <div className="recovery-details"><p role="alert">{snapshot.recoveryNotice}</p><p>The baseline example is open. You can continue in this session, open a valid prototype input file, and export your current inputs. The unreadable local save is protected from automatic replacement.</p><div className="modal-actions">{doc.getRecoveryOriginal()!==undefined&&<Button icon="download" onClick={()=>download('original-prototype-inputs.json',doc.getRecoveryOriginal()!,'application/json')}>Export original saved inputs</Button>}<Button className="primary" onClick={()=>{action('save');setDialog(null)}}>Export current inputs</Button></div></div> : dialog === 'point-receiver' || dialog === 'plan-receiver' ? <ReceiverDialog plane={dialog === 'plan-receiver'} onClose={() => setDialog(null)} onError={text => notify(text,true)}/> : dialog === 'array' ? <ArrayDialog onClose={() => setDialog(null)} onError={text => notify(text, true)} onCreated={() => { setTool('select'); notify('Receiver array created. One Undo removes the whole array.'); }}/> : dialog === 'material' ? <MaterialBrowser/> : dialog === 'transform' ? <TransformDialog rotate={tool === 'rotate'} selection={selection} onClose={() => setDialog(null)} onError={text => notify(text, true)}/> : dialog === 'selection-set' ? <SelectionDialog selection={selection} onClose={() => setDialog(null)} onError={text => notify(text, true)}/> : dialog === 'checks' ? <div className="checks-dialog">{issues(project).map(issue => <div className={'issue ' + issue.level} key={issue.id}><Icon name={issue.level === 'info' ? 'info' : 'warning'}/><span>{issue.text}</span>{issue.ids.length > 0 && <Button onClick={() => { setDialog(null); go('model'); doc.select(issue.ids); setTimeout(() => primary.current?.fit(issue.ids), 80); }}>Locate</Button>}</div>)}</div> : <Help profile={prefs.profile}/>}</Modal>}
 <input type="file" ref={fileRef} accept=".json,.isimpa-study,.proj" hidden onChange={event=>{const file=event.target.files?.[0];event.target.value='';if(file)lifecycle.openFile(file)}}/>
 <ProjectManager/><LifecycleGuide/>{reportOpen&&<StudyReport onRemove={id=>doc.updateStudyRecords({reportDefinitions:study.reportDefinitions?.filter(d=>d.id!==id)})} study={study} saved={study.reportDefinitions||[]} onClose={()=>setReportOpen(false)} onExport={download} onSave={definition=>doc.updateStudyRecords({reportDefinitions:[...(study.reportDefinitions||[]).filter(d=>d.id!==definition.id),definition]})}/>}{cadMode&&<CadReviewDialog mode={cadMode} onClose={()=>setCadMode(null)}/>}

 </div>;
}
function Modal({title,icon,onClose,wide,children}:{title:string;icon:IconName;onClose:()=>void;wide?:boolean;children:React.ReactNode}){
 const owner=useRef(activePanelDocument()),ref=useRef<HTMLDialogElement>(null),initialDrafts=useRef(new Set(pendingDrafts().map(d=>d.id))),[dirty,setDirty]=useState(false),dirtyRef=useRef(false),[review,setReview]=useState(false),ownEvent=useRef(false),base=useRef(doc.getSnapshot().project),[conflict,setConflict]=useState('');
 const guarded=!['Controls & shortcuts','Model setup checks','Local prototype recovery','Charts & time inspection','Named views','Preferences','Console & extensions'].includes(title),selfId='dialog-draft-'+title;
 const owned=()=>pendingDrafts().filter(d=>d.id!==selfId&&((title==='Material browser'&&d.id==='material-editor')||(title==='Libraries'&&d.id==='library-spectrum-draft')||(title==='Result catalog'&&d.id==='result-catalog-alias')||(title==='Charts & time inspection'&&['derived-table-draft','metric-request-draft'].includes(d.id))));
 useDraftRegistration(selfId,guarded&&dirty,{label:title+' · unapplied fields',discard:()=>{dirtyRef.current=false;setDirty(false)},edit:()=>ref.current?.focus()});
 useEffect(()=>doc.subscribe(()=>{if(ownEvent.current){base.current=doc.getSnapshot().project;dirtyRef.current=false;setDirty(false);setConflict('')}}),[]);
 useEffect(()=>{const old=owner.current.activeElement;ref.current?.showModal();return()=>{ref.current?.close();if(old&&'focus'in old)(old as HTMLElement).focus()}},[]);
 const requestClose=()=>{if(doc.getSnapshot().pendingImpact){dirtyRef.current=false;setDirty(false);onClose();return;}if(guarded&&dirtyRef.current||owned().length){setReview(true);return;}onClose()};
 const mark=(event:React.SyntheticEvent)=>{ownEvent.current=true;setTimeout(()=>ownEvent.current=false,0);if(!guarded||event.type==='click'||event.type==='submit')return;const target=event.target as HTMLElement;if(target.closest('[data-transient],.search-box,.material-search,.source-search')||target.getAttribute('placeholder')?.toLowerCase().includes('find'))return;const label=(target.getAttribute('aria-label')||target.closest('label')?.textContent||'').trim();if(/^(Find |Search|Receiver to edit|Scene-bound object|Existing group|Captured run|Managed material|Managed spectrum|Catalog run|Reference trace|Reference overlay run)/.test(label))return;if(!dirtyRef.current)base.current=doc.getSnapshot().project;dirtyRef.current=true;setDirty(true)};
 const beforeAction=(event:React.SyntheticEvent)=>{mark(event);const target=event.target as HTMLElement,button=target.closest('button');if(button&&/^(Discard|Cancel$)/.test(button.textContent?.trim()||'')){dirtyRef.current=false;setDirty(false);}if(guarded&&dirtyRef.current&&button&&/^(Apply|Accept|Save|Store|Create|Import reviewed|Move selected|Rename hierarchy|Replace uses)/.test(button.textContent?.trim()||'')&&base.current!==doc.getSnapshot().project&&JSON.stringify(base.current)!==JSON.stringify(doc.getSnapshot().project)){event.preventDefault();event.stopPropagation();setConflict('The project changed while these fields were being edited. Keep the current inputs and reopen this editor to review the latest values.')}};
 const content=React.isValidElement<{onClose?:()=>void}>(children)&&children.props.onClose?React.cloneElement(children,{onClose:requestClose}):children;
 return createPortal(<dialog ref={ref} className={'modal '+(wide?'wide':'')} aria-label={title} onInputCapture={mark} onChangeCapture={mark} onClickCapture={beforeAction} onSubmitCapture={beforeAction} onCancel={event=>{event.preventDefault();review?setReview(false):requestClose()}} onClick={event=>{if(event.target===event.currentTarget){const r=event.currentTarget.getBoundingClientRect();if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)requestClose()}}}><div className="modal-title"><h2><Icon name={icon} size={19}/>{title}</h2><Button icon="close" title="Close dialog" onClick={requestClose}/></div>{review&&<div className="inline-note amber modal-draft-review" role="alert"><strong>Discard unapplied changes?</strong><p>Keep editing to apply or store the current fields.</p><Button onClick={()=>setReview(false)}>Keep editing</Button><Button onClick={()=>{owned().forEach(d=>d.discard());dirtyRef.current=false;setDirty(false);onClose()}}>Discard changes</Button></div>}{conflict&&<p className="inline-error" role="alert">{conflict}</p>}{['Groups','Receiver properties','Scene binding','Mappings from surfaces','Mapping exclusions','Libraries','Geometry tools','Meshing','Signal routing & processing','Named views','Result catalog','Reference data','Charts & time inspection','Parameter studies','Console & extensions','Preferences'].includes(title)?<div className="specialist-modal-content">{content}</div>:content}</dialog>,owner.current.body)
}

function RoomPrimitiveDialog({onClose,onError}:{onClose:()=>void;onError:(message:string)=>void}){
 const {project}=useDocument(),[name,setName]=useState('Room'),[values,setValues]=useState(['12','8','4']),[origin,setOrigin]=useState(['0','0','0']),[material,setMaterial]=useState('plaster');
 return <form onSubmit={event=>{event.preventDefault();try{const dimensions=values.map(v=>parseNumber(v,'m')) as Vec3,offset=origin.map(v=>parseNumber(v,'m')) as Vec3,room=blankProject(project.name,{length:dimensions[0],width:dimensions[1],height:dimensions[2],material});const ids=room.entities.map(()=>crypto.randomUUID());doc.commit('Create rectangular room',p=>{room.entities.forEach((face,i)=>p.entities.push({...face,id:ids[i],name:name+' · '+face.name,layer:name,position:offset}));const all=p.entities.filter(e=>e.kind==='surface').flatMap(worldPoints);p.origin=[0,1,2].map(i=>Math.min(...all.map(point=>point[i]))) as Vec3;p.dimensions=[0,1,2].map(i=>Math.max(.1,Math.max(...all.map(point=>point[i]))-p.origin![i])) as Vec3;},ids);onClose();}catch(e){onError(errorText(e))}}}><label className="field">Name<input aria-label="Room primitive name" value={name} onChange={e=>setName(e.target.value)}/></label><div className="coordinate-fields">{['Length','Width','Height'].map((label,i)=><label className="field" key={label}>{label} · m<input aria-label={'Room primitive '+label.toLowerCase()} value={values[i]} onChange={e=>setValues(old=>old.map((v,j)=>i===j?e.target.value:v))}/></label>)}</div><div className="coordinate-fields">{['X','Y','Z'].map((label,i)=><label className="field" key={label}>Origin {label} · m<input aria-label={'Room origin '+label} value={origin[i]} onChange={e=>setOrigin(old=>old.map((v,j)=>i===j?e.target.value:v))}/></label>)}</div><label className="field">Boundary material<select aria-label="Room primitive material" value={material} onChange={e=>setMaterial(e.target.value)}>{materials(project).map(m=><option key={m.id} value={m.id}>{m.name}</option>)}</select></label><p className="micro">Six protected faces, added as one undoable edit. Source and receiver positions remain unchanged.</p><div className="modal-actions"><Button type="button" onClick={onClose}>Cancel</Button><Button className="primary" type="submit">Create room</Button></div></form>;
}
function ReceiverDialog({plane,onClose,onError}:{plane:boolean;onClose:()=>void;onError:(message:string)=>void}) {
 return plane?<MappingReceiverDialog onClose={onClose} onError={onError}/>:<PointReceiverDialog onClose={onClose} onError={onError}/>;
}
function PointReceiverDialog({onClose,onError}:{onClose:()=>void;onError:(message:string)=>void}) {
 const [name,setName]=useState('New point receiver'),[point,setPoint]=useState(['0','8','1.5']);
 return <form onSubmit={e=>{e.preventDefault();try{doc.addPointReceiver(name,point.map(v=>parseNumber(v,'m')) as Vec3);onClose();}catch(error){onError(errorText(error));}}}><label className="field"><span>Name</span><input aria-label="Receiver name" value={name} onChange={e=>setName(e.target.value)}/></label><p className="secondary">Define a listening position in world coordinates.</p><div className="coordinate-fields">{point.map((value,i)=><label key={i} className="field"><span>{['X','Y','Z'][i]}</span><input aria-label={'Point '+['X','Y','Z'][i]} value={value} onChange={e=>setPoint(old=>old.map((v,j)=>j===i?e.target.value:v))}/></label>)}</div><div className="modal-actions"><Button type="button" onClick={onClose}>Cancel</Button><Button className="primary" type="submit">Create point receiver</Button></div></form>;
}
function ArrayDialog({ onClose, onError, onCreated }: {
    onClose: () => void;
    onError: (text: string) => void;
    onCreated: () => void;
}) {
    const { project } = useDocument();
    const origin = project.origin || [0, 0, 0], dimensions = project.dimensions;
    const [rows, setRows] = useState(4), [columns, setColumns] = useState(6), [dx, setDx] = useState(1.1), [dy, setDy] = useState(1.2), [height, setHeight] = useState(1.2), [x, setX] = useState(0), [y, setY] = useState(6);
    const valid = Number.isInteger(rows) && Number.isInteger(columns) && rows > 0 && columns > 0 && rows * columns <= 200 && dx > 0 && dy > 0 && Number.isFinite(height);
    const outside = x + (columns - 1) * dx > origin[0] + dimensions[0] || y + (rows - 1) * dy > origin[1] + dimensions[1] || height > origin[2] + dimensions[2] || x < origin[0] || y < origin[1] || height < origin[2];
    return <form onSubmit={event => { event.preventDefault(); try {
        doc.array(rows, columns, dx, dy, height, [x, y, 0]);
        onCreated();
        onClose();
    }
    catch (e) {
        onError(errorText(e));
    } }}><p className="secondary">Preview the positions before adding them to the model. The complete array is one undoable edit.</p><div className="two-fields"><label className="field"><span>Rows</span><input aria-label="Array rows" type="number" min="1" max="200" value={rows} onChange={e => setRows(Number(e.target.value))}/></label><label className="field"><span>Columns</span><input aria-label="Array columns" type="number" min="1" max="200" value={columns} onChange={e => setColumns(Number(e.target.value))}/></label><label className="field"><span>Column spacing · m</span><input aria-label="Column spacing" type="number" min=".01" step="any" value={dx} onChange={e => setDx(Number(e.target.value))}/></label><label className="field"><span>Row spacing · m</span><input aria-label="Row spacing" type="number" min=".01" step="any" value={dy} onChange={e => setDy(Number(e.target.value))}/></label><label className="field"><span>Origin X · m</span><input aria-label="Array origin X" type="number" step="any" value={x} onChange={e => setX(Number(e.target.value))}/></label><label className="field"><span>Origin Y · m</span><input aria-label="Array origin Y" type="number" step="any" value={y} onChange={e => setY(Number(e.target.value))}/></label><label className="field"><span>Receiver height · m</span><input aria-label="Array receiver height" type="number" step="any" value={height} onChange={e => setHeight(Number(e.target.value))}/></label><div className="array-count"><strong>{valid ? rows * columns : '—'}</strong><span>new point receivers</span></div></div><div className="array-preview"><svg viewBox="0 0 400 180" aria-label="Receiver array plan preview"><rect x="40" y="10" width="320" height="145" fill="var(--soft)" stroke="var(--line)"/>{valid && Array.from({ length: rows * columns }, (_, i) => <circle key={i} cx={40 + (x + (i % columns) * dx - origin[0]) / dimensions[0] * 320} cy={155 - (y + Math.floor(i / columns) * dy - origin[1]) / dimensions[1] * 145} r="3.5" fill="var(--blue)"/>)}<text x="200" y="174" textAnchor="middle">Plan preview · {dimensions[0].toFixed(1)} × {dimensions[1].toFixed(1)} m</text></svg></div>{outside && <div className="inline-note amber"><Icon name="warning"/><span>Some receiver positions are outside the room. Review the origin or spacing.</span></div>}<div className="modal-actions"><Button type="button" onClick={onClose}>Cancel</Button><Button className="primary" type="submit" disabled={!valid}>Create {valid ? rows * columns : ''} receivers</Button></div></form>;
}
function TransformDialog({ rotate, selection, onClose, onError }: {
    rotate: boolean;
    selection: string[];
    onClose: () => void;
    onError: (text: string) => void;
}) { const [values, setValues] = useState(['0', '0', '0']); return <form onSubmit={event => { event.preventDefault(); try {
    doc.transform(selection, values.map(value => parseNumber(value, rotate ? '°' : 'm')) as Vec3, rotate);
    onClose();
}
catch (e) {
    onError(errorText(e));
} }}><p className="secondary">Apply a relative {rotate ? 'rotation' : 'translation'} to {selection.length} selected objects.</p><div className="coordinate-fields">{['X', 'Y', 'Z'].map((a, i) => <label className="field" key={a}><span>Δ{a} · {rotate ? '°' : 'm'}</span><input autoFocus={i === 0} aria-label={'Delta ' + a} value={values[i]} onChange={e => setValues(v => v.map((x, j) => i === j ? e.target.value : x))}/></label>)}</div><p className="micro">Lengths accept m, cm and mm. Example: 25cm = 0.25m.</p><div className="modal-actions"><Button type="button" onClick={onClose}>Cancel</Button><Button type="submit" className="primary">Apply to selection</Button></div></form>; }
function SelectionDialog({ selection, onClose, onError }: {
    selection: string[];
    onClose: () => void;
    onError: (text: string) => void;
}) { const [name, setName] = useState('New selection'); return <form onSubmit={e => { e.preventDefault(); try {
    doc.saveSet(name, selection);
    onClose();
}
catch (err) {
    onError(errorText(err));
} }}><p className="secondary">Recall these {selection.length} objects together from the project tree.</p><label className="field"><span>Selection set name</span><input autoFocus value={name} onChange={e => setName(e.target.value)}/></label><div className="modal-actions"><Button type="button" onClick={onClose}>Cancel</Button><Button type="submit" className="primary">Store selection</Button></div></form>; }
function Help({ profile }: {
    profile: Profile;
}) { return <div className="help-content"><p className="secondary">Trackpad navigation with CAD-style selection and editing.</p><div className="help-columns"><section><h3>Navigation</h3><dl><dt>Two-finger movement</dt><dd>Pan freely in any direction</dd><dt>Pinch</dt><dd>Zoom at the cursor</dd><dt>Ctrl / ⌘ + scroll</dt><dd>Zoom fallback</dd><dt>Shift + scroll</dt><dd>Pan the model</dd><dt>Right-drag</dt><dd>Orbit the model</dd><dt>Option / Alt + drag</dt><dd>Also orbit the model</dd><dt>Space + drag</dt><dd>Pan with one pointer</dd><dt>Middle drag</dt><dd>Pan</dd><dt>Shift + middle drag</dt><dd>Orbit</dd><dt>Double middle-click</dt><dd>Zoom Extents</dd><dt>Right-click and release</dt><dd>Context menu, only if you did not drag</dd>{profile === 'ease' && <><dt>Shift + wheel</dt><dd>Cycle objects under the cursor</dd></>}</dl></section><section><h3>Selection</h3><dl><dt>Click</dt><dd>Replace selection</dd><dt>⌘ / Ctrl-click</dt><dd>Add or remove an object</dd><dt>Shift-click</dt><dd>Remove from selection</dd><dt>Choose behind / Shift + Space</dt><dd>Preview and choose obstructed objects</dd><dt>Left-to-right frame</dt><dd>Entirely enclosed objects</dd><dt>Right-to-left frame</dt><dd>Enclosed or crossing objects</dd><dt>⌘ / Ctrl-drag</dt><dd>Add framed objects</dd><dt>Shift-drag</dt><dd>Remove framed objects</dd></dl></section></div><section><h3>Commands and precision</h3><div className="shortcut-grid">{[['Ctrl / ⌘ S','Save project file'],['Ctrl / ⌘ O','Open project file'],['Ctrl / ⌘ N','New project'],['M', 'Move'], ['R', 'Rotate'], ['C', 'Copy'], ['A', 'Receiver array'], ['V', 'Select'], ['H', 'Pan'], ['O', 'Orbit'], ['Z', 'Zoom'], ['F', 'Zoom Selection'], ['F3', 'Snap 0.25 m / 15°'], ['F7', 'Grid'], ['Esc', 'Cancel / clear selection'], ['Ctrl / ⌘ Z', 'Undo'], ['Ctrl / ⌘ K', 'Command input'], ['F2', 'Edit a table cell']].map(([key, label]) => <div key={key}><kbd>{key}</kbd><span>{label}</span></div>)}</div><p className="micro">Single-key editing commands are active in the Model workspace and never while typing in a field. The left panel navigates spaces and groups. Edit selection is a worksheet for the selected objects only; its visibility is controlled by you and stays fixed when selection changes. Paste accepts tab-separated coordinate blocks as one edit.</p></section><div className="inline-note"><Icon name="info"/><span>Real 3D interaction and browser project/CAD workflows. Solver outputs are synthetic; native engine and manufacturer-model evaluation remain pending.</span></div></div>; }
function blankProjectFromBoxes(){return upgradeBoxes(createTwoShoeboxProject())}
function upgradeBoxes(project:Project){return {...project,sourceModels:[],sourceSpectra:[],customMaterials:[]}}
createRoot(document.getElementById('root')!).render(<ProjectProvider><PanelProvider><App /></PanelProvider></ProjectProvider>);
