"""Offline paired diagnostics for the completed weak-patch localization run.

This script does not load a model or alter the archived generations. It scores
the saved outputs and simple candidate-order baselines against weak patch-file
labels, keeping schema validity separate from file overlap.
"""
import argparse
import json
import math
import re
from pathlib import Path

from training_kaggle.evaluate_frozen_localization import validate
from training_kaggle.inspect_localization_weak_corpus import inspect_weak_splits
from model_workflow.localization_guard import guard_localization_response


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def reciprocal_rank(ranked, target):
    for index, file_path in enumerate(ranked, 1):
        if file_path in target:
            return 1.0 / index
    return 0.0


def tokenize(text):
    return re.findall(r"[a-zA-Z_][a-zA-Z_0-9]*|\d+", text.lower())


def bm25_rank(request, k1=1.5, b=0.75):
    """Rank supplied candidate excerpts using per-incident BM25 (no patch data)."""
    candidates = request["tool_outputs"]["candidates"]
    evidence = request.get("evidence", [])
    traces = [e.get("content", "") for e in evidence if e.get("source") == "local_reproduction"]
    query = " ".join(traces + request.get("context", {}).get("failing_tests", []))
    q_terms = tokenize(query)
    docs = {}
    for candidate in candidates:
        path = candidate["file"]
        snippets = [e.get("content", "") for e in evidence if e.get("file") == path]
        docs[path] = tokenize(" ".join(snippets))
    n_docs = len(docs)
    avgdl = sum(map(len, docs.values())) / max(n_docs, 1)
    doc_terms = {path: {term: tokens.count(term) for term in set(tokens)} for path, tokens in docs.items()}
    df = {term: sum(term in freqs for freqs in doc_terms.values()) for term in set(q_terms)}
    scores = {}
    for path, tokens in docs.items():
        freqs = doc_terms[path]
        score = 0.0
        for term in q_terms:
            tf = freqs.get(term, 0)
            if not tf:
                continue
            idf = math.log(1 + (n_docs - df[term] + 0.5) / (df[term] + 0.5))
            denom = tf + k1 * (1 - b + b * len(tokens) / max(avgdl, 1))
            score += idf * tf * (k1 + 1) / denom
        scores[path] = score
    return sorted(scores, key=lambda path: (-scores[path], path)), scores


