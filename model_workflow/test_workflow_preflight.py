import unittest
from unittest.mock import patch
from .workflow_v2 import prepare


class PreflightTests(unittest.TestCase):
    def test_stopped_services_do_not_collect(self):
        with patch('platform_lab.laboratory.command',return_value={'returncode':0,'stdout':''}), patch('model_workflow.workflow_v2.prepare_original') as collect:
            with self.assertRaisesRegex(RuntimeError,'redis'):
                prepare('unused')
            collect.assert_not_called()

    def test_running_services_continue(self):
        with patch('platform_lab.laboratory.command',return_value={'returncode':0,'stdout':'vote\nredis\nworker\ndb\nresult\n'}), patch('model_workflow.workflow_v2.prepare_original',return_value={'prepared':True}) as collect:
            self.assertEqual(prepare('unused'),{'prepared':True})
            collect.assert_called_once()
