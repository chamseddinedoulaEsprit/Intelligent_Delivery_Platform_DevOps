"""Export an unfilled human-review CSV from a frozen Qwen localization run.

This utility verifies run hashes and reads generations only. It deliberately
does not read patch targets or other reference labels, and leaves all human
judgment fields blank.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


FIELDS = [
    "incident_id",
    "model_status",
    "model_ranked_files_json",
    "model_evidence_ids_json",
    "model_explanation",
    "guard_accepted",
    "rejected_by_guard",
    "model_abstained",
    "generated_tokens",
    "stop_reason",
    "human_evidence_exists",
    "human_evidence_supports_explanation",
    "human_candidate_relevance",
    "human_abstention_appropriate",
    "bm25_distractor_id",
    "bm25_distractor_path",
    "human_bm25_distractor_near_bug",
    "human_bm25_distractor_actually_related",
    "human_notes",
    "reviewer",
    "reviewed_at",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    hashes_path = args.run / "output_hashes.json"
    hash_manifest = json.loads(hashes_path.read_text(encoding="utf-8"))
    for item in hash_manifest["files"]:
        path = args.run / item["path"]
        if not path.is_file():
            raise SystemExit(f"Missing frozen artifact: {item['path']}")
        if path.stat().st_size != item["bytes"] or sha256(path) != item["sha256"]:
            raise SystemExit(f"Frozen artifact hash/size mismatch: {item['path']}")

    generation_path = args.run / "generations.jsonl"
    rows = [json.loads(line) for line in generation_path.read_text(encoding="utf-8").splitlines() if line]
    if len(rows) != 24 or len({row["incident_id"] for row in rows}) != 24:
        raise SystemExit(f"Expected 24 unique generations, got {len(rows)}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            parsed = row.get("parsed") or {}
            writer.writerow(
                {
                    "incident_id": row["incident_id"],
                    "model_status": parsed.get("status", ""),
                    "model_ranked_files_json": json.dumps(parsed.get("ranked_files", []), ensure_ascii=False),
                    "model_evidence_ids_json": json.dumps(parsed.get("evidence_ids", []), ensure_ascii=False),
                    "model_explanation": parsed.get("explanation", ""),
                    "guard_accepted": row.get("guard_accepted", False),
                    "rejected_by_guard": row.get("rejected_by_guard", False),
                    "model_abstained": row.get("model_abstained", False),
                    "generated_tokens": row.get("generated_tokens", ""),
                    "stop_reason": row.get("stop_reason", ""),
                    # Human review fields intentionally remain blank.
                }
            )
    print(f"Wrote {len(rows)} review rows to {args.out}")
    print(f"Frozen generations SHA256: {sha256(generation_path)}")
    print(f"Review CSV SHA256: {sha256(args.out)}")


if __name__ == "__main__":
    main()
