"""Initial supported acoustic DXF intake; revised geometry is not silently replaced."""
from .cad_layout import parse_layout,records,apply_layout
from .authoring import geometry_diagnostics,install_geometry
from .contracts import ValidationError
from .receiving_domains import normalise_receiving_areas

CODES={6:'m',4:'mm',5:'cm',2:'ft',1:'in'}
def declared_units(data):
 lines=data.decode('utf-8-sig',errors='replace').splitlines()
 for i in range(0,len(lines)-3,2):
  if lines[i].strip()=='9' and lines[i+1].strip()=='$INSUNITS' and lines[i+2].strip()=='70':
   try:return CODES.get(int(lines[i+3]))
   except ValueError:return None
 return None

def preview_geometry(doc,data,units='from_file'):
 if doc.geometry().faces:raise ValidationError('Initial room import requires an empty project. Use New project; replacing existing geometry needs reconciliation.')
 effective=declared_units(data) if units=='from_file' else units
 if effective is None:raise ValidationError('The drawing does not declare supported units. Select its units before importing.')
 layout=parse_layout(data,effective)
 if not layout['boundaries']:raise ValidationError('The drawing has no supported active room faces')
 polygons=[{**a,'name':a['layer']+' · '+a['handle']} for a in layout['boundaries']];diag=geometry_diagnostics(polygons)
 areas,joined,_=normalise_receiving_areas(layout['areas'])
 return layout,{'sourceSha256':layout['sha256'],'units':effective,'diagnostics':diag,'groups':sorted({a['layer'] for a in polygons}),'receivingAreas':len(areas),'rawReceivingAreas':len(layout['areas']),'triangularAreasMerged':len(joined)}

def apply_geometry(doc,data,units='from_file'):
 layout,report=preview_geometry(doc,data,units);polygons=[{**a,'name':a['layer']+' · '+a['handle']} for a in layout['boundaries']]
 with doc.commands.transaction('Import room and receiving areas'):
  install_geometry(doc,polygons,data)
  if layout['areas']:apply_layout(doc,data,parsed_layout=layout)
 return report
