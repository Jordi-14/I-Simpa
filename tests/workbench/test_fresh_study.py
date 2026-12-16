from pathlib import Path
import tempfile
import shutil
import math
import time
import unittest
from isimpa_workbench.model import ProjectDocument
from isimpa_workbench.contracts import EntityKind,ValidationError
from isimpa_workbench.fresh_preparation import export_config,prepare_fresh
from isimpa_workbench.native_edit import clone_material,update_entity
from isimpa_workbench.execution import JobSupervisor
from isimpa_workbench.results import read_gabe,read_csbin

ROOT=Path(__file__).resolve().parents[2]
PROJECT=ROOT/'src/isimpa/resources/doc/tutorial/tutorial 1/tutorial_1.proj'
ENGINE=ROOT/'build/legacy/src/spps/spps';MESHER=ROOT/'build/legacy/src/tetgen/tetgen'


class FreshStudyTests(unittest.TestCase):
    def setUp(self):self.doc=ProjectDocument.open(PROJECT)

    def test_library_copy_edit_undo_and_save_reopen(self):
        d=self.doc;original=next(m for m in d.materials() if m.label=='10% absorbing')
        with self.assertRaises(ValidationError):update_entity(d,original.ref,{'1000.absorb':.4})
        eid=clone_material(d,original.ref,'Review material');ref=d.entity(eid).ref
        update_entity(d,ref,{'1000.absorb':.4,'1000.diffusion':.25,'1000.loi':'2'})
        before=d.project_xml()
        with self.assertRaises(ValidationError):update_entity(d,ref,{'1000.absorb':.2,'125.absorb':1.2})
        self.assertEqual(before,d.project_xml())
        d.commands.undo();self.assertAlmostEqual(d.entity(eid).properties['1000.absorb'].value,.1)
        d.commands.redo()
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'copy.proj';d.write_recovery(path);reopened=ProjectDocument.open(path)
            self.assertEqual(reopened.entity(eid).label,'Review material')
            self.assertEqual(reopened.entity(eid).properties['1000.absorb'].value,.4)

    def test_source_power_and_receiver_position_export_from_current_values(self):
        d=self.doc;s=d.entities(EntityKind.SOURCE)[0];r=d.entities(EntityKind.POINT_RECEIVER)[0]
        before=export_config(d)[0].find('sources/source/bfreq[@freq="1000"]');level=float(before.get('db'))
        update_entity(d,s.ref,{'spectrum.cumul.lw':86,'delay':.02,'position.x':3.2})
        update_entity(d,r.ref,{'position.x':1.3,'position.y':1.4})
        root=export_config(d)[0]
        self.assertAlmostEqual(float(root.find('sources/source/bfreq[@freq="1000"]').get('db'))-level,6,places=5)
        self.assertAlmostEqual(d.entity(s.ref).properties['spectrum.1000.db'].value,
                               float(root.find('sources/source/bfreq[@freq="1000"]').get('db')),places=6)
        self.assertEqual(root.find('sources/source').get('x'),'3.2')
        self.assertEqual(root.find('recepteursp/recepteur_ponctuel').get('x'),'1.3')

    @unittest.skipUnless(ENGINE.is_file() and MESHER.is_file(),'Native executables required')
    def test_fresh_mesh_without_any_historical_results_and_absolute_direct_field(self):
        d=self.doc
        # Deliberately remove every report member: preparation must not consult recipes.
        d._members={k:v for k,v in d._members.items() if '/report/' not in k}
        method=next(e for e in d.entities(EntityKind.METHOD) if d.node_for(e.ref.entity_id).tag=='spps')
        d.configure_method(method.ref,{'nbparticules':100000,'duree_simulation':.1,'pasdetemps':.001,'random_seed':42,
                                    **{k:k=='bands.1000' for k in method.properties if k.startswith('bands.')}})
        d.set_property([method.ref],'direct_calc',True);d.set_property([method.ref],'abs_atmo_calc',False)
        with tempfile.TemporaryDirectory() as t:
            snapshot,stages=prepare_fresh(d,ENGINE,Path(t),MESHER)
            supervisor=JobSupervisor(Path(t));self.addCleanup(supervisor.close);supervisor.submit(snapshot,stages)
            deadline=time.monotonic()+60
            while supervisor.state(snapshot.run_id).value not in ('succeeded','failed') and time.monotonic()<deadline:time.sleep(.05)
            self.assertEqual(supervisor.state(snapshot.run_id).value,'succeeded',supervisor.drain_events())
            config=export_config(d)[0];source=config.find('sources/source');lw=float(source.find('bfreq[@freq="1000"]').get('db'))
            for path in snapshot.directory.rglob('Sound level.recp'):
                raw=read_gabe(path);column=next(c for c in raw.columns if c.label=='1000 Hz');total=sum(column.values)
                if total<=0:
                    diagnostic=ROOT/'build/failed-direct-smoke'/snapshot.run_id
                    diagnostic.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copytree(snapshot.directory,diagnostic)
                self.assertGreater(total,0,f'No direct energy at {path.parent.name}; captured inputs/logs: build/failed-direct-smoke/{snapshot.run_id}')
                observed=10*math.log10(total/(20e-6)**2)
                receiver=next(n for n in config.findall('recepteursp/recepteur_ponctuel') if n.get('name')==path.parent.name)
                distance=math.sqrt(sum((float(source.get(a))-float(receiver.get(a)))**2 for a in 'xyz'))
                expected=10*math.log10((1e-12*10**(lw/10)*1.204*343.2/(4*math.pi*distance**2))/(20e-6)**2)
                self.assertAlmostEqual(observed,expected,delta=1.0)
            maps=list(snapshot.directory.rglob('Sound level.csbin'));self.assertTrue(maps)
            self.assertTrue(read_csbin(maps[0]).faces)
            mapped=read_csbin(maps[0]);area=0.
            for face in mapped.faces:
                self.assertEqual(len(set(face.vertices)),3,'Native triangle indices must remain int32 on LP64')
                a,b,c=[mapped.nodes[i] for i in face.vertices];u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
                area+=math.sqrt(sum(x*x for x in (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])))/2
            self.assertAlmostEqual(area,60,places=4)
