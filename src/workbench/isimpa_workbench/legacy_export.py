"""An explicit core-input compatibility profile; never disguises clipped domains."""
import json,math
from .model import NS
from .contracts import EntityKind
from .mapping_polygon import cover_rectangle
WB='{'+NS+'}'
def compatibility(doc):
 blockers=[];warnings=[]
 from .native_workspace import retained
 if retained(doc,'boundary-roles',{}):blockers.append('Explicit air/solid boundary roles require .isimpa; the legacy application cannot retain their air-domain meaning.')
 else:
  from .native_air import classify
  if any(s['role']=='solid' for s in classify(doc)[1]):blockers.append('Solid-obstacle air domains require .isimpa; legacy preparation could fill their interior as air.')
 material_keys={material.native_key for material in doc.materials()}
 for surface in doc.entities(EntityKind.SURFACE):
  material=doc.node_for(surface.ref.entity_id).find("p[@name='idmat']")
  if material is None or material.get('value') not in material_keys:blockers.append(surface.label+': assign a material before legacy export.')
 if any(n.get(WB+'geometry_reference_unresolved') for n in doc.root.iter()):blockers.append('Unresolved geometry bindings require review before legacy export.')
 study=getattr(doc,'_native_study',None)
 if study and (len(study.scenarios)>1 or study.comparisons or study.reports):blockers.append('A multi-scenario comparison study requires .isimpa; the legacy profile cannot retain its scenarios/reports.')
 if any(n.get(WB+'region_triangles') for n in doc.root.iter()):blockers.append('Detached or transformed region geometry requires .isimpa; the legacy application cannot retain its independent boundary definition.')
 if any(n.get(WB+'surface_enabled')=='0' for n in doc.root.iter()):blockers.append('Disabled acoustic boundaries require .isimpa; the legacy application would include them again.')
 if any(n.get(WB+'source_processing') for n in doc.root.iter()):blockers.append('Calibrated source processing and signal routing require .isimpa; legacy export would lose their meaning.')
 if any('coherent-early'in k for k in doc.archive_members()):blockers.append('First-order boundary models and paths require .isimpa.')
 if doc.read_only:blockers.append('The project uses unsupported document semantics and is read-only.')
 for e in doc.entities(EntityKind.SURFACE_RECEIVER):
  n=doc.node_for(e.ref.entity_id);raw=n.get(WB+'mapping_polygon')
  if n.get(WB+'sampling_estimator')=='spps-polygon-area-v1':blockers.append(e.label+': polygon-aware sampling v1 requires .isimpa; the legacy application cannot retain its measurement definition.')
  if json.loads(n.get(WB+'mapping_holes','[]')):blockers.append(e.label+': exclusion holes require .isimpa and cannot be represented by the legacy covering rectangle.')
  if not raw:continue
  polygon=json.loads(raw);a,b,c=cover_rectangle(polygon);d=[a[i]+c[i]-b[i] for i in range(3)];cover=[a,b,c,d]
  if len(polygon)!=4 or any(min(sum((p[i]-q[i])**2 for i in range(3)) for q in cover)>1e-10 for p in polygon):blockers.append(e.label+': the receiving polygon cannot be represented by its legacy covering rectangle without changing the sampling footprint.')
 from .calculation_scope import current,actors
 if current(doc)!=actors(doc):blockers.append('Calculation-only source/receiver exclusions are not supported by the legacy application. Include all Model-active objects before exporting this profile.')
 if any(n.get(WB+'group_path') or n.get(WB+'source_areas') for n in doc.root.iter()):warnings.append('Workbench grouping/lineage metadata is retained as extension data. Stock I-Simpa editing may discard it; keep the .isimpa master.')
 warnings.append('This export profile covers supported legacy acoustic inputs and retained raw assets, not a guaranteed modern-study edit/resave round trip through the stock GUI.')
 return {'profile':'legacy_1_4_core_inputs','compatible':not blockers,'blockers':blockers,'warnings':warnings}
