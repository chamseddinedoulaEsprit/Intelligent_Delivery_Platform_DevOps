"""One offline unittest command for new architecture and imported regression suites."""
import unittest


def main():
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for path in ('tests_analysis_framework', 'tests_hybrid'):
        suite.addTests(loader.discover(path, top_level_dir='.') if ( __import__('pathlib').Path(path) / '__init__.py').exists()
                       else unittest.TestLoader().discover(path))
    suite.addTests(loader.loadTestsFromName('tests_explainers.test_core'))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)


if __name__ == '__main__':
    main()
