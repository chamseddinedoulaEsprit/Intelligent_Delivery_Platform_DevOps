"""Pre-score audit of weak targets against frozen visible-input structure.

This script intentionally never reads `generations.jsonl` and computes no
model/baseline ranking score. It reports whether weak patch targets are in the
frozen candidate pool and their structural relations to the prompt fields.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def package(path: str) -> str:
    return path.replace("\\", "/").rsplit("/", 1)[0]


def common_package_depth(left: str, right: str) -> int:
    a, b = package(left).split("/"), package(right).split("/")
    depth = 0
    for x, y in zip(a, b):
        if x != y:
            break
        depth += 1
    return depth


def name_tokens(value: str) -> set[str]:
    value = value.rsplit("/", 1)[-1]
    value = re.sub(r"\.(java|scala|kt)$", "", value, flags=re.I)
    return {x.lower() for x in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?=[A-Z][a-z]|\b)|\d+", value)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--references", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    run = args.run
    refroot = args.references
    # Validate the already frozen inference artifacts and input hashes first.
    output_hashes = json.loads((run / "output_hashes.json").read_text(encoding="utf-8"))
    for item in output_hashes["files"]:
        file = run / item["path"]
        if not file.is_file() or file.stat().st_size != item["bytes"] or sha256(file) != item["sha256"]:
            raise SystemExit(f"Frozen run artifact mismatch: {item['path']}")
    # Verify acquired reference files against their own manifest; no model outputs are read.
    ref_hashes = json.loads((refroot / "output_hashes.json").read_text(encoding="utf-8"))
    for item in ref_hashes["files"]:
        file = refroot / item["path"]
        if not file.is_file() or file.stat().st_size != item["bytes"] or sha256(file) != item["sha256"]:
            raise SystemExit(f"Reference artifact mismatch: {item['path']}")

    targets = {r["incident_id"]: r for r in read_jsonl(refroot / "targets.jsonl")}
    inputs = {r["incident_id"]: r for r in read_jsonl(run / "test-inputs.jsonl")}
    frozen = json.loads((run / "input-manifest.json").read_text(encoding="utf-8"))
    frozen_cases = {r["incident_id"]: r for r in frozen["cases"]}
    if not (len(targets) == len(inputs) == len(frozen_cases) == 24) or set(targets) != set(inputs) or set(targets) != set(frozen_cases):
        raise SystemExit("Frozen 24-case IDs do not match the acquired reference IDs")

    rows = []
    for incident_id in sorted(inputs):
        inp, meta, label = inputs[incident_id], frozen_cases[incident_id], targets[incident_id]
        target_paths = sorted(set(label["weak_source_targets"]))
        before = meta["candidate_paths_before_shuffle"]
        after = meta["candidate_paths_after_shuffle"]
        lengths = meta["excerpt_component_tokens_by_file"]
        failing = inp["context"].get("failing_tests", [])
        # In the frozen request schema, evidence rows are ordered and their IDs
        # are referenced from context; the first evidence row is the trace.
        trace = inp.get("evidence", [{}])[0].get("content", "")
        candidate_targets = [t for t in target_paths if t in after]
        target_positions = {t: {"selection_order_rank": before.index(t) + 1, "shuffled_rank": after.index(t) + 1, "excerpt_tokens": lengths.get(t)} for t in candidate_targets}
        non_target_lengths = [n for p, n in lengths.items() if p in after and p not in candidate_targets]
        target_lengths = [lengths[t] for t in candidate_targets if t in lengths]
        target_is_unique_longest = bool(target_lengths and non_target_lengths and target_lengths.count(max(target_lengths)) == 1 and max(target_lengths) > max(non_target_lengths))
        target_is_unique_shortest = bool(target_lengths and non_target_lengths and target_lengths.count(min(target_lengths)) == 1 and min(target_lengths) < min(non_target_lengths))
        trace_classes = []
        for t in target_paths:
            cls = Path(t).stem
            if cls and cls in trace:
                trace_classes.append(cls)
        name_similarities = []
        for test in failing:
            test_cls = test.split("::", 1)[0].rsplit(".", 1)[-1]
            test_tokens = name_tokens(test_cls)
            for candidate in after:
                candidate_tokens = name_tokens(candidate)
                union = test_tokens | candidate_tokens
                name_similarities.append({"test_class": test_cls, "candidate_file": candidate, "is_weak_target": candidate in candidate_targets, "jaccard_name_tokens": (len(test_tokens & candidate_tokens) / len(union)) if union else 0.0})
        package_depths = {t: {p: common_package_depth(t, p) for p in after} for t in target_paths}
        target_name_top = False
        target_name_unique = False
        for test in failing:
            cls = test.split("::", 1)[0].rsplit(".", 1)[-1]
            comparisons = [x for x in name_similarities if x["test_class"] == cls]
            target_scores = [x["jaccard_name_tokens"] for x in comparisons if x["is_weak_target"]]
            other_scores = [x["jaccard_name_tokens"] for x in comparisons if not x["is_weak_target"]]
            if target_scores and other_scores and max(target_scores) > 0 and max(target_scores) >= max(other_scores):
                target_name_top = True
            if target_scores and other_scores and max(target_scores) > max(other_scores):
                target_name_unique = True
        target_package_match_count = max(
            (sum(package(t) == package(c) for c in after) for t in candidate_targets),
            default=0,
        )
        target_package_is_majority = bool(candidate_targets and target_package_match_count * 2 >= len(after))
        rows.append({
            "incident_id": incident_id,
            "project": inp["context"]["project"],
            "prompt_tokens": meta["prompt_tokens"],
            "prompt_under_4096": meta["prompt_tokens"] <= 4096,
            "source_candidate_count": len(set(after)),
            "weak_target_paths": target_paths,
            "target_present_in_candidate_pool": bool(candidate_targets),
            "candidate_target_paths": candidate_targets,
            "target_positions": target_positions,
            "trace_mentions_target_class_name": trace_classes,
            "target_vs_candidate_excerpt_length": {
                "target_lengths": target_lengths,
                "non_target_lengths": non_target_lengths,
                "target_unique_longest": target_is_unique_longest,
                "target_unique_shortest": target_is_unique_shortest,
            },
            "test_target_name_similarity": name_similarities,
            "common_package_depth_by_target": package_depths,
            "target_ties_or_leads_test_name_similarity": target_name_top,
            "target_unique_best_test_name_similarity": target_name_unique,
            "target_package_match_count_in_pool": target_package_match_count,
            "target_package_shared_by_majority_of_pool": target_package_is_majority,
            "model_output_read": False,
            "ranking_scores_computed": False,
        })

    groups = {}
    for project in ("Compress", "Jsoup", "Time"):
        part = [r for r in rows if r["project"] == project]
        groups[project] = {
            "cases": len(part),
            "target_present": sum(r["target_present_in_candidate_pool"] for r in part),
            "target_absent": sum(not r["target_present_in_candidate_pool"] for r in part),
            "trace_mentions_target_class": sum(bool(r["trace_mentions_target_class_name"]) for r in part),
            "target_unique_longest_excerpt": sum(r["target_vs_candidate_excerpt_length"]["target_unique_longest"] for r in part),
            "target_unique_shortest_excerpt": sum(r["target_vs_candidate_excerpt_length"]["target_unique_shortest"] for r in part),
            "target_first_in_selection_order": sum(any(x["selection_order_rank"] == 1 for x in r["target_positions"].values()) for r in part),
            "target_first_after_shuffle": sum(any(x["shuffled_rank"] == 1 for x in r["target_positions"].values()) for r in part),
            "target_ties_or_leads_test_name_similarity": sum(r["target_ties_or_leads_test_name_similarity"] for r in part),
            "target_unique_best_test_name_similarity": sum(r["target_unique_best_test_name_similarity"] for r in part),
            "target_package_shared_by_majority_of_pool": sum(r["target_package_shared_by_majority_of_pool"] for r in part),
        }
    summary = {
        "schema": "localization-v2-target-structure-audit-v1",
        "inference_run_sha256": sha256(run / "generations.jsonl"),
        "frozen_inputs_sha256": sha256(run / "test-inputs.jsonl"),
        "reference_manifest_sha256": sha256(refroot / "manifest.json"),
        "cases": len(rows),
        "target_present": sum(r["target_present_in_candidate_pool"] for r in rows),
        "target_absent": sum(not r["target_present_in_candidate_pool"] for r in rows),
        "evaluable_by_frozen_count_and_length_only": sum(r["target_present_in_candidate_pool"] and r["source_candidate_count"] >= 3 and r["prompt_under_4096"] for r in rows),
        "target_weak_label_semantics": "file overlap with the Defects4J source patch; not causal ground truth",
        "structural_signals": {
            "trace_mentions_target_class": sum(bool(r["trace_mentions_target_class_name"]) for r in rows),
            "target_unique_longest_excerpt": sum(r["target_vs_candidate_excerpt_length"]["target_unique_longest"] for r in rows),
            "target_unique_shortest_excerpt": sum(r["target_vs_candidate_excerpt_length"]["target_unique_shortest"] for r in rows),
            "target_first_in_selection_order": sum(any(x["selection_order_rank"] == 1 for x in r["target_positions"].values()) for r in rows),
            "target_first_after_shuffle": sum(any(x["shuffled_rank"] == 1 for x in r["target_positions"].values()) for r in rows),
            "target_ties_or_leads_test_name_similarity": sum(r["target_ties_or_leads_test_name_similarity"] for r in rows),
            "target_unique_best_test_name_similarity": sum(r["target_unique_best_test_name_similarity"] for r in rows),
            "target_package_shared_by_majority_of_pool": sum(r["target_package_shared_by_majority_of_pool"] for r in rows),
        },
        "by_project": groups,
        "ranking_metrics_computed": False,
        "model_outputs_read": False,
        "cases_detail": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("cases", "target_present", "target_absent", "evaluable_by_frozen_count_and_length_only", "structural_signals", "by_project", "ranking_metrics_computed", "model_outputs_read")}, indent=2, ensure_ascii=False))
    print("audit_sha256", sha256(args.out))


if __name__ == "__main__":
    main()
