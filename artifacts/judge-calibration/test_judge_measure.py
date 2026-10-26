import csv
import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge_measure import labelled_cases, score_pairs


class JudgeMeasureTests(unittest.TestCase):
    def test_kappa_perfect_and_disagreement(self):
        perfect = score_pairs([('FAITHFUL', 'FAITHFUL'),
                               ('MINOR_ERROR', 'MINOR_ERROR'),
                               ('UNFAITHFUL', 'UNFAITHFUL')])
        self.assertEqual(perfect['raw_agreement'], 1.0)
        self.assertEqual(perfect['cohen_kappa'], 1.0)
        self.assertEqual(perfect['decision'], 'judge_usable')
        wrong = score_pairs([('FAITHFUL', 'UNFAITHFUL'),
                             ('UNFAITHFUL', 'FAITHFUL'),
                             ('MINOR_ERROR', 'NOT_JUDGED')])
        self.assertEqual(wrong['raw_agreement'], 0.0)
        self.assertEqual(wrong['cohen_kappa'], -1.0)
        self.assertEqual(wrong['not_judged_rate'], 1 / 3)
        self.assertEqual(wrong['matrix']['UNFAITHFUL']['FAITHFUL'], 1)
        self.assertEqual(wrong['decision'], 'judge_unreliable')

    def test_fewer_than_fifteen_labels_refused_before_inference(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            cases = [{'id': str(i), 'idea': '1.01', 'explanation': 'text'} for i in range(14)]
            (root / 'facts.json').write_text(json.dumps(cases), encoding='utf-8')
            with (root / 'labels.csv').open('w', newline='', encoding='utf-8') as output:
                writer = csv.DictWriter(output, fieldnames=['id', 'idea', 'explanation', 'human_verdict', 'annotator'])
                writer.writeheader()
                writer.writerows({'id': str(i), 'idea': '1.01', 'explanation': 'text',
                                  'human_verdict': 'FAITHFUL', 'annotator': 'XX'} for i in range(14))
            with self.assertRaisesRegex(ValueError, 'insufficient_human_annotations: N=14'):
                labelled_cases(root / 'labels.csv', root / 'facts.json')

    def test_unfaithful_false_faithful_fails_rule_even_with_high_kappa(self):
        pairs = ([('FAITHFUL', 'FAITHFUL')] * 10 +
                 [('MINOR_ERROR', 'MINOR_ERROR')] * 10 +
                 [('UNFAITHFUL', 'UNFAITHFUL')] * 9 +
                 [('UNFAITHFUL', 'FAITHFUL')])
        score = score_pairs(pairs)
        self.assertGreaterEqual(score['cohen_kappa'], 0.6)
        self.assertEqual(score['decision'], 'judge_unreliable')


if __name__ == '__main__':
    unittest.main()
