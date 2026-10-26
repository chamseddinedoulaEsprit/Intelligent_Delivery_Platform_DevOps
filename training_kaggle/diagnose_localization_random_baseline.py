"""Repeated random-ranking diagnostic for a frozen weak-label localization run.

This is a post-hoc baseline analysis only: it does not generate model outputs,
alter prompts, or write into the original Kaggle result directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def percentile(sorted_values: list[float], p: float) -> float:
    if not sorted_values:
        return 0.0
    index = round((len(sorted_values) - 1) * p)
    return sorted_values[index]


def summarize(values: list[float]) -> dict[str, float]:
    ordered = sorted(values)
    return {
        "mean": sum(values) / len(values),
        "simulation_percentile_2_5": percentile(ordered, 0.025),
        "simulation_percentile_97_5": percentile(ordered, 0.975),
    }


def load_cases(scored_path: Path) -> list[dict]:
    by_incident: dict[str, dict] = {}
    for line_no, line in enumerate(scored_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("condition") != "A" or row.get("model_variant") != "base":
            continue
        incident = row["incident_id"]
        request = row["request"]
        # Deduplicate file paths: ranking the same path twice is not a distinct
        # localization choice. Preserve the original model outputs unchanged.
        files = list(dict.fromkeys(
            c["file"] for c in request.get("tool_outputs", {}).get("candidates", [])
            if isinstance(c, dict) and isinstance(c.get("file"), str)
        ))
        targets = set(row.get("weak_targets", []))
        if not files:
            raise ValueError(f"No candidate files on line {line_no} ({incident})")
        by_incident[incident] = {
            "incident_id": incident,
            "candidate_count_unique": len(files),
            "candidate_count_raw": len(request.get("tool_outputs", {}).get("candidates", [])),
            "duplicate_candidate_rows": len(request.get("tool_outputs", {}).get("candidates", [])) - len(files),
            "patch_target_candidates": sorted(set(files) & targets),
            "patch_targets": sorted(targets),
            "random_top1_probability": len(set(files) & targets) / len(files),
            "files": files,
        }
    if not by_incident:
        raise ValueError("No A/base cases found in scored_generations.jsonl")
    return [by_incident[key] for key in sorted(by_incident)]


def run(cases: list[dict], draws: int, seed: int) -> dict:
    rng = random.Random(seed)
    per_metric = {key: [] for key in ("top1", "top3", "mrr")}
    for _ in range(draws):
        scores = {key: [] for key in per_metric}
        for case in cases:
            ranked = list(case["files"])
            rng.shuffle(ranked)
            targets = set(case["patch_targets"])
            rank = next((i + 1 for i, path in enumerate(ranked) if path in targets), None)
            scores["top1"].append(float(rank == 1))
            scores["top3"].append(float(rank is not None and rank <= 3))
            scores["mrr"].append(1.0 / rank if rank else 0.0)
        for key, values in scores.items():
            per_metric[key].append(sum(values) / len(values))
    return {
        "schema": "localization-repeated-random-baseline-v1",
        "draws": draws,
        "seed": seed,
        "independent_incidents": len(cases),
        "label_semantics": "weak patch-file overlap, not causal truth",
        "deduplication": "unique candidate file paths per incident before random ranking",
        "metrics": {key: summarize(values) for key, values in per_metric.items()},
        "cases": [{k: v for k, v in case.items() if k != "files"} for case in cases],
        "limitations": [
            "Only eight fixed validation incidents across three projects.",
            "Candidate sets are small; some contain a single unique file, making random ranking trivially succeed when that file overlaps the patch.",
            "Simulation percentiles describe random-ranking variability on these cases, not uncertainty about causal correctness or generalization.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--draws", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=20261010)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.draws < 1:
        parser.error("--draws must be positive")
    scored = args.run_dir / "scored_generations.jsonl"
    if not scored.is_file():
        parser.error(f"Missing {scored}")
    result = run(load_cases(scored), args.draws, args.seed)
    result["source_scored_generations_sha256"] = sha256(scored)
    result["source_run_config_sha256"] = sha256(args.run_dir / "run_config.json")
    output = args.out or (args.run_dir / "diagnostic" / "repeated-random-baseline.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(output), "metrics": result["metrics"], "cases": len(result["cases"])}, indent=2))


if __name__ == "__main__":
    main()
