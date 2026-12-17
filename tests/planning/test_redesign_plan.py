"""Planning invariants: these tests do not qualify software or acoustics."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('redesign_validator',ROOT/'scripts/validate_redesign_plan.py')
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)

class PlanConsistencyTests(unittest.TestCase):
    def setUp(self):
        self.ledger=json.loads((ROOT/'Docs/redesign/tasks.yaml').read_text())
        self.tasks={task['id']:task for task in self.ledger['tasks']}
        self.gates=self.ledger['qualification_gates']
        self.text=(ROOT/'Docs/redesign/plan.md').read_text()

    def test_actual_reconciliation_and_history(self):
        report=v.validate(self.ledger,self.text)
        self.assertEqual(report['errors'],[])
        self.assertEqual(report['work_packages'],70)
        self.assertEqual(report['qualification_gates'],{'FP-01':'pending'})
        # Execution advances the current states while the original evidence
        # prefixes and frozen reconciliation records remain available.
        for source in self.ledger['reconciliation_inputs']:
            snapshot=json.loads((ROOT/source).read_text())
            for ident,record in snapshot['original_records'].items():
                current=self.tasks[ident]
                self.assertEqual(current['base_commit'],record['base_commit'])
                prefix=current['validation'][:record['validation_count']]
                digest=hashlib.sha256(json.dumps(prefix,sort_keys=True).encode()).hexdigest()
                self.assertEqual(digest,record['validation_sha256'])
            introduced=snapshot.get('new_task_ids',[f'S{n:02}' for n in range(15)]+[f'U{n:02}' for n in range(5)])
            self.assertTrue(set(introduced) <= set(self.tasks))

    def test_explicit_historical_audit_checks_the_frozen_state(self):
        ledger=copy.deepcopy(self.ledger)
        next(t for t in ledger['tasks'] if t['id']=='A01')['state']='pending'
        errors=v.validate(ledger,self.text,reconciliation_audit=True)['errors']
        self.assertTrue(any('A01 preserved state' in error for error in errors))

    def test_statistical_start_has_no_hybrid_prerequisite(self):
        parent=self.tasks['S16'];early=parent['stages'][0]
        self.assertFalse({'S05','S08','S10'} & set(parent['dependencies']+early['dependencies']))
        completion=v.graph_for(self.tasks,set(),self.gates)
        self.assertTrue({'S08','S10'} <= v.ancestors(completion,'S16-C'))
        self.assertTrue({'S16-A','S16-B','S16-C'} <= set(completion['S16']))

    def test_partial_stages_cannot_close_parent(self):
        tasks=copy.deepcopy(self.tasks);tasks['S16']['state']='complete'
        self.assertIn('S16 cannot complete before all acceptance stages',v.completion_problems(tasks,self.gates))

    def test_completed_late_stage_requires_real_prerequisites(self):
        tasks=copy.deepcopy(self.tasks);tasks['S16']['stages'][2]['state']='complete'
        errors=v.completion_problems(tasks,self.gates)
        self.assertIn('S16-C requires completed S08',errors)
        self.assertIn('S16-C requires completed S10',errors)

    def test_pressure_gate_cannot_be_bypassed_by_production(self):
        tasks=copy.deepcopy(self.tasks);tasks['S21']['state']='in_progress'
        self.assertIn('S21 production requires passed FP-01',v.completion_problems(tasks,self.gates))

    def test_self_validating_gate_would_create_cycle(self):
        gates=copy.deepcopy(self.gates);gates['FP-01']['dependencies']=['S21']
        _,cycles=v.graph_problems(v.graph_for(self.tasks,set(),gates))
        self.assertTrue(cycles)

    def test_missing_stage_dependency_is_detected(self):
        tasks=copy.deepcopy(self.tasks);tasks['S16']['stages'][0]['dependencies'].append('S99')
        missing,_=v.graph_problems(v.graph_for(tasks,set(),self.gates))
        self.assertIn(('S16-A','S99'),missing)

    def test_native_release_is_independent_of_late_science(self):
        graph=v.graph_for(self.tasks,{'Q0'},self.gates)
        ancestors=v.ancestors(graph,'R03')
        self.assertNotIn('FP-01',ancestors)
        self.assertFalse(ancestors & {f'S{n:02}' for n in range(3,24)})

    def test_manufacturer_exchange_only_gates_claimed_scope(self):
        all_scopes=set(self.ledger['release_milestones'])
        physical=v.graph_for(self.tasks,all_scopes-{'QS'},self.gates)
        exchange=v.graph_for(self.tasks,all_scopes,self.gates)
        self.assertNotIn('S19',v.ancestors(physical,'R03'))
        self.assertIn('S19',v.ancestors(exchange,'R03'))

    def test_stage_tokens_are_not_parsed_as_parent_dependencies(self):
        self.assertEqual(v.parse_dependencies('S16-A, S05, FP-01'),['S05'])
        self.assertEqual(v.parse_dependencies('S15–S18'),['S15','S16','S17','S18'])

    def test_a_declared_gate_pass_needs_actual_records(self):
        ledger=copy.deepcopy(self.ledger);ledger['qualification_gates']['FP-01']['state']='passed'
        errors=v.validate(ledger,self.text)['errors']
        self.assertTrue(any('explicit decision record' in error for error in errors))
        self.assertTrue(any('independent evidence and scientific review' in error for error in errors))

if __name__=='__main__':unittest.main()
