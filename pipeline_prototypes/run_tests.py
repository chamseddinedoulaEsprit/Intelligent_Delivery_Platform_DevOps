import unittest

if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestLoader().discover('tests_pipeline_prototypes'))
    raise SystemExit(0 if result.wasSuccessful() else 1)
