"""Check whether exact Defects4J weak-reference patch files exist locally.

Only filesystem presence is checked; no patch contents are opened and no
ranking metric is computed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--reservation", type=Path, required=True)
    p.add_argument("--local-defects4j", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    reservation = json.loads(a.reservation.read_text(encoding="utf-8"))
    cases = []
    for case in reservation["cases"]:
        rel = Path("framework") / "projects" / case["project"] / "patches" / f"{case['bug_id']}.src.patch"
        patch = a.local_defects4j / rel
        cases.append(
            {
                "incident_id": case["incident_id"],
                "project": case["project"],
                "expected_patch_relative_path": rel.as_posix(),
                "local_patch_present": patch.is_file(),
                "labels_inspected_in_reservation": case.get("labels_inspected"),
            }
        )
    result = {
        "schema": "localization-reference-availability-v1",
        "reservation_sha256": sha256(a.reservation),
        "local_snapshot": str(a.local_defects4j),
        "cases": cases,
        "total": len(cases),
        "patches_present": sum(c["local_patch_present"] for c in cases),
        "patches_missing": sum(not c["local_patch_present"] for c in cases),
        "patch_contents_opened": False,
        "ranking_metrics_computed": False,
    }
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("total", "patches_present", "patches_missing", "patch_contents_opened", "ranking_metrics_computed")}, indent=2))
    print("output_sha256", sha256(a.out))


if __name__ == "__main__":
    main()
