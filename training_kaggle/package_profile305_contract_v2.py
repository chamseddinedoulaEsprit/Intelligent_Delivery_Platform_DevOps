"""Package the frozen profile 3.05 format-contract correction for one Kaggle run."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "local-tools/iac-parser"))

from training_kaggle.preflight_profile_tokens import preflight
from training_kaggle.profile_campaign import package, sha


DATA = Path("training_kaggle/datasets/profile305-contract-v2-20261012")
OUTPUT = Path("training_kaggle/submission-profile-3-05-contract-v2-20261012")


def main():
    package(DATA, "3.05", OUTPUT, "chamsdl", benchmark="public_tool_source")
    report = preflight(DATA, OUTPUT / "token-preflight.json",
                       "training_kaggle/local-tools/qwen3-tokenizer-cdbee75")
    if not report["passed"]:
        raise ValueError("Prompt budget exceeded")
    metadata_path = OUTPUT / "kernel-metadata.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata["id"] = "chamsdl/idp-profile-3-05-contract-v2"
    metadata["title"] = "IDP Profile 3 05 Contract V2"
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    receipt = {
        "profile_id": "3.05",
        "contract_revision": "profile305-format-v2",
        "notebook_sha256": sha(OUTPUT / "training.ipynb"),
        "data_sha256": report["data_sha256"],
        "max_prompt_tokens": report["max_prompt_tokens"],
        "test_status": "diagnostic_only_after_observed_failure",
        "guard_changed": False,
        "generation_parameters_changed": False,
    }
    (OUTPUT / "CONTRACT_V2_PREPARATION.json").write_text(
        json.dumps(receipt, indent=2), encoding="utf-8"
    )
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