def summarize(name, rows, generations, valid_only):
    hits, rr, valid, cited_valid, in_candidates = [], [], [], [], []
    for row, generation in zip(rows, generations):
        answer = generation.get("parsed")
        schema_ok = generation.get("schema_valid") is True
        valid.append(schema_ok)
        request = json.loads(row["messages"][1]["content"])
        allowed = {c["file"] for c in request["tool_outputs"]["candidates"]}
        evidence = {item["id"] for item in request.get("evidence", [])}
        candidate_evidence = {c["evidence_id"] for c in request["tool_outputs"]["candidates"]}
        cited = set(answer.get("evidence_ids", [])) if isinstance(answer, dict) else set()
        cited_valid.append(bool(cited) and cited <= evidence and cited <= candidate_evidence)
        predicted = answer.get("ranked_files", []) if isinstance(answer, dict) else []
        in_candidates.append(bool(predicted) and set(predicted) <= allowed)
        if valid_only and not schema_ok:
            predicted = []
        rank_score = reciprocal_rank(predicted, row["weak_target_files"])
        rr.append(rank_score)
        hits.append(rank_score == 1.0)
    n = len(rows)
    return {
        "name": name,
        "cases": n,
        "schema_valid": sum(valid),
        "valid_nonempty_evidence_ids": sum(cited_valid),
        "nonempty_files_all_allowed": sum(in_candidates),
        "patch_top1": sum(hits) / n,
        "patch_top3": sum(x > 0 for x in rr) / n,
        "patch_mrr": sum(rr) / n,
        "scoring_policy": "schema-invalid outputs count as no localization" if valid_only else "ranked_files scored even when schema invalid",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", required=True)
    p.add_argument("--results", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    rows = inspect_weak_splits(a.data)["validation"]
    root = Path(a.results)
    base = read_jsonl(root / "base-generations.jsonl")
    adapter = read_jsonl(root / "weak_adapter-generations.jsonl")
    ids = [json.loads(row["messages"][1]["content"])["incident_id"] for row in rows]
    for name, gen in (("base", base), ("weak_adapter", adapter)):
        if [x.get("incident_id") for x in gen] != ids:
            raise ValueError(f"{name}: generation order/IDs do not match frozen validation corpus")

    base_all = summarize("base", rows, base, False)
    adapt_all = summarize("weak_adapter", rows, adapter, False)
    base_gated = summarize("base", rows, base, True)
    adapt_gated = summarize("weak_adapter", rows, adapter, True)
    heuristic = []
    random_top1, random_top3, random_mrr = [], [], []
    paired = []
    candidate_top1_hits, candidate_top3_hits, candidate_rr = [], [], []
    bm25_rr, bm25_details = [], []
    fail_closed = {"base": {"valid": 0, "abstentions": 0, "patch_hits": 0},
                   "weak_adapter": {"valid": 0, "abstentions": 0, "patch_hits": 0}}
    strict_guard = {"base": {"accepted": 0, "rejected": 0, "abstentions": 0, "patch_hits": 0, "rejection_reasons": {}},
                    "weak_adapter": {"accepted": 0, "rejected": 0, "abstentions": 0, "patch_hits": 0, "rejection_reasons": {}}}
    for row, bg, ag in zip(rows, base, adapter):
        req = json.loads(row["messages"][1]["content"])
        candidates = sorted(req["tool_outputs"]["candidates"], key=lambda x: x["rank"])
        target = row["weak_target_files"]
        ordered = [c["file"] for c in candidates]
        hrr = reciprocal_rank(ordered, target)
        heuristic.append(hrr)
        candidate_top1_hits.append(bool(ordered and ordered[0] in target))
        candidate_top3_hits.append(any(x in target for x in ordered[:3]))
        candidate_rr.append(hrr)
        bm25_files, bm25_scores = bm25_rank(req)
        brr = reciprocal_rank(bm25_files, target)
        bm25_rr.append(brr)
        bm25_details.append({"incident_id": req["incident_id"], "ranked_files": bm25_files,
                             "top1_hit": brr == 1.0, "reciprocal_rank": brr,
                             "scores": bm25_scores})
        n = len(ordered)
        random_top1.append(1 / n)
        random_top3.append(min(3, n) / n)
        random_mrr.append(sum(1 / k for k in range(1, n + 1)) / n)
        def hit(item):
            answer = item.get("parsed") or {}
            return reciprocal_rank(answer.get("ranked_files", []), target) == 1.0
        bh, ah = hit(bg), hit(ag)
        for model_name, generation in (("base", bg), ("weak_adapter", ag)):
            guarded_result = guard_localization_response(generation.get("response", ""), req)
            bucket = strict_guard[model_name]
            bucket["accepted"] += guarded_result["accepted"]
            bucket["rejected"] += not guarded_result["accepted"]
            bucket["abstentions"] += guarded_result["response"]["status"] == "insufficient_evidence"
            bucket["patch_hits"] += reciprocal_rank(guarded_result["response"]["ranked_files"], target) == 1.0
            for reason in guarded_result["errors"]:
                bucket["rejection_reasons"][reason] = bucket["rejection_reasons"].get(reason, 0) + 1
            if generation.get("schema_valid") is True:
                guarded = generation.get("parsed")
            else:
                # Fail closed: reject incomplete/invalid candidate and abstain.
                # Never synthesize evidence IDs or promote an invalid answer.
                guarded = {"task": "fault_localization", "status": "insufficient_evidence",
                           "ranked_files": [], "evidence_ids": [],
                           "explanation": "Réponse rejetée par le validateur : preuves ou schéma insuffisants.",
                           "confidence": None, "authorizes_execution": False}
            parsed, errors = validate(json.dumps(guarded, ensure_ascii=False), req)
            if errors:
                raise ValueError(f"Fail-closed response invalid for {req['incident_id']}: {errors}")
            fail_closed[model_name]["valid"] += 1
            fail_closed[model_name]["abstentions"] += parsed["status"] == "insufficient_evidence"
            fail_closed[model_name]["patch_hits"] += reciprocal_rank(
                parsed["ranked_files"], row["weak_target_files"]) == 1.0
        b_schema_hit = bg.get("schema_valid") is True and bh
        a_schema_hit = ag.get("schema_valid") is True and ah
        paired.append({"incident_id": req["incident_id"], "base_patch_top1": bh,
                       "adapter_patch_top1": ah,
                       "pair": "both_hit" if bh and ah else "base_only" if bh else "adapter_only" if ah else "neither",
                       "base_schema_gated_top1": b_schema_hit,
                       "adapter_schema_gated_top1": a_schema_hit})

    report = {
        "schema": "localization-weak-run-diagnostic-v1",
        "label_semantics": "weak patch-file overlap only; not causal localization",
        "deterministic_saved_generation": True,
        "new_model_inference": False,
        "cases": ids,
        "base_raw_files": base_all,
        "adapter_raw_files": adapt_all,
        "base_schema_gated": base_gated,
        "adapter_schema_gated": adapt_gated,
        "paired_patch_top1": {
            "base_only_cases": [x["incident_id"] for x in paired if x["pair"] == "base_only"],
            "adapter_only_cases": [x["incident_id"] for x in paired if x["pair"] == "adapter_only"],
            "both_hit_cases": [x["incident_id"] for x in paired if x["pair"] == "both_hit"],
            "neither_cases": [x["incident_id"] for x in paired if x["pair"] == "neither"],
            "schema_gated_base_only_cases": [x["incident_id"] for x in paired if x["base_schema_gated_top1"] and not x["adapter_schema_gated_top1"]],
            "schema_gated_adapter_only_cases": [x["incident_id"] for x in paired if x["adapter_schema_gated_top1"] and not x["base_schema_gated_top1"]],
            "schema_gated_both_hit_cases": [x["incident_id"] for x in paired if x["base_schema_gated_top1"] and x["adapter_schema_gated_top1"]],
            "case_details": paired,
            "note": "only discordant cases distinguish systems; n=8 gives very low precision",
        },
        "candidate_order_baseline": {
            "description": "first candidates in the supplied precomputed heuristic rank; this is a diagnostic baseline, not a BM25 run",
            "top1": sum(x == 1 for x in heuristic) / len(heuristic),
            "top3": sum(x > 0 for x in heuristic) / len(heuristic),
            "mrr": sum(heuristic) / len(heuristic),
            "top1_hit_count": sum(candidate_top1_hits),
            "top3_hit_count": sum(candidate_top3_hits),
        },
        "bm25_candidate_excerpt_baseline": {
            "description": "Okapi BM25 ranks only supplied source excerpts; query is local failure trace plus failing test names; no patch metadata is used",
            "parameters": {"k1": 1.5, "b": 0.75, "tokenizer": "lowercase identifiers/numbers regex", "tie_break": "file path lexical"},
            "top1": sum(x == 1 for x in bm25_rr) / len(bm25_rr),
            "top3": sum(x > 0 for x in bm25_rr) / len(bm25_rr),
            "mrr": sum(bm25_rr) / len(bm25_rr),
            "per_case": bm25_details,
            "limitations": "per-incident candidate set is tiny; one-candidate cases are trivial; lexical evidence does not imply causality",
        },
        "fail_closed_guardrail_simulation": {
            "description": "keep schema-valid responses; turn invalid outputs into explicit abstentions; do not invent citations",
            "base": {**fail_closed["base"], "patch_top1": fail_closed["base"]["patch_hits"] / len(rows)},
            "weak_adapter": {**fail_closed["weak_adapter"], "patch_top1": fail_closed["weak_adapter"]["patch_hits"] / len(rows)},
            "note": "offline transformation of archived generations, not a new model run; 100% schema compliance is obtained by abstaining on invalid outputs, while weak-label localization stays unchanged",
        },
        "strict_file_evidence_guard": {
            "description": "run the new fail-closed guard on archived outputs; candidate files must cite their mapped candidate evidence ID",
            "base": {**strict_guard["base"], "conforming_responses_after_guard": len(rows), "patch_top1": strict_guard["base"]["patch_hits"] / len(rows)},
            "weak_adapter": {**strict_guard["weak_adapter"], "conforming_responses_after_guard": len(rows), "patch_top1": strict_guard["weak_adapter"]["patch_hits"] / len(rows)},
            "note": "rejected model outputs become explicit abstentions; acceptance is contract-level only, not semantic evidence validation",
        },
        "uniform_random_reference_expected": {
            "description": "expectation under uniformly random ordering of each example's candidate list; analytic, not sampled",
            "top1": sum(random_top1) / len(random_top1),
            "top3": sum(random_top3) / len(random_top3),
            "mrr": sum(random_mrr) / len(random_mrr),
        },
        "limitations": [
            "BM25 here is an intentionally small candidate-excerpt lexical baseline, not a repository-wide code search index.",
            "Candidate-order baseline evaluates candidate generation/ranking supplied to the model, not causal truth.",
            "Repeated stochastic generations were not run: archived evaluator uses do_sample=false; rerunning deterministic decoding is not an independent sample.",
            "Citation IDs can be checked for membership, but this does not establish semantic support.",
        ],
    }
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
