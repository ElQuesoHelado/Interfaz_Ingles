"""Policy and lifecycle checks; no camera and no claims of human accuracy."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np

from capture_fixture import training_fixture
from engine import Engine
from lingua_gaze.calibration import ProfileStore
from lingua_gaze.common import AdaptiveFilter, FILTER_CONFIG, TRAIN_POINTS, model_filter_configuration
from lingua_gaze.projection import fit_candidates
from lingua_gaze.tuning import (FILTER_POLICY, fit_pipeline, oof_stream, response_check, select_filter)


class PersonalFilterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.routine=training_fixture()
        cls.model,cls.candidates=fit_pipeline(cls.routine.training,cls.routine.training_stream)

    def test_selection_improves_fixture_within_error_and_response_constraints(self):
        selection=self.model['filter_selection']
        self.assertEqual(selection['status'],'personalized')
        self.assertLess(selection['selected']['metrics']['jitter_px'],selection['baseline']['metrics']['jitter_px'])
        self.assertLessEqual(selection['selected']['metrics']['median_px'],selection['baseline']['metrics']['median_px'])
        self.assertLessEqual(selection['selected']['response']['max_ms'],150)
        self.assertEqual(len(selection['candidates']),36)
        self.assertTrue(any(not candidate['response']['passed'] for candidate in selection['candidates']))

    def test_slow_filter_is_ineligible_and_no_trace_is_explicit(self):
        slow=dict(FILTER_CONFIG,min_cutoff=.5,beta=0.)
        response=response_check(slow,self.routine.training_stream)
        self.assertFalse(response['passed'])
        self.assertGreater(response['max_ms'],150)
        config,selection=select_filter(self.routine.training,[],self.model['kind'],(1920,1080))
        self.assertEqual(config,FILTER_CONFIG)
        self.assertEqual(selection['status'],'baseline_no_trace')
        with patch('lingua_gaze.tuning.response_check',return_value=dict(passed=False,max_ms=300.)):
            config,selection=select_filter(self.routine.training,self.routine.training_stream,self.model['kind'],(1920,1080))
        self.assertEqual(config,FILTER_CONFIG)
        self.assertEqual(selection['status'],'baseline_no_eligible')

    def test_fixation_candidates_cannot_worsen_previous_personal_error(self):
        selection=self.model['filter_selection']
        reference=selection['one_euro_reference']['metrics']['median_px']
        fixation=[c for c in selection['candidates'] if c['configuration'].get('kind')=='fixation-v1']
        self.assertEqual(len(fixation),12)
        for candidate in fixation:
            if candidate['eligible']:
                self.assertLessEqual(candidate['metrics']['median_px'],reference+1e-9)
                self.assertTrue(candidate['response']['passed'])

    def test_better_jitter_cannot_override_worse_error(self):
        baseline=dict(median_px=10.,p90_px=12.,jitter_px=20.)
        worse=dict(median_px=11.,p90_px=12.,jitter_px=1.)
        with patch('lingua_gaze.tuning.stream_metrics',side_effect=[baseline]+[worse]*36), patch(
                'lingua_gaze.tuning.response_check',return_value=dict(passed=True,max_ms=100.)):
            config,selection=select_filter(self.routine.training,self.routine.training_stream,self.model['kind'],(1920,1080))
        self.assertEqual(config,FILTER_CONFIG)
        self.assertEqual(selection['status'],'baseline_no_eligible')

    def test_training_trace_preserves_rejected_and_transition_frames(self):
        r=self.routine
        self.assertEqual(len(r.training),16)
        self.assertGreater(len(r.training_stream),sum(len(row['samples']) for row in r.training))
        stream=oof_stream(r.training,r.training_stream,self.model['kind'],(1920,1080))
        self.assertTrue(any(not e['collected'] and e['raw'] is not None for e in stream))
        missing=[e for i,e in enumerate(r.training_stream) if i!=next(i for i,e in enumerate(r.training_stream) if e['collected'])]
        with self.assertRaisesRegex(ValueError,'todas las muestras'):
            select_filter(r.training,missing,self.model['kind'],(1920,1080))

    def test_mapping_selection_sees_noise_hidden_by_identical_centres(self):
        from lingua_gaze.legacy.ray_v1_projection import fit_candidates as old_fit
        centres=np.array(TRAIN_POINTS)
        labels=np.repeat(centres,2,axis=0)
        groups=np.repeat(np.arange(16),2)
        points=labels+np.tile([[.02,.01],[-.02,-.01]],(16,1))
        _,old=old_fit(points,labels,groups)
        _,new=fit_candidates(points,labels,groups)
        self.assertLess(old[0]['cv_score'],1)
        self.assertGreater(new[0]['cv_jitter_px'],30)
        self.assertGreater(new[0]['cv_score'],old[0]['cv_score']+30)

    def test_profile_schema_two_retains_original_filter_without_rewriting(self):
        with tempfile.TemporaryDirectory() as directory:
            store=ProfileStore(directory)
            legacy=copy.deepcopy(self.model)
            legacy.pop('filter_configuration')
            legacy.pop('filter_selection')
            item=store.save('legacy',{},legacy,dict(passed=True),[])
            path=Path(directory)/f"{item['id']}.json"
            saved=json.loads(path.read_text())
            saved['schema']=2
            path.write_text(json.dumps(saved))
            original=path.read_bytes()
            loaded=store.all()[0]
            self.assertEqual(model_filter_configuration(loaded['model']),FILTER_CONFIG)
            self.assertEqual(path.read_bytes(),original)
            new=store.save('personal',{},self.model,dict(passed=True),[])
            self.assertEqual(new['schema'],4)
            self.assertEqual(next(p for p in store.all() if p['id']==new['id'])['model']['filter_configuration'],self.model['filter_configuration'])
            old_personal=copy.deepcopy(saved)
            old_personal.update(schema=3,model=dict(legacy,filter_configuration=dict(FILTER_CONFIG,min_cutoff=.8,beta=8.)))
            path.write_text(json.dumps(old_personal))
            original=path.read_bytes()
            loaded=next(p for p in store.all() if p['id']==saved['id'])
            self.assertEqual(model_filter_configuration(loaded['model']),old_personal['model']['filter_configuration'])
            self.assertEqual(path.read_bytes(),original)

    def test_cancel_failure_and_preview_restore_matching_filter(self):
        from lingua_gaze.session import Routine
        engine=Engine(lambda _:None)
        with tempfile.TemporaryDirectory() as directory:
            engine.store=ProfileStore(directory)
            old=copy.deepcopy(self.model)
            old['filter_configuration']=dict(FILTER_CONFIG,min_cutoff=.8,beta=8.)
            engine.model=old
            engine.context=dict(monitor_width=1920,monitor_height=1080)
            routine=Routine('calibrate',0)
            routine.phase='fitting'
            engine.routine=routine
            engine.previous=(old,None,True)
            engine.command(dict(command='fit_ready',routine=routine,model=self.model,candidates=[]))
            self.assertEqual(engine.filter.configuration,self.model['filter_configuration'])
            engine.cancel_routine()
            self.assertEqual(engine.filter.configuration,old['filter_configuration'])
            self.assertTrue(engine.verified)
            routine=Routine('calibrate',0)
            routine.begin_validation(self.model,1.)
            routine.validation=[dict(target=[.1,.1],attempts=12,predictions=[[.9,.9]]*12,filtered=[[.9,.9]]*12,latencies=[50]*12)]
            engine.routine=routine
            engine.previous=(old,None,True)
            engine.capture=object()
            engine.finish_routine()
            self.assertFalse(engine.verified)
            self.assertEqual(engine.filter.configuration,old['filter_configuration'])
            engine.command(dict(command='diagnostic_preview',value=True))
            self.assertEqual(engine.filter.configuration,self.model['filter_configuration'])
            engine.command(dict(command='diagnostic_preview',value=False))
            self.assertEqual(engine.filter.configuration,old['filter_configuration'])
            self.assertEqual(engine.store.all(),[])

    def test_real_fit_worker_enters_validation_with_selected_filter(self):
        import queue
        events=[]
        engine=Engine(events.append)
        engine.context=dict(monitor_width=1920,monitor_height=1080)
        engine.routine=training_fixture()
        engine.begin_fit()
        engine.fit_thread.join(timeout=5)
        self.assertFalse(engine.fit_thread.is_alive())
        while True:
            try:
                command=engine.commands.get_nowait()
            except queue.Empty:
                break
            engine.command(command)
        self.assertEqual(engine.routine.phase,'validate')
        self.assertEqual(len(engine.routine.points),9)
        self.assertIn('filter_selection',engine.routine.fit)
        self.assertEqual(engine.filter.configuration,engine.routine.fit['filter_configuration'])
        self.assertEqual(events[-1]['type'],'target')
        self.assertEqual(events[-1]['phase'],'validate')


if __name__=='__main__':
    unittest.main()
