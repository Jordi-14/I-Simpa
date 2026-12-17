from pathlib import Path
import copy
import json
import struct
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'src/workbench'))
from isimpa_workbench.wire_contract import (validate, ProtocolError, assert_command_context,
    resolve_request, accepts_page, verify_buffer, validate_page_values, assert_job_transition)

FIXTURE=Path(__file__).parent/'fixtures/wire-v1.json'

class WireContracts(unittest.TestCase):
    def setUp(self): self.f=json.loads(FIXTURE.read_text())
    def test_shared_messages(self):
        for v in self.f['validMessages']: validate(v)
        for case in self.f['invalidMessages']:
            with self.subTest(case=case['name']),self.assertRaises(ProtocolError):validate(case['value'])
    def test_recovered_outputs_require_explicit_unverified_exit_provenance(self):
        job=copy.deepcopy(self.f['job']);job['state']='interrupted';job['datasetIds']=['recovered-data']
        with self.assertRaises(ProtocolError):validate(job,'Job')
        job['failureCode']='exit_status_unverified'
        with self.assertRaises(ProtocolError):validate(job,'Job')
        job['capture']['provenance']['origin']='imported'
        validate(job,'Job')
        job['state']='failed'
        with self.assertRaises(ProtocolError):validate(job,'Job')
    def test_stale_context_and_session_document(self):
        assert_command_context(self.f['command'],self.f['context'])
        for field in ('revision','documentId','scenarioId','projectId'):
            other={**self.f['context'],field:8 if field=='revision' else 'other'}
            with self.subTest(field=field),self.assertRaises(ProtocolError) as error:assert_command_context(self.f['command'],other)
            self.assertEqual(error.exception.code,'stale_context')
    def test_cross_project_entity_rejected(self):
        self.f['command']['args']['surfaces'][0]['projectId']='other'
        with self.assertRaises(ProtocolError):assert_command_context(self.f['command'],self.f['context'])
    def test_selection_has_own_compare_and_swap_revision(self):
        c={**self.f['command'],'op':'selection.set','args':{'expectedSelectionRevision':2,'entities':[]}}
        assert_command_context(c,self.f['context'],2)
        with self.assertRaises(ProtocolError) as error:assert_command_context(c,self.f['context'],3)
        self.assertEqual(error.exception.code,'stale_selection')
    def test_resolve_preserves_input_and_checks_capability_version(self):
        before=copy.deepcopy(self.f['request']);resolved=resolve_request(before,[self.f['capability']],{'receiver-1':'point'});self.assertEqual(resolved,self.f['capture']['effectiveMethods']);self.assertEqual(before,self.f['request'])
        before['methods'][0]['capabilityVersion']='obsolete'
        with self.assertRaises(ProtocolError):resolve_request(before,[self.f['capability']],{'receiver-1':'point'})
    def test_union_selection_and_effective_subsets(self):
        r=self.f['request'];cap=self.f['capability'];other=copy.deepcopy(cap);other['capabilityId']='other-cap';other['frequencies']['axis']['bands']=[{**cap['frequencies']['axis']['bands'][0],'id':'band-other'}]
        r['requestedBandIds'].append('band-other');r['methods'].append({**copy.deepcopy(r['methods'][0]),'configurationId':'configuration-2','capabilityId':'other-cap'})
        resolved=resolve_request(r,[cap,other],{'receiver-1':'point'});self.assertEqual(resolved[0]['excludedBandIds'],['band-other']);self.assertEqual(resolved[1]['excludedBandIds'],['band-1000'])
        r['requestedBandIds'].append('band-unsupported')
        with self.assertRaises(ProtocolError):resolve_request(r,[cap,other],{'receiver-1':'point'})
    def test_unavailable_method_and_output_do_not_fallback(self):
        for target in ('method','output'):
            c=copy.deepcopy(self.f['capability']);(c if target=='method' else c['outputs'][0])['availability']='unavailable'
            with self.subTest(target=target),self.assertRaises(ProtocolError):resolve_request(self.f['request'],[c],{'receiver-1':'point'})
    def test_conflicting_band_definitions_cannot_share_an_identity(self):
        cap=copy.deepcopy(self.f['capability']);cap['capabilityId']='other-cap';cap['frequencies']['axis']['convention']['basis']='base2'
        self.f['request']['methods'].append({**copy.deepcopy(self.f['request']['methods'][0]),'configurationId':'configuration-2','capabilityId':'other-cap'})
        with self.assertRaises(ProtocolError):resolve_request(self.f['request'],[self.f['capability'],cap],{'receiver-1':'point'})
    def test_material_command_rejects_wrong_entity_kinds(self):
        self.f['command']['args']['material']['kind']='source'
        with self.assertRaises(ProtocolError):assert_command_context(self.f['command'],self.f['context'])
    def test_point_and_mapping_scopes_remain_distinct(self):
        cap=self.f['capability'];cap['outputs'].append({'outputId':'surface_levels','label':'Fixture surface result','representation':'scalar_band','receiverDomain':'surface_samples','availability':'available','reason':None})
        method=self.f['request']['methods'][0];method['outputIds'].append('surface_levels');method['receiverIds'].append('mapping-1')
        resolved=resolve_request(self.f['request'],[cap],{'receiver-1':'point','mapping-1':'surface_samples'})
        self.assertEqual(resolved[0]['outputScopes'][0]['receiverIds'],['receiver-1']);self.assertEqual(resolved[0]['outputScopes'][1]['receiverIds'],['mapping-1'])
        with self.assertRaises(ProtocolError):resolve_request(self.f['request'],[cap],{'receiver-1':'point'})
    def test_unknown_settings_rejected(self):
        self.f['request']['methods'][0]['settings']=[{'key':'invented','value':1}]
        with self.assertRaises(ProtocolError):resolve_request(self.f['request'],[self.f['capability']],{'receiver-1':'point'})
    def test_capture_is_exact_not_a_live_recipe(self):
        c=self.f['capture'];validate(c,'RunCapture');c['effectiveMethods'][0]['sourceIds']=[]
        with self.assertRaises(ProtocolError):validate(c,'RunCapture')
    def test_invalid_frequency_definition_and_claim_rejected(self):
        axis=copy.deepcopy(self.f['dataset']['bandAxis']);axis['bands'][0]['lowerHz']=2000
        with self.assertRaises(ProtocolError):validate(axis,'BandAxis')
        axis=self.f['dataset']['bandAxis'];axis['bands'][0]['centreHz']=None;axis['convention']['evidence']='qualified'
        with self.assertRaises(ProtocolError):validate(axis,'BandAxis')
    def test_no_nan_or_fake_zero_for_missing_samples(self):
        for value in (float('nan'),float('inf'),0):
            page=copy.deepcopy(self.f['page']);page['values'][1]=value
            with self.subTest(value=value),self.assertRaises(ProtocolError):validate(page,'ResultPage')
    def test_stale_pages_are_discarded(self):
        page=self.f['page'];query={k:page[k] for k in ('datasetId','runId','queryId','generation','bandId')};self.assertTrue(accepts_page(page,query))
        for key in query:
            other={**query,key:4 if key=='generation' else 'other'};self.assertFalse(accepts_page(page,other))
    def test_energy_cannot_be_pressure_or_negative(self):
        validate(self.f['dataset'],'Dataset');page=self.f['page'];page['values'][0]=-1
        with self.assertRaises(ProtocolError):validate_page_values(page,self.f['dataset'])
        self.f['dataset']['kind']='pressure_time';self.f['dataset']['quantity']['unit']='Pa';validate_page_values(page,self.f['dataset'])
        self.f['dataset']['imaginary']=self.f['buffer']
        with self.assertRaises(ProtocolError):validate(self.f['dataset'],'Dataset')
    def test_binary_integrity_and_shape(self):
        data=struct.pack('<dd',1,.5);verify_buffer(data,self.f['buffer'])
        with self.assertRaises(ProtocolError):verify_buffer(data[:-1],self.f['buffer'])
        self.f['buffer']['shape']=[4,1]
        with self.assertRaises(ProtocolError):verify_buffer(data,self.f['buffer'])
    def test_job_publication_and_terminal_states(self):
        assert_job_transition('running','postprocessing');assert_job_transition('postprocessing','succeeded');assert_job_transition('cancelling','interrupted')
        for a,b in [('succeeded','running'),('cancelled','succeeded'),('running','succeeded'),('unknown','failed')]:
            with self.subTest(a=a,b=b),self.assertRaises(ProtocolError):assert_job_transition(a,b)
        self.f['job']['datasetIds']=['dataset-1']
        with self.assertRaises(ProtocolError):validate(self.f['job'],'Job')

if __name__=='__main__':unittest.main()


class SchemaTextIdentityTests(unittest.TestCase):
    def test_windows_and_posix_schema_text_have_the_same_identity(self):
        from isimpa_workbench.wire_contract import schema_fingerprint
        raw = (Path(__file__).resolve().parents[2] / 'src/workbench/isimpa_workbench/schemas/workbench-wire-v1.schema.json').read_bytes().replace(b'\r\n', b'\n')
        self.assertEqual(schema_fingerprint(raw), schema_fingerprint(raw.replace(b'\n', b'\r\n')))
        self.assertNotEqual(schema_fingerprint(raw), schema_fingerprint(raw.replace(b'"isimpa.workbench/1"', b'"isimpa.workbench/2"')))
