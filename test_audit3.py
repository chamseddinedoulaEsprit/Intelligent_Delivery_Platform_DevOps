"""Regression tests for the third audit; no business-performance claims."""
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
import pandas as pd
import capabilities as cap
import model_lab as lab


class AuditThree(unittest.TestCase):
    def test_binary_targets_reject_invalid_domain(self):
        for aid in ('1.02', '3.01', '3.02', '2.06'):
            spec = lab.SPECS[aid]
            rows = []
            for i in range(20):
                when = pd.Timestamp('2026-01-01', tz='UTC') + timedelta(days=i)
                rows.append(dict(entity_id=str(i), group_id=str(i), decision_at=when.isoformat(),
                                 features_available_at=when.isoformat(),
                                 label_available_at=(when+timedelta(hours=1)).isoformat(),
                                 **{spec['target']: 2+i%2}, **{f: 0 for f in spec['features']}))
            with tempfile.TemporaryDirectory() as tmp:
                source = Path(tmp)/'invalid.csv'
                pd.DataFrame(rows).to_csv(source, index=False)
                old=lab.REGISTRY
                try:
                    lab.REGISTRY=Path(tmp)/'models'
                    with self.assertRaisesRegex(ValueError, 'binary'):
                        lab.train_real(aid, source, '2026-05-01T00:00:00Z')
                finally:lab.REGISTRY=old

    def test_advisory_types_and_date(self):
        payload = dict(scan_complete=True, database_as_of='2026-01-01T00:00:00Z',
                       dependencies=[dict(ecosystem='PyPI', name='x', version='1.0')],
                       advisories=[dict(id='x', ecosystem='PyPI', name='x', affected_versions='11.0')])
        with self.assertRaises(ValueError): cap.run('3.03', payload)
        payload['advisories'][0]['affected_versions'] = ['11.0']
        self.assertEqual(cap.run('3.03', payload)['output']['matches'], [])
        payload['database_as_of'] = 'invalid'
        with self.assertRaises(ValueError): cap.run('3.03', payload)

    def test_utc_order(self):
        payload = {'decision_at':'2026-01-01T12:00:00Z', 'observations':[
            dict(id='early', observed_at='2026-01-01T10:00:00+02:00', available_at='2026-01-01T10:01:00+02:00'),
            dict(id='late', observed_at='2026-01-01T09:00:00Z', available_at='2026-01-01T09:01:00Z')]}
        self.assertEqual([x['id'] for x in cap.run('2.02', payload)['output']['facts']], ['early','late'])

    def test_structural_diff(self):
        def diff(a,b):
            return cap.run('3.04',dict(expected_config=a, observed_config=b, reference_version='v1'))['output']['diff']
        self.assertTrue(diff({}, {'settings':{}}))
        self.assertTrue(diff({'a.b':1}, {'a':{'b':1}}))
        self.assertEqual(diff({'a/b':{'~':[]}}, {'a/b':{'~':[]}}), [])
        self.assertTrue(diff({'a':None}, {}))
        self.assertTrue(diff({'a':True}, {'a':1}))

    def test_rollback_context_and_availability(self):
        target = dict(environment='lab', artifact='sha256:a', procedure='p1')
        keys = ['artifact','procedure_test','schema_compatibility','dependencies','permissions','health_criteria']
        payload = dict(decision_at='2026-02-01T00:00:00Z', target_context=target,
                       rollback_checks={k:dict(passed=True, evidence_id=k, target_context=target,
                           observed_at='2026-01-01T00:00:00Z',available_at='2026-01-01T00:01:00Z',
                           valid_until='2026-03-01T00:00:00Z') for k in keys})
        self.assertEqual(cap.run('3.12',payload)['status'],'ready_for_human_review')
        payload['rollback_checks']['artifact']['available_at']='2026-02-02T00:00:00Z'
        self.assertEqual(cap.run('3.12',payload)['status'],'unknown')
        payload['rollback_checks']['artifact']['available_at']='2026-01-01T00:01:00Z'
        payload['rollback_checks']['artifact']['target_context']={**target,'artifact':'different'}
        self.assertEqual(cap.run('3.12',payload)['status'],'unknown')
        payload.pop('target_context')
        self.assertEqual(cap.run('3.12',payload)['status'],'needs_data')


if __name__ == '__main__': unittest.main()
