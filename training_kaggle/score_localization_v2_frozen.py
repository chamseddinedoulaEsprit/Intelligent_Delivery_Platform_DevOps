"""Score frozen localization-v2 generations after the pre-score target audit.

This script reads the already frozen inputs/generations and the separately
acquired Defects4J weak patch references. It never generates model output or
modifies the frozen artifacts. Patch overlap is weak supervision only.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "training_kaggle/results/localization-v2-one-shot-completed/localization-v2-one-shot-20261011T012904Z"
REF = ROOT / "training_kaggle/results/localization-v2-reference-extraction-kaggle-v1-completed/defects4j-reference-extraction-v1"
AUDIT = RUN / "pre-score-target-structure-audit-v3.json"
OUT = RUN / "diagnostic"
N_RANDOM = 10_000
N_BOOT = 10_000
RANDOM_SEED = 20261011
BOOT_SEED = 20261012


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9_$]+", text.casefold())


def bm25_order(request: dict, candidates: list[dict]) -> list[int]:
    evidence_by_id = {e.get("id"): e for e in request.get("evidence", [])}
    trace_parts = list(request.get("context", {}).get("failing_tests", []))
    trace_parts.extend(
        e.get("content", "") for e in request.get("evidence", [])
        if e.get("source") in {"official_failure_trace", "local_reproduction_trace", "upstream_recorded_trigger_trace"}
    )
    query = tokenize(" ".join(map(str, trace_parts)))
    docs = []
    for cand in candidates:
        ev = evidence_by_id.get(cand.get("evidence_id"), {})
        docs.append(tokenize(" ".join(str(x) for x in (cand.get("file", ""), cand.get("method", ""), ev.get("content", "")))))
    if not docs:
        return []
    n = len(docs)
    avgdl = sum(map(len, docs)) / max(n, 1)
    df = Counter(word for doc in docs for word in set(doc))
    scored = []
    for idx, doc in enumerate(docs):
        freq = Counter(doc)
        score = 0.0
        for word in query:
            tf = freq.get(word, 0)
            if not tf:
                continue
            idf = math.log(1 + (n - df[word] + .5) / (df[word] + .5))
            score += idf * tf * 2.2 / (tf + 1.2 * (.25 + .75 * len(doc) / max(avgdl, 1)))
        # Stable tie break is the already shuffled candidate order.
        scored.append((score, -idx, idx))
    return [idx for _, _, idx in sorted(scored, reverse=True)]


def rank_score(order_paths: list[str], targets: set[str]) -> tuple[float, float, float]:
    rank = next((i + 1 for i, path in enumerate(order_paths) if path in targets), None)
    return float(rank == 1), float(rank is not None and rank <= 3), (1.0 / rank if rank else 0.0)


def ci_percentile(values: list[float]) -> dict:
    vals = sorted(values)
    if not vals:
        return {"low": None, "high": None}
    return {"low": vals[int(.025 * (len(vals) - 1))], "high": vals[int(.975 * (len(vals) - 1))]}


def summarize(scores: list[tuple[float, float, float]]) -> dict:
    if not scores:
        return {"n": 0, "top1": None, "top3": None, "mrr": None}
    return {"n": len(scores), "top1": sum(s[0] for s in scores) / len(scores),
            "top3": sum(s[1] for s in scores) / len(scores),
            "mrr": sum(s[2] for s in scores) / len(scores)}


def paired_bootstrap(model_scores: list[tuple[float, float, float]],
                     base_scores: list[tuple[float, float, float]], seed: int) -> dict:
    assert len(model_scores) == len(base_scores)
    n = len(model_scores)
    rng = random.Random(seed)
    diffs = {metric: [] for metric in ("top1", "mrr")}
    for _ in range(N_BOOT):
        ix = [rng.randrange(n) for _ in range(n)]
        for metric, pos in (("top1", 0), ("mrr", 2)):
            diffs[metric].append(sum(model_scores[j][pos] - base_scores[j][pos] for j in ix) / n)
    return {metric: ci_percentile(values) for metric, values in diffs.items()}


def main():
    # Confirm the pre-score audit exists and explicitly says it did not read
    # generations or compute ranking scores before proceeding to scoring.
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["model_outputs_read"] is False and audit["ranking_metrics_computed"] is False
    assert audit["cases"] == 24

    run_hashes = json.loads((RUN / "output_hashes.json").read_text(encoding="utf-8"))["files"]
    verified_run_files = []
    for item in run_hashes:
        p = RUN / item["path"]
        assert p.stat().st_size == item["bytes"] and sha256(p) == item["sha256"], item["path"]
        verified_run_files.append(item)
    refs_manifest = json.loads((REF / "manifest.json").read_text(encoding="utf-8"))
    assert refs_manifest["rows"] == refs_manifest["patches_found"] == 24
    assert refs_manifest["resolved_revision"] == "8c16da8230843cdc918eaf4ddb449637f02b83c6"
    ref_hash_rows = json.loads((REF / "output_hashes.json").read_text(encoding="utf-8"))["files"]
    verified_ref_files = []
    for item in ref_hash_rows:
        p = REF / item["path"]
        assert p.stat().st_size == item["bytes"] and sha256(p) == item["sha256"], item["path"]
        verified_ref_files.append(item)

    inputs = read_jsonl(RUN / "test-inputs.jsonl")
    generations = read_jsonl(RUN / "generations.jsonl")
    targets_rows = read_jsonl(REF / "targets.jsonl")
    manifest = json.loads((RUN / "input-manifest.json").read_text(encoding="utf-8"))
    audit_by_id = {r["incident_id"]: r for r in audit["cases_detail"]}
    manifest_by_id = {r["incident_id"]: r for r in manifest["cases"]}
    targets_by_id = {r["incident_id"]: set(r["weak_source_targets"]) for r in targets_rows}
    gens_by_id = {g["incident_id"]: g for g in generations}
    assert len(inputs) == len(generations) == len(targets_rows) == 24
    assert set(gens_by_id) == set(targets_by_id) == set(audit_by_id)

    rows = []
    by_model = {k: [] for k in ("model", "first_shuffled", "selection_order", "bm25")}
    random_case_scores = {}
    accepted_by_project = Counter()
    rejection_reasons = Counter()
    abstentions = 0
    target_absent = 0
    not_evaluable_reasons = Counter()
    model_top1_by_id = {}

    for request in inputs:
        incident = request["incident_id"]
        gen = gens_by_id[incident]
        a = audit_by_id[incident]
        m = manifest_by_id[incident]
        candidates = request.get("tool_outputs", {}).get("candidates", [])
        paths = [c["file"] for c in candidates]
        targets = targets_by_id[incident]
        assert len(paths) == len(set(paths))
        assert paths == m["candidate_paths_after_shuffle"]
        assert set(targets) == set(a["weak_target_paths"])
        assert gen["guard_accepted"] is (not gen["rejected_by_guard"])
        assert gen["generated_tokens"] == len(gen["generated_token_ids"])

        reasons = []
        if not (targets & set(paths)):
            reasons.append("target_absent_from_pool")
            target_absent += 1
        if len(paths) < 3:
            reasons.append("fewer_than_3_distinct_source_candidates")
        if not a["prompt_under_4096"]:
            reasons.append("prompt_over_4096")
        evaluable = not reasons
        if reasons:
            not_evaluable_reasons.update(reasons)

        parsed = gen.get("guard_response") or {}
        predicted = parsed.get("ranked_files", []) if gen.get("guard_accepted") else []
        model_tuple = rank_score(predicted, targets) if evaluable else None
        first_tuple = rank_score(paths, targets) if evaluable else None
        selection_paths = m["candidate_paths_before_shuffle"]
        selection_tuple = rank_score(selection_paths, targets) if evaluable else None
        bm_order = bm25_order(request, candidates)
        bm_paths = [paths[i] for i in bm_order]
        bm_tuple = rank_score(bm_paths, targets) if evaluable else None

        if gen["rejected_by_guard"]:
            rejection_reasons.update(gen.get("guard_reasons", []) or ["unspecified_guard_rejection"])
        if gen["model_abstained"]:
            abstentions += 1
        accepted_by_project[a["project"]] += int(gen["guard_accepted"])
        model_top1_by_id[incident] = bool(model_tuple and model_tuple[0])

        rand_vals = []
        if evaluable:
            rng = random.Random(int(hashlib.sha256(f"{RANDOM_SEED}:{incident}".encode()).hexdigest()[:8], 16))
            draw_top1, draw_top3, draw_mrr = [], [], []
            for _ in range(N_RANDOM):
                shuffled = list(paths)
                rng.shuffle(shuffled)
                s = rank_score(shuffled, targets)
                draw_top1.append(s[0]); draw_top3.append(s[1]); draw_mrr.append(s[2])
            rand_vals = list(zip(draw_top1, draw_top3, draw_mrr))
            random_case_scores[incident] = tuple(sum(x[j] for x in rand_vals) / N_RANDOM for j in range(3))
            by_model["model"].append(model_tuple)
            by_model["first_shuffled"].append(first_tuple)
            by_model["selection_order"].append(selection_tuple)
            by_model["bm25"].append(bm_tuple)

        rows.append({
            "incident_id": incident, "project": a["project"], "evaluable": evaluable,
            "non_evaluable_reasons": reasons, "target_paths": sorted(targets),
            "target_present_in_pool": bool(targets & set(paths)), "candidate_count": len(paths),
            "model_status": parsed.get("status"), "guard_accepted": gen["guard_accepted"],
            "rejected_by_guard": gen["rejected_by_guard"], "guard_reasons": gen.get("guard_reasons", []),
            "model_abstained": gen["model_abstained"], "generated_tokens": gen["generated_tokens"],
            "stop_reason": gen["stop_reason"], "predicted_ranked_files": predicted,
            "first_shuffled_order": paths, "selection_order": selection_paths, "bm25_order": bm_paths,
            "model_scores": model_tuple, "first_shuffled_scores": first_tuple,
            "selection_order_scores": selection_tuple, "bm25_scores": bm_tuple,
            "random_mean_scores_10000_draws": random_case_scores.get(incident),
        })

    evaluable_rows = [r for r in rows if r["evaluable"]]
    projects = sorted({r["project"] for r in evaluable_rows})
    # Random MC distribution: for each draw, rank each evaluable case once;
    # aggregate over cases, retaining the draw distribution.
    random_distribution_rng = random.Random(RANDOM_SEED ^ 0x5A17)
    random_mc = {metric: [] for metric in ("top1", "top3", "mrr")}
    for _ in range(N_RANDOM):
        draw = []
        for row in evaluable_rows:
            paths = row["first_shuffled_order"]
            targets = set(row["target_paths"])
            order = list(paths)
            random_distribution_rng.shuffle(order)
            draw.append(rank_score(order, targets))
        sm = summarize(draw)
        for metric in random_mc:
            random_mc[metric].append(sm[metric])

    random_mean_list = [random_case_scores[r["incident_id"]] for r in evaluable_rows]
    model_list = [r["model_scores"] for r in evaluable_rows]
    first_list = [r["first_shuffled_scores"] for r in evaluable_rows]
    model_vs_first = paired_bootstrap(model_list, first_list, BOOT_SEED)
    model_vs_random = paired_bootstrap(model_list, random_mean_list, BOOT_SEED)
    by_project = {}
    for project in sorted({r["project"] for r in rows}):
        ps = [r for r in rows if r["project"] == project and r["evaluable"]]
        by_project[project] = {"evaluable_cases": len(ps)}
        for key in ("model", "first_shuffled", "selection_order", "bm25"):
            by_project[project][key] = summarize([r[f"{key}_scores"] for r in ps])
        by_project[project]["random_mean_over_10000_draws"] = summarize([random_case_scores[r["incident_id"]] for r in ps])

    discordance = {}
    for key in ("first_shuffled", "selection_order", "bm25"):
        wins = losses = ties = 0
        for row in evaluable_rows:
            model = row["model_scores"]
            base = row[f"{key}_scores"]
            if model[0] > base[0]: wins += 1
            elif model[0] < base[0]: losses += 1
            else: ties += 1
        discordance[key] = {"model_wins_top1": wins, "model_losses_top1": losses, "ties_top1": ties}
    wins = losses = ties = 0
    for row in evaluable_rows:
        model_hit = row["model_scores"][0]
        random_expected_hit = row["random_mean_scores_10000_draws"][0]
        if model_hit > random_expected_hit: wins += 1
        elif model_hit < random_expected_hit: losses += 1
        else: ties += 1
    discordance["random_per_case_expected_top1"] = {
        "model_wins_vs_expected_hit_probability": wins,
        "model_losses_vs_expected_hit_probability": losses,
        "ties": ties,
        "note": "Compares each binary model outcome with that case's Monte-Carlo mean random hit probability; not a single random draw."
    }

    aggregate = {key: summarize(vals) for key, vals in by_model.items()}
    aggregate["random_mean_over_10000_draws"] = summarize(random_mean_list)
    rule_cis = {
        "top1_vs_first_shuffled": model_vs_first["top1"],
        "mrr_vs_first_shuffled": model_vs_first["mrr"],
        "top1_vs_random_mean": model_vs_random["top1"],
        "mrr_vs_random_mean": model_vs_random["mrr"],
    }
    ci_positive = all(v["low"] is not None and v["low"] > 0 for v in rule_cis.values())
    beats_point = (
        aggregate["model"]["top1"] > aggregate["first_shuffled"]["top1"]
        and aggregate["model"]["mrr"] > aggregate["first_shuffled"]["mrr"]
        and aggregate["model"]["top1"] > aggregate["random_mean_over_10000_draws"]["top1"]
        and aggregate["model"]["mrr"] > aggregate["random_mean_over_10000_draws"]["mrr"]
    )
    decision = "non concluant" if len(evaluable_rows) < 12 else (
        "gain de classement retenu" if beats_point and ci_positive else "aucune valeur de classement démontrée"
    )
    result = {
        "schema": "localization-v2-postscore-analysis-v1",
        "input_sha256": sha256(RUN / "test-inputs.jsonl"),
        "generation_sha256": sha256(RUN / "generations.jsonl"),
        "pre_score_audit_sha256": sha256(AUDIT),
        "reference_manifest_sha256": sha256(REF / "manifest.json"),
        "reference_targets_sha256": sha256(REF / "targets.jsonl"),
        "verified_run_file_count": len(verified_run_files),
        "verified_reference_file_count": len(verified_ref_files),
        "cohort_cases": len(rows), "evaluable_cases": len(evaluable_rows),
        "target_absent_cases": target_absent, "non_evaluable_reasons": dict(not_evaluable_reasons),
        "evaluable_threshold": 12, "rule_decision": decision,
        "point_estimates_beat_required_baselines": beats_point,
        "all_four_paired_bootstrap_lows_positive": ci_positive,
        "bootstrap": {"method": "paired case bootstrap, percentile 95% CI", "draws": N_BOOT,
                      "seed_vs_first_shuffled": BOOT_SEED, "seed_vs_random_mean": BOOT_SEED,
                      "warnings": ["Case bootstrap ignores within-project correlation; intervals may be optimistic.",
                                   "Project-specific results are descriptive; do not draw a Time-only conclusion."]},
        "random_baseline": {"draws_per_case": N_RANDOM, "seed_derivation": "int(first 8 hex of SHA256(seed:incident_id))",
                            "seed": RANDOM_SEED, "aggregate_monte_carlo_distribution_95pct": {k: ci_percentile(v) for k,v in random_mc.items()}},
        "metrics_on_evaluable_cases": aggregate,
        "paired_top1_discordance": discordance,
        "paired_bootstrap_differences_model_minus_baseline": rule_cis,
        "by_project_descriptive": by_project,
        "compliance": {
            "json_schema_valid": sum(bool(g["json_schema_valid"]) for g in generations),
            "guard_accepted": sum(bool(g["guard_accepted"]) for g in generations),
            "rejected_by_guard": sum(bool(g["rejected_by_guard"]) for g in generations),
            "rejection_reasons": dict(rejection_reasons),
            "model_abstained": abstentions,
            "authorizes_execution_true": sum(bool((g.get("guard_response") or {}).get("authorizes_execution")) for g in generations),
            "all_stop_reasons": dict(Counter(g["stop_reason"] for g in generations)),
            "generated_tokens_total": sum(g["generated_tokens"] for g in generations),
            "status_counts": dict(Counter((g.get("guard_response") or {}).get("status", "invalid_or_missing") for g in generations)),
            "by_project": {project: {
                "cases": sum(r["project"] == project for r in rows),
                "guard_accepted": sum(r["project"] == project and r["guard_accepted"] for r in rows),
                "rejected_by_guard": sum(r["project"] == project and r["rejected_by_guard"] for r in rows),
                "model_abstained": sum(r["project"] == project and r["model_abstained"] for r in rows),
            } for project in sorted({r["project"] for r in rows})},
        },
        "limitations": ["Patch overlap is weak supervision, not causal ground truth.",
                        "Defects4J contamination in model pretraining is possible.",
                        "The candidate pool is mostly within the same package.",
                        "Code excerpts and traces were explicitly truncated.",
                        "BM25 shares the candidate pool and is non-independent.",
                        "The target class is named in the trace in many cases and the pre-score audit found other target-correlated structural signals."],
        "cases": rows,
    }
    OUT.mkdir(exist_ok=True)
    out_path = OUT / "localization-v2-postscore-analysis.json"
    out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    hash_path = OUT / "localization-v2-postscore-analysis.sha256"
    hash_path.write_text(f"{sha256(out_path)}  {out_path.name}\n", encoding="ascii")
    import csv
    case_by_id = {r["incident_id"]: r for r in rows}
    input_by_id = {r["incident_id"]: r for r in inputs}
    generation_by_id = gens_by_id
    csv_path = OUT / "LOCALIZATION_24_HUMAN_REVIEW_TEMPLATE_POSTSCORE_20261011.csv"
    columns = ["incident_id", "project", "evaluable_for_weak_ranking", "model_status",
               "model_ranked_files_json", "model_evidence_ids_json", "model_explanation",
               "guard_accepted", "rejected_by_guard", "guard_reasons", "model_abstained",
               "generated_tokens", "stop_reason", "bm25_top_file", "bm25_top_evidence_id",
               "human_evidence_exists", "human_evidence_supports_explanation",
               "human_candidate_relevance", "human_abstention_appropriate",
               "human_bm25_distractor_near_bug", "human_bm25_distractor_actually_related",
               "human_notes", "reviewer", "reviewed_at"]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for g in generations:
            incident = g["incident_id"]
            case = case_by_id[incident]
            req = input_by_id[incident]
            candidates = req.get("tool_outputs", {}).get("candidates", [])
            bm_idx = bm25_order(req, candidates)
            bm_candidate = candidates[bm_idx[0]] if bm_idx else {}
            response = g.get("guard_response") or {}
            writer.writerow({
                "incident_id": incident, "project": case["project"],
                "evaluable_for_weak_ranking": case["evaluable"],
                "model_status": response.get("status", ""),
                "model_ranked_files_json": json.dumps(response.get("ranked_files", []), ensure_ascii=False),
                "model_evidence_ids_json": json.dumps(response.get("evidence_ids", []), ensure_ascii=False),
                "model_explanation": response.get("explanation", ""),
                "guard_accepted": g["guard_accepted"], "rejected_by_guard": g["rejected_by_guard"],
                "guard_reasons": json.dumps(g.get("guard_reasons", []), ensure_ascii=False),
                "model_abstained": g["model_abstained"], "generated_tokens": g["generated_tokens"],
                "stop_reason": g["stop_reason"], "bm25_top_file": bm_candidate.get("file", ""),
                "bm25_top_evidence_id": bm_candidate.get("evidence_id", ""),
                # Deliberately blank: human judgments are not synthesized.
                "human_evidence_exists": "", "human_evidence_supports_explanation": "",
                "human_candidate_relevance": "", "human_abstention_appropriate": "",
                "human_bm25_distractor_near_bug": "", "human_bm25_distractor_actually_related": "",
                "human_notes": "", "reviewer": "", "reviewed_at": "",
            })
    csv_sha = sha256(csv_path)
    print(json.dumps({k: result[k] for k in (
        "cohort_cases", "evaluable_cases", "target_absent_cases", "rule_decision",
        "metrics_on_evaluable_cases", "paired_top1_discordance",
        "paired_bootstrap_differences_model_minus_baseline", "by_project_descriptive", "compliance")}, indent=2))
    print(f"RESULT={out_path}")
    print(f"SHA256={sha256(out_path)}")
    print(f"HUMAN_REVIEW_TEMPLATE={csv_path}")
    print(f"HUMAN_REVIEW_TEMPLATE_SHA256={csv_sha}")


if __name__ == "__main__":
    main()
