"""Randomize and freeze model-facing candidates for the one-shot test run.

Reads only the oracle-free ranking input set. It never opens benchmark
references or patch labels. A single seeded stream deterministically shuffles
candidate order and code-evidence order, and removes retrieval-rank/provenance
metadata from model-visible objects. File paths and code excerpts remain
visible because they are the localization task itself.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any


SEED = 20261010
FORBIDDEN_KEYS = {"patch", "patch_touched_files", "weak_targets", "reference", "expected", "ground_truth", "target_files"}
CANDIDATE_KEYS = ("file", "method", "line", "evidence_id", "code_excerpt")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def assert_oracle_free(value: Any, path: str = "$") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if key.lower() in FORBIDDEN_KEYS:
                raise ValueError(f"Oracle field {path}.{key}")
            assert_oracle_free(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            assert_oracle_free(child, f"{path}[{index}]")


def freeze(source: Path, output_dir: Path) -> dict[str, Any]:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Refusing to overwrite non-empty output directory: {output_dir}")
    original = source.read_bytes()
    rows = [json.loads(line) for line in original.decode("utf-8").splitlines() if line.strip()]
    rng = random.Random(SEED)
    audit = []

    for row in rows:
        request = row
        candidates = request.get("tool_outputs", {}).get("candidates", [])
        normalized = []
        candidate_evidence = []
        for candidate in candidates:
            item = {key: candidate.get(key, "" if key in {"file", "method", "evidence_id", "code_excerpt"} else None)
                    for key in CANDIDATE_KEYS}
            evidence_id = "ev-code-" + sha256((request["incident_id"] + "\0" + item["file"] + "\0" + item["code_excerpt"]).encode("utf-8"))[:20]
            item["evidence_id"] = evidence_id
            normalized.append(item)
            candidate_evidence.append({
                "id": evidence_id,
                "source": "buggy_source_excerpt",
                "file": item["file"],
                "content": item["code_excerpt"],
            })
        before = [c["file"] for c in normalized]
        rng.shuffle(normalized)
        request["tool_outputs"]["candidates"] = normalized

        evidence = request.get("evidence", [])
        trace = [{"id": item.get("id", ""), "source": "local_reproduction", "content": item.get("content", "")}
                 for item in evidence if item.get("source") == "local_reproduction"]
        rng.shuffle(candidate_evidence)
        request["evidence"] = trace + candidate_evidence
        evidence_by_id = {item["id"]: item for item in request["evidence"]}
        for candidate in normalized:
            linked = evidence_by_id.get(candidate["evidence_id"])
            if linked is None or linked["file"] != candidate["file"]:
                raise ValueError(f"Broken candidate/evidence link in {request['incident_id']}: {candidate['file']}")
        request["tool_outputs"]["candidates"] = normalized
        assert_oracle_free(request)
        audit.append({
            "incident_id": request["incident_id"],
            "candidate_count": len({c["file"] for c in normalized}),
            "candidate_file_order_before": before,
            "candidate_file_order_after": [c["file"] for c in normalized],
            "candidate_order_changed": before != [c["file"] for c in normalized],
            "candidate_order_seed": SEED,
            "evidence_code_order_seed": SEED,
        })

    output_dir.mkdir(parents=True, exist_ok=True)
    output_bytes = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows).encode("utf-8")
    output = output_dir / "test-inputs.jsonl"
    output.write_bytes(output_bytes)
    distribution = Counter(item["candidate_count"] for item in audit)
    manifest = {
        "schema": "localization-ranking-run-inputs-v1",
        "model_input_sha256": sha256(output_bytes),
        "source_input_sha256": sha256(original),
        "rows": len(rows),
        "seed": SEED,
        "candidate_order": "seeded shuffle after removing rank, heuristic, retrieval_rank, and source hashes",
        "code_evidence_order": "seeded shuffle after local reproduction traces, with uniform buggy-source evidence source label",
        "candidate_fields_exposed": list(CANDIDATE_KEYS),
        "path_name_and_excerpt_lengths_remain_task_content": True,
        "explicit_oracle_fields_found": False,
        "reference_files_opened": False,
        "candidate_count_distribution": dict(sorted(distribution.items())),
        "structural_target_association": "not auditable before sealed references are opened after generation freeze",
        "audit": audit,
        "status": "one_shot_model_inputs_frozen",
    }
    (output_dir / "freeze-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(freeze(args.source, args.out), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
