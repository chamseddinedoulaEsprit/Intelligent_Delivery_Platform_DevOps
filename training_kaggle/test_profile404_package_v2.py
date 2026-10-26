"""Check packaged 4.04 rows and hashes without installing or loading a model."""
import ast
import base64
import hashlib
import json
import zlib
from pathlib import Path


ROOT = Path("training_kaggle")
PACKAGE = ROOT / "submission-profile-4-04-contract-v2-20261013"
DATA = ROOT / "datasets/profile404-contract-v2-20261013"


def test_package():
    notebook = json.loads((PACKAGE / "training.ipynb").read_text(encoding="utf-8"))
    source = "".join(notebook["cells"][1]["source"])
    tree = ast.parse(source)
    override_node = next(node for node in tree.body if isinstance(node, ast.Assign)
                         and any(isinstance(t, ast.Name) and t.id == "overrides" for t in node.targets))
    encoded = override_node.value.args[0].args[0].args[0]
    overrides = json.loads(zlib.decompress(base64.b64decode(ast.literal_eval(encoded))))
    for split in ("train", "validation", "test"):
        name = f"{split}.jsonl"
        assert base64.b64decode(overrides[name]) == (DATA / name).read_bytes()
    cfg = json.loads(base64.b64decode(overrides["config.json"]))
    assert cfg["contract_revision"] == "profile404-format-v2"
    assert cfg["test_status"] == "diagnostic_only_after_observed_failure"
    assert cfg["max_length"] == 2048 and cfg["max_new_tokens"] == 512
    preparation = json.loads((PACKAGE / "PREPARATION.json").read_text(encoding="utf-8"))
    assert hashlib.sha256((PACKAGE / "training.ipynb").read_bytes()).hexdigest() == preparation["notebook_sha256"]


if __name__ == "__main__":
    test_package()
    print("Profile 4.04 package verified without model")
