"""Reserve new cases without inspecting patches or loading a model/tokenizer.

This is a reservation/audit, deliberately NOT an input constructor.
All output directories are append-only: an existing destination is refused.
"""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

PROJECTS = {
    "development": ["Codec", "Csv", "Gson"],
    "sealed_evaluation": ["JacksonCore", "JacksonDatabind"],
}
HISTORICAL = {
    "v2_24": "results/localization-v2-one-shot-completed/localization-v2-one-shot-20261011T012904Z/test-inputs.jsonl",
    "v1_18": "datasets/localization-ranking-test-v4/test-inputs.jsonl",
    "validation_18": "datasets/localization-validation-answer-review-v3/review_packets.jsonl",
    "old_8": "results/localization-hf-eval-kaggle-v1-completed/localization-hf-eval-20261010T164922Z/validation-inputs.jsonl",
    "historical_reproduction": "datasets/defects4j-reproduction-v3/reproduction_packets.jsonl",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(row):
    for field in ("incident_id", "sample_id", "bug_id"):
        value = row.get(field)
        if value:
            match = re.fullmatch(r"(?:defects4j-)?([A-Za-z]+)-(\d+)", str(value))
            if match:
                return f"{match[1]}-{int(match[2])}"
    if row.get("project") and row.get("bug_id") is not None:
        return f"{row['project']}-{int(row['bug_id'])}"
    raise ValueError("Cannot resolve historical case identity")


def run(root, out, protocol):
    if out.exists():
        raise FileExistsError(out)
    historical, hashes = {}, {}
    for name, relative in HISTORICAL.items():
        path = root / relative
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        historical[name] = {canonical(row) for row in rows}
        hashes[name] = {"path": relative, "sha256": sha(path), "rows": len(rows), "unique_cases": len(historical[name])}
    excluded = set().union(*historical.values())
    catalogs, cases = {}, []
    for cohort, projects in PROJECTS.items():
        for project in projects:
            path = root / f"datasets/public-sources-20261009/Defects4J/framework/projects/{project}/active-bugs.csv"
            # Read identity column only; never inspect or export revision/target fields.
            with path.open(encoding="utf-8", newline="") as stream:
                reader = csv.DictReader(stream)
                if "bug.id" not in (reader.fieldnames or []):
                    raise ValueError(f"Missing bug.id: {path}")
                ids = sorted({int(row["bug.id"]) for row in reader})
            available = [bug for bug in ids if f"{project}-{bug}" not in excluded]
            if len(available) < 4:
                raise ValueError(f"Too few unused active IDs: {project}")
            catalogs[project] = {"sha256": sha(path), "active_id_count": len(ids)}
            for bug in available[:4]:
                incident = f"{project}-{bug}"
                worktree = root / f"datasets/defects4j-reproduction-v3/artifacts/{incident}/worktree"
                trigger = path.parent / "trigger_tests" / str(bug)
                cases.append({"incident_id": incident, "project": project, "bug_id": bug,
                              "cohort": cohort, "historical_worktree_exists": worktree.is_dir(),
                              "official_trigger_trace_exists": trigger.is_file(),
                              "prompt_tokens": None, "candidate_count": None,
                              "construction_status": "pending_verified_buggy_source_and_recorded_trace"})
    selected = {row["incident_id"] for row in cases}
    intersections = {name: sorted(selected & ids) for name, ids in historical.items()}
    if any(intersections.values()):
        raise ValueError("Historical overlap")
    development = set(PROJECTS["development"])
    evaluation = set(PROJECTS["sealed_evaluation"])
    if development & evaluation:
        raise ValueError("Project leakage")
    out.mkdir(parents=True, exist_ok=False)
    queue = out / "reservation.jsonl"
    queue.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in cases), encoding="utf-8")
    manifest = {"schema": "hybrid-localization-phase1-reservation-v1", "date": "2026-10-11",
                "protocol_sha256": sha(protocol), "reservation_sha256": sha(queue),
                "historical_sources": hashes, "catalogs": catalogs, "intersections": intersections,
                "project_split": PROJECTS, "cases": cases, "reserved_rows": len(cases),
                "frozen_model_input_rows": 0, "references_opened": False,
                "model_loaded": False, "model_generation_executed": False,
                "construction_blocked": True,
                "blocked_reason": "Fresh buggy sources and recorded traces unavailable in checked artifact locations; WSL status command returned E_ACCESSDENIED.",
                "semantic_relevance_human_validated": False, "status": "prototype"}
    dest = out / "manifest.json"
    dest.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"reserved_rows": len(cases), "cases": [row["incident_id"] for row in cases],
                      "intersections": intersections, "reservation_sha256": sha(queue),
                      "manifest_sha256": sha(dest), "protocol_sha256": sha(protocol)}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("training_kaggle"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--protocol", type=Path, required=True)
    args = parser.parse_args()
    run(args.root, args.out, args.protocol)
