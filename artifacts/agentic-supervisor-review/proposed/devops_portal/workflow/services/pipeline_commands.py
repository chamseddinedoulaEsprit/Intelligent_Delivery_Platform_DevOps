"""Server-owned demo commands and exact executable source allowlist. No Django."""
import hashlib

COMMANDS = {
    'demo.checks.v1': 'CHECKS', 'demo.build.v1': 'BUILD',
    'demo.tests.v1': 'TESTS', 'demo.prepare.v1': 'PREPARE',
    'demo.delivery.v1': 'DEMO_DELIVERY', 'demo.observe.v1': 'OBSERVE',
}
APP_SOURCES = frozenset(b'def add(a, b):\n    return ' + expression + b'\n'
                        for expression in (b'a + b', b'a - b', b'sum((a, b))'))
TEST_SOURCE = (b'import unittest\nfrom app import add\nclass TestAdd(unittest.TestCase):\n'
               b'    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n')
SOURCE_PATHS = ('app.py', 'test_app.py')


def verify_sources(sources):
    if set(sources) != set(SOURCE_PATHS) or sources['app.py'] not in APP_SOURCES or sources['test_app.py'] != TEST_SOURCE:
        raise ValueError('simulation_fixture_not_allowlisted')
    return {name: hashlib.sha256(sources[name]).hexdigest() for name in SOURCE_PATHS}
