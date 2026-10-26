import copy
import json
import tempfile
import unittest
from pathlib import Path

from delivery_agents.catalog import SPECS
from training_kaggle.profile_campaign import admit, config, package, plan, sha, submit
from training_kaggle.train_profile_qlora import assess, inspect


def fixture(root, profile='4.05'):
    for number, split in enumerate(('train', 'validation', 'test'), 1):
        date = f'2026-0{number}-01T00:00:00Z'
        row = {'sample_id': split, 'family_id': split, 'repository_id': 'repo-' + split,
            'source_dataset': 'unit-test-only', 'source_artifact': 'unit-test-fixture',
            'source_revision': 'unit-test-revision', 'source_sha256': 'a' * 64,
            'task': profile, 'idea_id': profile, 'split': split,
            'decision_at': date, 'available_at': date,
            'label_available_at': f'2026-0{number}-02T00:00:00Z',
            'synthetic': False, 'training_approved': True, 'annotation_provenance': 'human_reviewed',
            'review_status': 'approved', 'reviewer': 'unit-test-fixture-not-a-real-review',
            'data_license_review': 'approved', 'privacy_review': 'approved',
            'messages': [{'role': 'system', 'content': 'Unit test fixture'},
                {'role': 'user', 'content': json.dumps({'task': profile, 'evidence_id': 'E' + str(number)})},
                {'role': 'assistant', 'content': json.dumps({'task': profile, 'decision': 'sla_estimate',
                    'evidence_ids': ['E' + str(number)], 'explanation': 'Unit test only.',
                    'next_check': 'Unit test only.', 'authorizes_execution': False})}]}
        (Path(root) / (split + '.jsonl')).write_text(json.dumps(row) + '\n', encoding='utf-8')


