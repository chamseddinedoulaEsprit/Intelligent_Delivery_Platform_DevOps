"""Guard tests for the weakly supervised localization corpus."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from training_kaggle.inspect_localization_weak_corpus import inspect_weak_splits


DATA = Path(__file__).resolve().parent / "datasets/localization-weak-patch-v3"


class WeakLocalizationCorpusTests(unittest.TestCase):
    def test_split_counts_and_project_separation(self):
        parts = inspect_weak_splits(DATA)
        self.assertEqual((len(parts["train"]), len(parts["validation"])), (38, 8))
        train_projects = {row["repository_id"] for row in parts["train"]}
        validation_projects = {row["repository_id"] for row in parts["validation"]}
        self.assertFalse(train_projects & validation_projects)
        self.assertTrue(all(row["training_approved"] is False for rows in parts.values() for row in rows))

    def test_rejects_expert_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "corpus"
            shutil.copytree(DATA, target)
            manifest_path = target / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["expert_validated"] = True
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unreviewed and unvalidated"):
                inspect_weak_splits(target)

    def test_rejects_oracle_metadata_in_user_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "corpus"
            shutil.copytree(DATA, target)
            path = target / "train.jsonl"
            rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            request = json.loads(rows[0]["messages"][1]["content"])
            request["reference"] = {"patch_touched_files": rows[0]["weak_target_files"]}
            rows[0]["messages"][1]["content"] = json.dumps(request)
            import hashlib
            rows[0]["input_sha256"] = hashlib.sha256(rows[0]["messages"][1]["content"].encode()).hexdigest()
            path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            manifest_path = target / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["train_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Reference metadata leaked"):
                inspect_weak_splits(target)


if __name__ == "__main__":
    unittest.main()
