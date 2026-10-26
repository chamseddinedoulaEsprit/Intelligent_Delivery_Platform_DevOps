"""Classify frozen HF condition-B cases without regenerating model outputs."""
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


def classify(row: dict) -> dict:
    request = row["request"]
    raw_candidates = request.get("tool_outputs", {}).get("candidates", [])
    candidates = list(dict.fromkeys(
        c["file"] for c in raw_candidates
        if isinstance(c, dict) and isinstance(c.get("file"), str)
    ))
    parsed = row.get("raw_parsed")
    ranked = parsed.get("ranked_files", []) if isinstance(parsed, dict) else []
    targets = sorted(set(row.get("weak_targets", [])))
    top1 = ranked[0] if ranked else None
    guard_errors = row.get("guard_errors", [])

    if row.get("model_abstained"):
        outcome = "model_abstained"
    elif guard_errors or row.get("rejected_by_guard"):
        outcome = "rejected_by_guard"
    elif any(path not in candidates for path in ranked):
        outcome = "file_out_of_list"
    elif top1 not in targets:
        outcome = "wrong_file_chosen"
    else:
        outcome = "top1_weak_patch_overlap"

    return {
        "condition": "B",
        "model": row["model_variant"],
        "incident_id": row["incident_id"],
        "candidate_set_type": "unique_candidate_path" if len(candidates) == 1 else "multiple_distinct_candidate_paths",
        "distinct_candidate_count": len(candidates),
        "candidate_files": candidates,
        "raw_candidate_rows": len(raw_candidates),
        "duplicate_candidate_rows": len(raw_candidates) - len(candidates),
        "raw_status": parsed.get("status") if isinstance(parsed, dict) else None,
        "raw_ranked_files": ranked,
        "top1_file": top1,
        "weak_patch_targets": targets,
        "top1_weak_patch_overlap": row.get("patch_top1"),
        "json_schema_valid": row.get("json_schema_valid"),
        "allowed_files_valid": row.get("allowed_files_valid"),
        "evidence_ids_valid": row.get("evidence_ids_valid"),
        "authorizes_execution_false": row.get("authorizes_execution_false"),
        "guard_accepted": row.get("guard_accepted"),
        "rejected_by_guard": row.get("rejected_by_guard"),
        "guard_errors": guard_errors,
        "model_abstained": row.get("model_abstained"),
        "outcome": outcome,
        "label_semantics": "weak patch-file overlap only; not causal truth",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    source = args.run_dir / "scored_generations.jsonl"
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line.strip()]
    selected = [row for row in rows if row.get("condition") == "B"]
    cases = [classify(row) for row in selected]
    cases.sort(key=lambda r: (r["incident_id"], r["model"]))

    # Deliberately provide per-case records only. In particular, do not compute
    # or report an aggregate ranking score for single-candidate cases.
    report = {
        "schema": "localization-hf-condition-b-case-audit-v1",
        "source_scored_generations_sha256": sha256(source),
        "case_count": len(cases),
        "aggregate_ranking_metrics": "not_reported_by_design",
        "cases": cases,
    }
    output = args.out or (args.run_dir / "diagnostic" / "condition-b-case-audit.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(cases)} per-model case records to {output}")


if __name__ == "__main__":
    main()
