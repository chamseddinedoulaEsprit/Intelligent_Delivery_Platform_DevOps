import json
import tempfile
import unittest
from pathlib import Path
from training_kaggle.build_reviewed_corpus import build


class ReviewedCorpusTests(unittest.TestCase):
    def test_pending_data_cannot_become_training(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root/'rows.jsonl'
            source.write_text(json.dumps({'idea_id':'1.01', 'review_status':'pending'}))
            with self.assertRaisesRegex(ValueError, 'Pending'):
                build(source, root/'out')
            self.assertFalse((root/'out').exists())

    def test_approved_metadata_still_rejects_future_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rows = []
            for index, split in enumerate(('train','validation','test'), start=1):
                rows.append({'idea_id':'1.01','task':'failure_classification', 'review_status':'approved',
                    'reviewer':'unit-test-only', 'data_license_review':'approved','privacy_review':'approved',
                    'split':split, 'synthetic':False,'training_approved':True,
                    'annotation_provenance':'human_reviewed','source_artifact':'unit-test-only',
                    'sample_id':str(index),'family_id':str(index),'repository_id':'test',
                    'source_dataset':'unit-test-only', 'decision_at':f'2026-01-0{index}T12:00:00Z',
                    'available_at':f'2026-01-0{index}T11:00:00Z','label_available_at':f'2026-01-0{index}T13:00:00Z',
                    'messages':[{'role':'system','content':'test'}, {'role':'user','content':'test'},
                        {'role':'assistant','content':json.dumps({'task':'failure_classification','decision':'unknown','authorizes_execution':False})}]})
            source = root/'rows.jsonl'
            source.write_text(''.join(json.dumps(r)+'\n' for r in rows))
            report = build(source, root/'good')
            self.assertEqual(report['rows'], {'train':1,'validation':1,'test':1})
            rows[0]['available_at'] = '2027-01-01T00:00:00Z'
            source.write_text(''.join(json.dumps(r)+'\n' for r in rows))
            with self.assertRaisesRegex(ValueError, 'Future'):
                build(source, root/'bad')
            self.assertFalse((root/'bad').exists())


if __name__ == '__main__':
    unittest.main()
