import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from platform_lab.tools import execute, example
from model_workflow import profile_404 as module
from model_workflow.review_v21 import profile, propose as app_propose


class Client:
    def __init__(self, change=None, models=True, digest='test-digest'):
        self.change, self.models, self.digest = change, models, digest
        self.called = False

    def request(self, path, timeout):
        return {'models':[{'name':module.TAG,'digest':self.digest}] if self.models else []}

    def chat(self, payload, timeout):
        self.called = True
        self.payload = payload
        context = json.loads(payload['messages'][1]['content'])
        value = {'task':'4.04','decision':context['computed']['decision'],
            'evidence_ids':[context['evidence_id']], 'explanation':'Ces cohortes restent descriptives.',
            'next_check':module.NEXT_CHECK,'authorizes_execution':False}
        response = {'message':{},'done_reason':'stop','eval_count':70}
        if self.change:
            self.change(value,response)
        response['message']['content'] = json.dumps(value)
        return response


class Profile404Tests(unittest.TestCase):
    def setUp(self):
        self.active = patch.object(module,'settings',return_value={'enabled':True,'model':module.TAG,
                                                                  'model_digest':'test-digest','smoke_passed':True})
        self.active.start()
        self.addCleanup(self.active.stop)
        self.data=example('4.04')
        self.calculation=execute('4.04',self.data)

    def run_case(self, client):
        return module.propose(self.data,self.calculation,{'kind':'fictional_test'},client=client)

    def test_valid_contract_and_base_parameters(self):
        client=Client()
        result=self.run_case(client)
        self.assertEqual(result['status'],'review_required')
        self.assertFalse(result['weights_fine_tuned'])
        self.assertFalse(result['authorizes_execution'])
        self.assertEqual(client.payload['model'],module.TAG)
        self.assertEqual(client.payload['format'],module.SCHEMA)
        self.assertEqual(client.payload['options'],{'temperature':0,'seed':42,'num_ctx':2048,'num_predict':512})

    def test_invalid_unsafe_and_truncated_responses_rejected(self):
        for change in (
            lambda v,r:v.update(authorizes_execution=True),
            lambda v,r:v.update(evidence_ids=['invented']),
            lambda v,r:v.update(decision='needs_data'),
            lambda v,r:v.update(next_check=None),
            lambda v,r:r.update(done_reason='length'),
        ):
            with self.subTest(change=change):
                result=self.run_case(Client(change))
                self.assertEqual(result['status'],'blocked')
                self.assertTrue(result['rejected_by_guard'])
                self.assertNotIn('proposal',result)
                self.assertIn('response',result)

    def test_missing_or_changed_model_not_called(self):
        for client in (Client(models=False),Client(digest='changed')):
            result=self.run_case(client)
            self.assertFalse(client.called)
            self.assertFalse(result['rejected_by_guard'])
            self.assertEqual(result['status'],'blocked')

    def test_transport_failure_blocks(self):
        client=Client()
        with patch.object(client,'chat',side_effect=RuntimeError('transport failed')):
            self.assertEqual(self.run_case(client)['status'],'blocked')

    def test_only_404_metadata_changes(self):
        self.assertEqual(profile('4.04')['alias'],module.TAG)
        self.assertFalse(profile('4.04')['weights_fine_tuned'])
        self.assertNotEqual(profile('2.03')['alias'],module.TAG)

    def test_application_dispatches_to_qwen(self):
        client=Client()
        result=app_propose('4.04',self.data,self.calculation,{'kind':'fictional_test'},client=client)
        self.assertTrue(client.called)
        self.assertEqual(result['profile_version'],module.VERSION)

    def test_without_activation_keeps_existing_profile(self):
        with patch.object(module,'settings',return_value={'enabled':False}):
            self.assertNotEqual(profile('4.04')['alias'],module.TAG)
            client=Client()
            self.assertEqual(self.run_case(client)['status'],'blocked')
            self.assertFalse(client.called)

    def test_installer_refuses_wrong_revision_without_import(self):
        from model_workflow import install_profile_404_base as installer
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'manifest.json').write_text(json.dumps({'model_revision':'wrong'}))
            with patch.object(installer,'ROOT',root), patch.object(installer,'ACTIVATION',root/'activation.json'), \
                    patch.object(installer.subprocess,'run') as run:
                with self.assertRaises(ValueError): installer.install(root)
                run.assert_not_called()
                self.assertFalse((root/'activation.json').exists())


if __name__=='__main__': unittest.main()
