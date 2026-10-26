"""Fail-closed startup test when the required JSON schema validator is absent."""
import os
import subprocess
import sys
import unittest
from pathlib import Path


class JsonschemaDependencyTest(unittest.TestCase):
    def test_server_refuses_startup_without_jsonschema(self):
        root = Path(__file__).resolve().parents[1]
        script = r'''
import importlib.abc
import sys

class BlockJsonschema(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "jsonschema" or fullname.startswith("jsonschema."):
            raise ModuleNotFoundError("jsonschema deliberately blocked for safety test")
        return None

sys.meta_path.insert(0, BlockJsonschema())
try:
    import model_workflow.server
except ModuleNotFoundError as exc:
    if "jsonschema" not in str(exc):
        raise
    print("SAFE_REFUSAL: server import failed before serving any route")
else:
    raise AssertionError("server imported without JSON schema validation dependency")
'''
        env = os.environ.copy()
        env["PYTHONPATH"] = str(root)
        result = subprocess.run(
            [sys.executable, "-c", script], cwd=root, env=env,
            text=True, capture_output=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("SAFE_REFUSAL", result.stdout)


if __name__ == "__main__":
    unittest.main()
