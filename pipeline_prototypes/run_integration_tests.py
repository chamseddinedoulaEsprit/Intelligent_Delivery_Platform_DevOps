"""Run new integration + existing prototype/hybrid suites, all offline unittest."""
import unittest


if __name__ == '__main__':
    suite = unittest.TestSuite()
    for folder in ('tests_pipeline_prototypes', 'tests_seven_application', 'tests_analysis_framework', 'tests_hybrid'):
        suite.addTests(unittest.TestLoader().discover(folder))
    suite.addTests(unittest.TestLoader().loadTestsFromName('tests_explainers.test_core'))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
