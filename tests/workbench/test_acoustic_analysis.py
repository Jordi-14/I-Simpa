import math
import unittest
from isimpa_workbench.acoustic_analysis import analyse, P0_SQUARED


class AcousticAnalysisTests(unittest.TestCase):
    def test_exponential_has_known_reverberation_and_clarity(self):
        dt=.001;rate=6*math.log(10);values=[math.exp(-rate*i*dt) for i in range(3000)]
        result=analyse(values,dt,'Energetic');metrics={m['id']:m for m in result['metrics']}
        for key in ('edt','t20','t30'):
            self.assertAlmostEqual(metrics[key]['value'],1,places=4)
            self.assertGreater(metrics[key]['rSquared'],.99999)
        for key,bound in [('c50',.05),('c80',.08)]:
            self.assertAlmostEqual(metrics[key]['value'],10*math.log10(math.exp(rate*bound)-1),places=4)

    def test_direct_field_response_does_not_infer_reverberant_parameters(self):
        values=[math.exp(-6*math.log(10)*i*.001) for i in range(3000)]
        result=analyse(values,.001,'Energetic',direct=True)
        self.assertEqual(result['metrics'][0]['label'],'Direct SPL')
        self.assertIsNotNone(result['metrics'][0]['value'])
        self.assertTrue(all(m['value'] is None for m in result['metrics'][1:]))

    def test_spl_is_sum_of_native_pressure_squared_without_extra_dt(self):
        result=analyse([P0_SQUARED]*100,.001)
        self.assertAlmostEqual(result['metrics'][0]['value'],20)

    def test_sparse_random_tail_does_not_invent_rt(self):
        result=analyse([1,.5,0,.1,0,0,.02]+[0]*793,.01,'Random')
        self.assertEqual(result['durationS'],8)
        self.assertIsNone(result['schroederDb'][-1])
        for metric in result['metrics'][1:4]:
            self.assertIsNone(metric['value']);self.assertTrue(metric['reason'])

    def test_truncated_decay_is_flagged_and_rt_unavailable(self):
        result=analyse([math.exp(-.5*i*.01) for i in range(100)],.01,'Energetic')
        self.assertEqual(result['metrics'][0]['status'],'caution')
        self.assertTrue(all(m['value'] is None for m in result['metrics'][1:]))

    def test_missing_values_do_not_acquire_integrated_energy(self):
        result=analyse([1,None,.2]+[0]*100,.001)
        self.assertTrue(all(m['value'] is None for m in result['metrics']))

    def test_delayed_onset_does_not_bias_fit(self):
        values=[math.exp(-6*math.log(10)*i*.001) for i in range(3000)]
        a,b=analyse(values,.001),analyse([0]*100+values,.001)
        for i in (1,2,3):self.assertAlmostEqual(a['metrics'][i]['value'],b['metrics'][i]['value'],places=6)
