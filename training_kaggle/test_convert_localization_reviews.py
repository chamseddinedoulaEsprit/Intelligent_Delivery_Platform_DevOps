"""Admission gate checks using ephemeral, explicitly synthetic fixtures."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from training_kaggle.convert_localization_reviews import convert
from training_kaggle.localization_contract import inspect
from training_kaggle.train_qlora import encode
from training_kaggle.curate_localization_context import is_trace_signature
from training_kaggle.build_localization_review_app import build as build_review_app


ROOT=Path(__file__).resolve().parent/'datasets'


def first_row(path):
    return json.loads(Path(path).read_text(encoding='utf-8').splitlines()[0])


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.source=[]
        for split,source in [('train',ROOT/'localization-answer-review-v2/review_packets.jsonl'),
                             ('validation',ROOT/'localization-validation-answer-review-v3/review_packets.jsonl')]:
            row=first_row(source)
            packets=self.root/(split+'-packets.jsonl')
            packets.write_text(json.dumps(row,ensure_ascii=False)+'\n',encoding='utf-8')
            decision={'source_packets_sha256':hashlib.sha256(packets.read_bytes()).hexdigest(),
                'decisions':[{'sample_id':row['sample_id'],'input_sha256':row['input_sha256'],
                    'status':'approved','response':row['candidate_answer'],
                    'reviewer':'UNIT_TEST_FIXTURE','reviewed_at':'2026-10-09T00:00:00Z',
                    'justification':'Ephemeral unit fixture only','license_review':'approved',
                    'privacy_review':'approved','support_label':(
                        'SUPPORTED' if row['candidate_answer']['status']=='candidate' else 'INSUFFICIENT_EVIDENCE')}]}
            decisions=self.root/(split+'-decisions.json')
            decisions.write_text(json.dumps(decision),encoding='utf-8')
            self.source.extend([packets,decisions])

    def run_convert(self):
        return convert(*self.source,self.root/'out')

    def test_valid_ephemeral_fixture(self):
        report=self.run_convert()
        self.assertEqual((report['train_rows'],report['validation_rows']),(1,1))
        self.assertEqual(len(inspect(self.root/'out')['train']),1)

    def test_stale_source_rejected(self):
        with self.source[0].open('a',encoding='utf-8') as f:f.write(' ')
        with self.assertRaisesRegex(ValueError,'Stale train decision'):self.run_convert()

    def test_stale_input_rejected(self):
        p=self.source[1];data=json.loads(p.read_text());data['decisions'][0]['input_sha256']='wrong'
        p.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'Stale per-case review'):self.run_convert()

    def test_pending_is_not_admitted(self):
        p=self.source[1];data=json.loads(p.read_text());data['decisions'][0]['status']='pending'
        p.write_text(json.dumps(data))
        report=self.run_convert()
        self.assertEqual(report['train_rows'],0)
        with self.assertRaisesRegex(ValueError,'No admitted'):inspect(self.root/'out')

    def test_unknown_citation_rejected(self):
        p=self.source[1];data=json.loads(p.read_text());data['decisions'][0]['response']['evidence_ids']=['unknown']
        p.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'Reviewed response invalid'):self.run_convert()

    def test_reviewed_response_required(self):
        p=self.source[1];data=json.loads(p.read_text());data['decisions'][0]['response']=None
        p.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'Reviewed response invalid'):self.run_convert()

    def test_heldout_project_rejected_from_train(self):
        packet=json.loads(self.source[0].read_text())
        packet['repository_id']='Chart'
        self.source[0].write_text(json.dumps(packet)+'\n')
        decision=json.loads(self.source[1].read_text())
        decision['source_packets_sha256']=hashlib.sha256(self.source[0].read_bytes()).hexdigest()
        self.source[1].write_text(json.dumps(decision))
        with self.assertRaisesRegex(ValueError,'Partition violation'):self.run_convert()

    def test_long_conversation_rejected_without_truncation(self):
        class LongTokenizer:
            def apply_chat_template(self,messages,tokenize,add_generation_prompt):
                if add_generation_prompt:return {'input_ids':[1]*2040}
                return {'input_ids':[1]*2040+[2]*20}
        row={'messages':[{'role':'system','content':'x'},
                         {'role':'user','content':'x'},
                         {'role':'assistant','content':'x'}]}
        with self.assertRaisesRegex(ValueError,'exceeds token limit'):
            encode(row,LongTokenizer(),2048)

    def test_junit_comparison_failure_headline_is_retained(self):
        self.assertTrue(is_trace_signature('junit.framework.ComparisonFailure: expected:<a> but was:<b>'))
        self.assertTrue(is_trace_signature('java.lang.NoSuchElementException'))
        self.assertFalse(is_trace_signature('\tat junit.framework.Assert.assertEquals(Assert.java:100)'))

    def test_review_app_is_bound_to_current_source_and_does_not_preapprove(self):
        packets=self.source[0]
        out=self.root/'review.html'
        result=build_review_app(packets,out)
        page=out.read_text(encoding='utf-8')
        self.assertEqual(result['source_packets_sha256'],hashlib.sha256(packets.read_bytes()).hexdigest())
        self.assertIn(result['source_packets_sha256'],page)
        self.assertIn("status:'pending'",page)
        self.assertNotIn('"reviewer":"UNIT_TEST_FIXTURE"',page)


if __name__=='__main__':unittest.main()
