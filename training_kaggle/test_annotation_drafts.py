import copy
import unittest
from training_kaggle.draft_defects4j_annotations import draft


class AnnotationDraftTests(unittest.TestCase):
    def packet(self):
        return {'input':{'task':'fault_localization','tool_outputs':{'candidates':[
            {'file':'A.java','method':'run'}]},'evidence':[
            {'id':'E1','source':'local_reproduction','content':'--- T::test\nAssertionError'}]},
            'reference':{'patch_touched_files':['B.java']}}

    def test_reference_does_not_choose_candidate(self):
        packet=self.packet()
        other=copy.deepcopy(packet)
        other['reference']['patch_touched_files']=['Z.java']
        self.assertEqual(draft(packet),draft(other))
        self.assertEqual(draft(packet)['decision']['component'],'A.java')

    def test_multiple_files_produce_abstention(self):
        packet=self.packet()
        packet['input']['tool_outputs']['candidates'].append({'file':'B.java','method':'run'})
        answer=draft(packet)
        self.assertEqual(answer['status'],'insufficient_evidence')
        self.assertIsNone(answer['confidence'])
        self.assertIsNone(answer['decision'])
