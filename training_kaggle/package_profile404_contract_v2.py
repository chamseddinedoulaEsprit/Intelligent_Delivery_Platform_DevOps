"""Reuse the verified v1 source bundle, replacing only 4.04 contract rows."""
import base64
import hashlib
import json
import zlib
from pathlib import Path


ROOT = Path("training_kaggle")
DATA = ROOT / "datasets/profile404-contract-v2-20261013"
OLD = ROOT / "submission-profile-4-04-public-v3-20261012"
OUT = ROOT / "submission-profile-4-04-contract-v2-20261013"
OLD_BUNDLE = ROOT / "datasets/profile404-kaggle-bundle-20261012/profile404-bundle.b64"
SPLITS = ("train", "validation", "test")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if OUT.exists():
        raise FileExistsError(OUT)
    old_preparation = json.loads((OLD / "PREPARATION.json").read_text(encoding="utf-8"))
    if sha(OLD_BUNDLE) != old_preparation["bundle_sha256"]:
        raise ValueError("Previously attached source bundle changed")
    recorded = json.loads((DATA / "SHA256.json").read_text(encoding="utf-8"))
    for name, expected in recorded.items():
        if sha(DATA / name) != expected:
            raise ValueError(f"Frozen revision changed: {name}")
    old_files = json.loads(zlib.decompress(base64.b64decode(OLD_BUNDLE.read_bytes())))
    config = json.loads(base64.b64decode(old_files["config.json"]))
    for split in SPLITS:
        config["data_sha256"][split] = sha(DATA / f"{split}.jsonl")
    config["contract_revision"] = "profile404-format-v2"
    config["test_status"] = "diagnostic_only_after_observed_failure"
    overrides = {f"{split}.jsonl": base64.b64encode((DATA / f"{split}.jsonl").read_bytes()).decode()
                 for split in SPLITS}
    overrides["config.json"] = base64.b64encode(json.dumps(config, ensure_ascii=False).encode()).decode()
    overrides["CONTRACT_V2_PROTOCOL.json"] = base64.b64encode((DATA / "CONTRACT_V2_PROTOCOL.json").read_bytes()).decode()
    encoded = base64.b64encode(zlib.compress(json.dumps(overrides).encode())).decode()
    notebook = json.loads((OLD / "training.ipynb").read_text(encoding="utf-8"))
    setup = "".join(notebook["cells"][1]["source"])
    anchor = "bundle=json.loads(zlib.decompress(base64.b64decode(Path(bundle_path).read_text(encoding='ascii'))))\n"
    if setup.count(anchor) != 1:
        raise ValueError("Unexpected old bundle loading cell")
    inserted = (
        f"overrides=json.loads(zlib.decompress(base64.b64decode({encoded!r})))\n"
        "bundle.update(overrides)\n"
        + "for name,expected in "
        + repr({s + ".jsonl": sha(DATA / (s + ".jsonl")) for s in SPLITS})
        + ".items():\n    assert hashlib.sha256(base64.b64decode(bundle[name])).hexdigest()==expected, name\n"
    )
    setup = setup.replace(anchor, anchor + inserted)
    compile(setup, "<profile404-v2-setup>", "exec")
    notebook["cells"][1]["source"] = setup.splitlines(keepends=True)
    OUT.mkdir(parents=True)
    (OUT / "training.ipynb").write_text(json.dumps(notebook, ensure_ascii=False, indent=1), encoding="utf-8")
    metadata = json.loads((OLD / "kernel-metadata.json").read_text(encoding="utf-8"))
    metadata.update(id="chamsdl/idp-profile-4-04-contract-v2", title="IDP Profile 4.04 Contract V2")
    (OUT / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    preparation = {**config, "status": "prepared_not_submitted", "training_executed": False,
                   "notebook_sha256": sha(OUT / "training.ipynb"),
                   "source_bundle_sha256": sha(OLD_BUNDLE),
                   "contract_protocol_sha256": sha(ROOT / "PROFILE404_CONTRACT_V2_PROTOCOL_20261013.md"),
                   "frozen_rows_sha256": {s: sha(DATA / f"{s}.jsonl") for s in SPLITS},
                   "test_status": "diagnostic_only_after_observed_failure"}
    (OUT / "PREPARATION.json").write_text(json.dumps(preparation, ensure_ascii=False, indent=2), encoding="utf-8")
    if (OUT / "training.ipynb").stat().st_size >= 1_000_000:
        raise ValueError("Notebook exceeds Kaggle source limit")
    print(json.dumps({"notebook_sha256": preparation["notebook_sha256"],
                      "notebook_bytes": (OUT / "training.ipynb").stat().st_size,
                      "source_bundle_sha256": preparation["source_bundle_sha256"],
                      "rows_sha256": preparation["frozen_rows_sha256"]}, indent=2))


if __name__ == "__main__":
    main()
