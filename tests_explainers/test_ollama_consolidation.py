import json
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from model_workflow import consolidate_ollama as module


class ConsolidationTests(unittest.TestCase):
    def test_only_missing_tags_selected(self):
        plan=[{'model':'one','digest':'a'},{'model':'two','digest':'b'}]
        self.assertEqual(module.missing_models(plan,{'one':'a','unrelated':'c'}),[plan[1]])

    def test_changed_existing_tag_refused(self):
        with self.assertRaises(ValueError):
            module.missing_models([{'model':'one','digest':'a'}],{'one':'different'})

    def test_source_and_hash_checked_before_import(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve()
            weights=root/'model.gguf'
            weights.write_bytes(b'fixture, not model weights')
            (root/'Modelfile').write_text('FROM '+json.dumps(str(weights))+'\nPARAMETER temperature 0\n')
            receipt={'model':'test','model_digest':'expected','audit_directory':str(root),
                     'gguf_sha256':hashlib.sha256(weights.read_bytes()).hexdigest()}
            (root/'receipt.json').write_text(json.dumps(receipt))
            with patch.object(module,'RECEIPTS',[('test','receipt.json')]):
                self.assertEqual(module.prepare(root)[0]['digest'],'expected')
                weights.write_bytes(b'changed')
                with self.assertRaises(ValueError): module.prepare(root)


if __name__=='__main__': unittest.main()
