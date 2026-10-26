"""Verify the frozen 4.04 revision against source replay and exact targets."""
import hashlib
import json
from pathlib import Path

from training_kaggle.profile_campaign import admit
from training_kaggle.public_tool_contract import validate_row


ROOT = Path("training_kaggle/datasets/profile404-contract-v2-20261013")
SPLITS = ("train", "validation", "test")


def main():
    recorded = json.loads((ROOT / "SHA256.json").read_text(encoding="utf-8"))
    for name, expected in recorded.items():
        actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f"Checksum mismatch: {name}")
    parts = admit(ROOT, "4.04", benchmark="public_tool_source")
    count = 0
    for split in SPLITS:
        for row in parts[split]:
            validate_row(row, ROOT)
            if row.get("contract_revision") != "profile404-format-v2":
                raise ValueError("Wrong revision")
            count += 1
    print(json.dumps({"rows_verified": count, "by_split": {s: len(parts[s]) for s in SPLITS},
                      "source_replay": True, "checksums_verified": len(recorded)}))


if __name__ == "__main__":
    main()