class CampaignTests(unittest.TestCase):
    def test_public_tool_corpus_requires_intact_tool_provenance(self):
        import hashlib
        with tempfile.TemporaryDirectory() as root:
            fixture(root, '1.07')
            for number, split in enumerate(('train', 'validation', 'test'), 1):
                def tool(row):
                    computed = {'decision': 'needs_data', 'data': {}}
                    row.update(synthetic=True, training_approved=False,
                        annotation_provenance='specialist_tool_generated', template_family='test-tool',
                        license_spdx='GPL-3.0', automated_privacy_screen='passed',
                        tool_result_sha256=hashlib.sha256(json.dumps(computed, sort_keys=True, ensure_ascii=False).encode()).hexdigest())
                    row['messages'][1]['content'] = json.dumps({'evidence_id': 'E' + str(number), 'computed': computed})
                    answer = json.loads(row['messages'][-1]['content'])
                    answer['decision'] = 'needs_data'
                    row['messages'][-1]['content'] = json.dumps(answer)
                self.alter(root, tool, split)
            self.assertEqual(len(admit(root, '1.07', tool_distillation=True)['train']), 1)
            with self.assertRaises(ValueError):
                admit(root, '1.07')
            self.alter(root, lambda row: row.update(tool_result_sha256='0' * 64))
            with self.assertRaises(ValueError):
                admit(root, '1.07', tool_distillation=True)

    def alter(self, root, fn, split='train'):
        path = Path(root) / (split + '.jsonl')
        row = json.loads(path.read_text(encoding='utf-8'))
        fn(row)
        path.write_text(json.dumps(row) + '\n', encoding='utf-8')

    def test_all_31_configs_preserve_tools_and_revision(self):
        self.assertEqual(len(SPECS), 31)
        for profile in SPECS:
            cfg = config(profile)
            self.assertEqual(cfg['specialist_method'], SPECS[profile].method)
            self.assertEqual(cfg['smoke_steps'], 2)
            self.assertEqual(len(cfg['revision']), 40)

    def test_plan_is_manifest_only_and_immutable(self):
        with tempfile.TemporaryDirectory() as root:
            out = Path(root) / 'plan'
            result = plan(out)
            self.assertEqual(result['profile_count'], 16)
            self.assertEqual(result['scope'], 'selected_only')
            self.assertTrue(all(SPECS[p['profile_id']].selection == 'selected' for p in result['profiles']))
            self.assertFalse(result['training_executed'])
            hashes = json.loads((out / 'SHA256.json').read_text())
            self.assertEqual(hashes['campaign.json'], sha(out / 'campaign.json'))
            with self.assertRaises(FileExistsError):
                plan(out)

    def test_admission_of_backup_profile(self):
        with tempfile.TemporaryDirectory() as root:
            fixture(root)
            self.assertEqual(len(admit(root, '4.05')['train']), 1)

    def test_pending_synthetic_mixed_profile_and_bad_source_rejected(self):
        alterations = [
            (lambda r: r.update(review_status='pending'), 'Pending review'),
            (lambda r: r.update(synthetic=True), 'Real reviewed'),
            (lambda r: r.update(idea_id='2.03'), 'Profile/task'),
            (lambda r: r.update(source_sha256=''), 'SHA256'),
            (lambda r: r.update(privacy_review='pending'), 'License/privacy'),
        ]
        for fn, error in alterations:
            with self.subTest(error=error), tempfile.TemporaryDirectory() as root:
                fixture(root); self.alter(root, fn)
                with self.assertRaisesRegex(ValueError, error):
                    admit(root, '4.05')

    def test_repo_leak_and_duplicate_prompt_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            fixture(root)
            self.alter(root, lambda r: r.update(repository_id='repo-train'), 'validation')
            with self.assertRaisesRegex(ValueError, 'Repository leakage'):
                admit(root, '4.05')
        with tempfile.TemporaryDirectory() as root:
            fixture(root)
            first = json.loads((Path(root) / 'train.jsonl').read_text())
            def same_prompt(row):
                row['messages'][:-1] = copy.deepcopy(first['messages'][:-1])
            self.alter(root, same_prompt, 'validation')
            with self.assertRaisesRegex(ValueError, 'Duplicate prompt'):
                admit(root, '4.05')

    def test_patch_input_and_unknown_citation_rejected(self):
        for field, expected in [('patch_files', 'Reference label'), ('evidence_id', 'Unknown')]:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as root:
                fixture(root)
                def change(row):
                    context = json.loads(row['messages'][1]['content'])
                    context[field] = ['target.py'] if field == 'patch_files' else 'UNKNOWN'
                    row['messages'][1]['content'] = json.dumps(context)
                self.alter(root, change)
                with self.assertRaisesRegex(ValueError, expected):
                    admit(root, '4.05')

    def test_package_compiles_and_runtime_checks_hashes(self):
        with tempfile.TemporaryDirectory() as root:
            data = Path(root) / 'data'; data.mkdir(); fixture(data)
            out = Path(root) / 'notebook'
            package(data, '4.05', out, 'unit-test', '4.02', 'Unit-test replacement only')
            nb = json.loads((out / 'training.ipynb').read_text(encoding='utf-8'))
            import ast, base64, re, zlib
            first = ''.join(next(c for c in nb['cells'] if c['cell_type'] == 'code')['source'])
            literal = re.search(r'base64.b64decode\(([^)]*)\)', first).group(1)
            bundle = json.loads(zlib.decompress(base64.b64decode(ast.literal_eval(literal))))
            for split in ('train', 'validation', 'test'):
                self.assertEqual(base64.b64decode(bundle[split + '.jsonl']), (data / (split + '.jsonl')).read_bytes())
            for cell in nb['cells']:
                if cell['cell_type'] == 'code':
                    compile(''.join(cell['source']), '<generated notebook>', 'exec')
            meta = json.loads((out / 'kernel-metadata.json').read_text())
            self.assertTrue(meta['is_private'])
            cfg = config('4.05')
            cfg['data_sha256'] = {s: sha(data / (s + '.jsonl')) for s in ('train', 'validation', 'test')}
            (data / 'config.json').write_text(json.dumps(cfg), encoding='utf-8')
            self.assertEqual(len(inspect(data)[1]['test']), 1)
            self.alter(data, lambda r: r.update(sample_id='changed'))
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                inspect(data)

    def test_submit_refuses_changed_notebook_without_network(self):
        with tempfile.TemporaryDirectory() as root:
            data = Path(root) / 'data'; data.mkdir(); fixture(data)
            out = Path(root) / 'notebook'
            package(data, '4.05', out, 'unit-test', '4.02', 'Unit-test replacement only')
            with (out / 'training.ipynb').open('a', encoding='utf-8') as stream:
                stream.write('\n')
            with self.assertRaisesRegex(ValueError, 'changed after preparation'):
                submit(out)
            self.assertFalse((out / 'SUBMISSION.json').exists())

    def test_backup_packaging_requires_explicit_same_bo_replacement(self):
        with tempfile.TemporaryDirectory() as root:
            data = Path(root) / 'data'; data.mkdir(); fixture(data)
            out = Path(root) / 'notebook'
            with self.assertRaisesRegex(ValueError, 'Backup excluded'):
                package(data, '4.05', out, 'unit-test')
            with self.assertRaisesRegex(ValueError, 'same BO'):
                package(data, '4.05', out, 'unit-test', '1.01', 'Unit test')
            self.assertFalse(out.exists())

    def test_guard_null_injection_and_unknown_reference(self):
        with tempfile.TemporaryDirectory() as root:
            fixture(root)
            row = json.loads((Path(root) / 'test.jsonl').read_text())
            cfg = config('4.05')
            for raw in ('null', '{}', 'text before {}', '{broken'):
                self.assertTrue(assess(raw, row, cfg)['rejected_by_guard'])
            answer = json.loads(row['messages'][-1]['content'])
            self.assertTrue(assess(json.dumps(answer), row, cfg)['accepted'])
            answer['authorizes_execution'] = True
            self.assertTrue(assess(json.dumps(answer), row, cfg)['rejected_by_guard'])
            answer['authorizes_execution'] = False; answer['evidence_ids'] = ['fabricated']
            self.assertTrue(assess(json.dumps(answer), row, cfg)['rejected_by_guard'])
            answer['decision'] = 'needs_data'; answer['evidence_ids'] = []
            result = assess(json.dumps(answer), row, cfg)
            self.assertTrue(result['model_abstained'])
            self.assertFalse(result['rejected_by_guard'])


if __name__ == '__main__':
    unittest.main()
