import tempfile
import unittest
from pathlib import Path
from training_kaggle.enrich_defects4j_candidates import enrich


class CandidateEnrichmentTests(unittest.TestCase):
    def test_assertion_only_trace_resolves_call_without_patch(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root/'src/p/Parser.java'
            test = root/'tests/p/ParserTest.java'
            source.parent.mkdir(parents=True)
            test.parent.mkdir(parents=True)
            source.write_text('package p;\npublic class Parser {\n public int parse() {return 1;}\n}\n')
            test.write_text('import p.Parser;\nclass ParserTest {\n void check() {\n Parser p = new Parser();\n assertEquals(0, p.parse());\n }\n}\n')
            result = enrich(root, 'at p.ParserTest.check(ParserTest.java:5)')
            self.assertEqual([(r['file'],r['method']) for r in result], [('src/p/Parser.java','parse')])
            self.assertIsNone(result[0]['confidence'])

    def test_unresolved_receiver_does_not_invent_candidate(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            test = root/'tests/p/T.java'
            test.parent.mkdir(parents=True)
            test.write_text('class T {\n void check() {\n unknown.run();\n }\n}\n')
            self.assertEqual(enrich(root, 'at p.T.check(T.java:3)'), [])
