"""Result definitions belong to an open document, even for reopened study copies."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_native_studies import call, create, definition, material, packet, ROOT, run
from isimpa_workbench.native_service import NativeService
from isimpa_workbench.native_study import ensure


class ResultDocumentContext(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.s=NativeService(Path(cls.tmp.name),ROOT/'build/legacy/src/spps/spps')
        cls.original,cls.job=run(cls.s,material(cls.s,create(cls.s),'20%'),.3)
        cls.run_id=cls.job['runId']
        cls.captured=copy.deepcopy(cls.job['capture']);cls.native_dataset_ids=cls.job['datasetIds'].copy()
        cls.raw_hashes={p:p.read_bytes() for p in cls.s.jobs[cls.run_id]['directory'].rglob('*') if p.is_file() and p.suffix in ('.recp','.csbin','.gap','.gabe')}
        cls.base=next(d for d in call(cls.s,'result.list',{'runId':cls.run_id},cls.original['context']) if d['kind']=='scalar_band')
        cls.original=call(cls.s,'workspace.apply',{'action':'derive-maps','ids':[cls.base['datasetId']],'format':'c50','bandHz':1000,'text':'{}'},cls.original['context'])
        treatment=call(cls.s,'scenario.duplicate',{'name':'Treatment'},cls.original['context'])
        treatment,cls.treatment_job=run(cls.s,material(cls.s,treatment,'30%'),.3)
        cls.treatment_scenario=treatment['context']['scenarioId']
        cls.treatment_base=next(d for d in call(cls.s,'result.list',{'runId':cls.treatment_job['runId']},treatment['context']) if d['kind']=='scalar_band')
        treatment=call(cls.s,'workspace.apply',{'action':'derive-maps','ids':[cls.treatment_base['datasetId']],'format':'c80','bandHz':1000},treatment['context'])
        cls.original=call(cls.s,'scenario.activate',{'scenarioId':cls.original['context']['scenarioId']},treatment['context'])
        saved=call(cls.s,'project.save',{},cls.original['context'])
        cls.reopened=call(cls.s,'project.open',{'assetId':saved['asset']['assetId']})

    @classmethod
    def tearDownClass(cls):
        cls.s.close();cls.tmp.cleanup()

    def test_explicit_and_legacy_reads_keep_reopened_derivation_options_separate(self):
        s=self.s;a=self.original;b=self.reopened
        self.assertNotEqual(a['context']['documentId'],b['context']['documentId'])
        self.assertEqual(a['context']['projectId'],b['context']['projectId'])
        self.assertEqual(a['context']['scenarioId'],b['context']['scenarioId'])
        options={'clarityMs':[45,50,80]}
        b=call(s,'workspace.apply',{'action':'derive-maps','ids':[self.base['datasetId']],'format':'c50','bandHz':1000,'text':json.dumps(options)},b['context'])
        type(self).reopened=b
        # A stale input revision is safe for immutable reads; document identity is not optional.
        def derived(context):
            return [d for d in call(s,'result.list',{'runId':self.run_id},context) if d['kind']=='scalar_band' and d['quantity']['quantityId'].startswith('derived.spps.c50.')]
        b_data=derived(self.reopened['context']|{'revision':0})
        self.assertTrue(any('45' in n for d in b_data for n in d['provenance']['notes'] if n.startswith('Settings:')))
        call(s,'project.activate',{'documentId':a['context']['documentId']})
        self.assertEqual([d['datasetId'] for d in b_data],[d['datasetId'] for d in derived(b['context'])])
        a_data=derived(a['context'])
        self.assertEqual(len(a_data),1)
        self.assertFalse(any('45' in n for d in a_data for n in d['provenance']['notes'] if n.startswith('Settings:')))
        self.assertEqual([d['datasetId'] for d in call(s,'result.list',{'runId':self.run_id}) if d['kind']=='scalar_band' and d['quantity']['quantityId'].startswith('derived.')],[d['datasetId'] for d in a_data])
        # Inspect/query/details address the same frozen capture after another document's read.
        target=next(d for d in b_data if d['datasetId'] not in {d['datasetId'] for d in a_data})
        inspected=call(s,'result.inspect',{'datasetId':target['datasetId'],'sampleIndex':0},b['context'])
        self.assertEqual(inspected['datasetId'],target['datasetId'])
        page=call(s,'result.query',{'datasetId':target['datasetId'],'runId':self.run_id,'queryId':'read-reopened','generation':1,'bandId':'band-1000','offset':0,'limit':10},b['context'])
        self.assertEqual(page['datasetId'],target['datasetId'])
        point=next(d for d in call(s,'result.list',{'runId':self.run_id},b['context']) if d['kind']=='energy_time')
        details=call(s,'result.details',{'datasetId':point['datasetId'],'runId':self.run_id,'generation':1,'bandId':'band-1000','options':options},b['context'])
        self.assertTrue(any(m['id']=='c_45' for m in details['metrics']))
        self.assertEqual(call(s,'result.context',{'runId':self.run_id},a['context'])['runId'],self.run_id)
        rejected=s.command(packet(s,'workspace.apply',{'action':'derive-maps','ids':[self.base['datasetId']],'format':'c80','bandHz':1000},b['context']|{'revision':0}))
        self.assertEqual(rejected['error']['code'],'stale_context')
        for p,data in self.raw_hashes.items():self.assertEqual(p.read_bytes(),data)
        self.assertEqual(s.jobs[self.run_id]['dto']['capture'],self.captured)
        self.assertEqual(s.jobs[self.run_id]['dto']['datasetIds'],self.native_dataset_ids)
        comparison={**definition(self.run_id,self.run_id),'quantityId':target['quantity']['quantityId'],'frequencySelection':{'kind':'single','hz':1000}}
        compared=call(s,'comparison.query',{'definition':comparison},b['context'])
        self.assertTrue(compared['referenceMap'])
        self.assertTrue(compared['alternativeMap'])
        self.assertFalse(call(s,'comparison.query',{'definition':comparison},a['context'])['referenceMap'])
        self.assertEqual(s.jobs[self.run_id]['dto']['datasetIds'],self.native_dataset_ids)
        self.assertEqual(s.document_for_capture(self.captured,captured=True),a['context']['documentId'])

    def test_result_reads_reject_a_different_project_and_raw_catalog_exports_stay_exact(self):
        s=self.s;a=self.original;b=self.reopened
        catalog=call(s,'workspace.query',{'area':'catalog'},b['context'])
        entry=next(r for r in catalog['rows'] if '.csbin' in str(r['values']))
        original_catalog=call(s,'workspace.query',{'area':'catalog'},a['context'])
        original_entry=next(r for r in original_catalog['rows'] if r['values'][3]==entry['values'][3])
        before=call(s,'workspace.query',{'area':'result-export','id':original_entry['id'],'format':'original'},a['context'])
        after=call(s,'workspace.query',{'area':'result-export','id':entry['id'],'format':'original'},b['context'])
        self.assertEqual(before['asset']['sha256'],after['asset']['sha256'])
        self.assertEqual(s.assets[before['asset']['assetId']].read_bytes(),s.assets[after['asset']['assetId']].read_bytes())
        foreign=create(s)
        for op,args in [('result.list',{'runId':self.run_id}),('result.context',{'runId':self.run_id}),('result.inspect',{'datasetId':self.base['datasetId'],'sampleIndex':0})]:
            rejected=s.command(packet(s,op,args,foreign['context']))
            self.assertEqual(rejected['error']['code'],'stale_context')
        self.assertTrue(call(s,'result.list',{'runId':self.run_id},b['context']))

    def test_same_study_scenario_reads_mutations_comparison_and_report_stay_in_copy(self):
        s=self.s;a=self.original;b=self.reopened;run_id=self.treatment_job['runId']
        b_owner=s.document_for_capture(self.treatment_job['capture'],b['context']['documentId'])
        a_owner=s.document_for_capture(self.treatment_job['capture'],a['context']['documentId'])
        self.assertNotEqual(a_owner,b_owner)
        self.assertEqual(s.documents[b_owner].scenario_id,self.treatment_scenario)
        b=call(s,'workspace.apply',{'action':'derive-maps','ids':[self.treatment_base['datasetId']],'format':'c80','bandHz':1000,'text':json.dumps({'clarityMs':[40,50,80]})},b['context'])
        type(self).reopened=b
        self.assertEqual(s.active_document_id,b['context']['documentId'])
        ds=call(s,'result.list',{'runId':run_id},b['context'])
        target=next(d for d in ds if any(n.startswith('Settings:') and '40' in n for n in d.get('provenance',{}).get('notes',[])))
        self.assertFalse(any(any(n.startswith('Settings:') and '40' in n for n in d.get('provenance',{}).get('notes',[])) for d in call(s,'result.list',{'runId':run_id},a['context'])))
        comparison={**definition(run_id,run_id),'quantityId':target['quantity']['quantityId'],'frequencySelection':{'kind':'single','hz':1000}}
        result=call(s,'comparison.query',{'definition':comparison},b['context'])
        self.assertTrue(result['referenceMap'])
        report={'id':'treatment-from-baseline','name':'Treatment report from Baseline view','comparison':comparison,'includeInputs':True,'includeValues':True,'notes':'','htmlSha256':None}
        call(s,'project.activate',{'documentId':a['context']['documentId']})
        b=call(s,'report.save',{'definition':report},b['context']);type(self).reopened=b
        stored=next(r for r in b['study']['reports'] if r['id']==report['id'])
        exported=call(s,'report.export',{'definition':stored},b['context'])
        html=s.assets[exported['assetId']].read_bytes()
        self.assertIn(b'Captured level maps',html)
        self.assertIn(target['quantity']['quantityId'].encode(),html)
        self.assertNotIn(b'Both captures must contain this result family',html)
        self.assertEqual(s.jobs[self.run_id]['dto']['capture'],self.captured)
        self.assertEqual(s.jobs[run_id]['dto']['capture'],self.treatment_job['capture'])

    def test_saved_report_export_uses_request_document_not_globally_active_copy(self):
        s=self.s;a=self.original;b=self.reopened
        spec={'id':'same-report','name':'Saved report','comparison':definition(self.run_id,self.run_id),'includeInputs':True,'includeValues':False,'notes':'same definition','htmlSha256':None}
        html_a=b'<!doctype html><title>Original exact report</title>'
        html_b=b'<!doctype html><title>Reopened exact report</title>'
        for p,data in [(a,html_a),(b,html_b)]:
            study=ensure(s,p['context']['documentId']);report={**spec,'htmlSha256':hashlib.sha256(data).hexdigest()};study.reports=[report];study.report_assets={spec['id']:data}
        call(s,'project.activate',{'documentId':a['context']['documentId']})
        with patch('isimpa_workbench.native_reporting.render',side_effect=AssertionError('A saved report must not regenerate')):
            exported=call(s,'report.export',{'definition':ensure(s,b['context']['documentId']).reports[0]},b['context'])
        self.assertEqual(s.assets[exported['assetId']].read_bytes(),html_b)
        self.assertEqual(ensure(s,a['context']['documentId']).report_assets[spec['id']],html_a)


if __name__=='__main__':unittest.main()
