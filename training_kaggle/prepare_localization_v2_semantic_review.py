"""Prepare a human review worksheet from frozen model-visible data only.

No patch, target label, or reference artifact is read. Human judgment columns
are deliberately left blank; deterministic evidence-ID checks are reported
separately from semantic support judgments.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "training_kaggle/results/localization-v2-one-shot-completed/localization-v2-one-shot-20261011T012904Z"
DIAG = RUN / "diagnostic"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9_$]+", text.casefold())


def bm25_first(request: dict) -> tuple[str, str]:
    candidates = request.get("tool_outputs", {}).get("candidates", [])
    by_id = {e.get("id"): e for e in request.get("evidence", [])}
    trace_parts = list(request.get("context", {}).get("failing_tests", []))
    trace_parts.extend(e.get("content", "") for e in request.get("evidence", [])
                       if e.get("source") in {"official_failure_trace", "local_reproduction_trace", "upstream_recorded_trigger_trace"})
    query = tokens(" ".join(map(str, trace_parts)))
    docs = [tokens(" ".join(str(x) for x in (c.get("file", ""), c.get("method", ""),
                                              by_id.get(c.get("evidence_id"), {}).get("content", ""))))
            for c in candidates]
    if not docs:
        return "", ""
    n = len(docs)
    avgdl = sum(map(len, docs)) / n
    df = Counter(word for doc in docs for word in set(doc))
    scores = []
    for i, doc in enumerate(docs):
        freq = Counter(doc)
        score = 0.0
        for word in query:
            tf = freq.get(word, 0)
            if tf:
                idf = math.log(1 + (n - df[word] + .5) / (df[word] + .5))
                score += idf * tf * 2.2 / (tf + 1.2 * (.25 + .75 * len(doc) / max(avgdl, 1)))
        scores.append((score, -i, i))
    idx = max(scores)[2]
    return candidates[idx].get("file", ""), candidates[idx].get("evidence_id", "")


def main():
    # Integrity-check frozen model artifacts, then read only the model-visible
    # input and its frozen generations. No target/reference path is touched.
    hashes = json.loads((RUN / "output_hashes.json").read_text(encoding="utf-8"))["files"]
    for item in hashes:
        p = RUN / item["path"]
        assert p.stat().st_size == item["bytes"] and sha(p) == item["sha256"], item["path"]
    inputs = jsonl(RUN / "test-inputs.jsonl")
    generations = jsonl(RUN / "generations.jsonl")
    assert len(inputs) == len(generations) == 24
    out = DIAG / "LOCALIZATION_24_SEMANTIC_REVIEW_PACKET_20261011.csv"
    columns = ["incident_id", "project", "model_status", "guard_accepted", "rejected_by_guard",
               "guard_reasons", "model_ranked_files_json", "model_evidence_ids_json",
               "automatic_citation_id_audit_json", "model_explanation", "failing_test_names_json",
               "trace_evidence_json", "all_candidate_file_evidence_json", "bm25_top_file",
               "bm25_top_evidence_id", "human_cited_evidence_supports_explanation",
               "human_candidate_files_relevant", "human_abstention_appropriate",
               "human_bm25_file_near_bug", "human_bm25_file_actually_related",
               "human_notes", "reviewer", "reviewed_at"]
    output_rows = []
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for req, gen in zip(inputs, generations):
            assert req["incident_id"] == gen["incident_id"]
            evidence = req.get("evidence", [])
            evidence_by_id = {e.get("id"): e for e in evidence if e.get("id")}
            candidates = req.get("tool_outputs", {}).get("candidates", [])
            candidates_by_id = {c.get("evidence_id"): c for c in candidates}
            response = gen.get("guard_response") or {}
            ranked = response.get("ranked_files", [])
            cited_ids = response.get("evidence_ids", [])
            citation_checks = []
            for evidence_id in cited_ids:
                evidence_row = evidence_by_id.get(evidence_id)
                candidate_row = candidates_by_id.get(evidence_id)
                evidence_file = evidence_row.get("file") if evidence_row else None
                candidate_file = candidate_row.get("file") if candidate_row else None
                citation_checks.append({
                    "evidence_id": evidence_id,
                    "exists_in_visible_evidence": evidence_row is not None,
                    "evidence_and_candidate_paths_match": bool(candidate_row and evidence_row and candidate_file == evidence_file),
                    "linked_file_is_in_model_ranked_files": bool(candidate_file and candidate_file in ranked),
                    "linked_file": candidate_file,
                    "evidence_source": evidence_row.get("source") if evidence_row else None,
                })
            cited_count = len(cited_ids)
            linked_all = bool(citation_checks) and all(
                x["exists_in_visible_evidence"] and x["evidence_and_candidate_paths_match"]
                and x["linked_file_is_in_model_ranked_files"] for x in citation_checks
            )
            cited_files = {x["linked_file"] for x in citation_checks if x["linked_file"]}
            all_ranked_files_have_citation = bool(ranked) and set(ranked).issubset(cited_files)
            trace_rows = [e for e in evidence if "trace" in str(e.get("source", "")).casefold()]
            code_rows = [e for e in evidence if e.get("source") == "buggy_source_excerpt"]
            tests = req.get("context", {}).get("failing_tests", [])
            bm_file, bm_id = bm25_first(req)
            row = {
                "incident_id": req["incident_id"],
                "project": req["incident_id"].split("-", 1)[0],
                "model_status": response.get("status", "invalid_or_missing"),
                "guard_accepted": gen.get("guard_accepted"),
                "rejected_by_guard": gen.get("rejected_by_guard"),
                "guard_reasons": json.dumps(gen.get("guard_reasons", []), ensure_ascii=False),
                "model_ranked_files_json": json.dumps(ranked, ensure_ascii=False),
                "model_evidence_ids_json": json.dumps(cited_ids, ensure_ascii=False),
                "automatic_citation_id_audit_json": json.dumps({
                    "citation_count": cited_count,
                    "all_ids_exist_and_link_to_a_model_ranked_file": linked_all,
                    "every_ranked_file_has_at_least_one_cited_id": all_ranked_files_have_citation,
                    "checks": citation_checks,
                    "scope": "mechanical ID/provenance linkage only; no positional mapping is assumed and semantic support is not judged",
                }, ensure_ascii=False),
                "model_explanation": response.get("explanation", ""),
                "failing_test_names_json": json.dumps(tests, ensure_ascii=False),
                "trace_evidence_json": json.dumps(trace_rows, ensure_ascii=False),
                "all_candidate_file_evidence_json": json.dumps([
                    {"candidate": c, "evidence": evidence_by_id.get(c.get("evidence_id"), {})}
                    for c in candidates
                ], ensure_ascii=False),
                "bm25_top_file": bm_file,
                "bm25_top_evidence_id": bm_id,
                # No human judgment is filled by this script.
                "human_cited_evidence_supports_explanation": "",
                "human_candidate_files_relevant": "",
                "human_abstention_appropriate": "",
                "human_bm25_file_near_bug": "",
                "human_bm25_file_actually_related": "",
                "human_notes": "", "reviewer": "", "reviewed_at": "",
            }
            writer.writerow(row)
            output_rows.append(row)
    assert all(not row[k] for row in output_rows for k in columns if k.startswith("human_") or k in {"reviewer", "reviewed_at"})
    print(json.dumps({
        "rows": len(output_rows),
        "model_candidate_rows": sum(r["model_status"] == "candidate" for r in output_rows),
        "model_abstention_rows": sum(r["model_status"] == "insufficient_evidence" for r in output_rows),
        "all_human_judgment_fields_blank": True,
        "candidate_citation_ids": sum(len(json.loads(r["model_evidence_ids_json"])) for r in output_rows),
        "all_cited_ids_exist_and_link_to_a_ranked_file": all(json.loads(r["automatic_citation_id_audit_json"])["all_ids_exist_and_link_to_a_model_ranked_file"] for r in output_rows if r["model_status"] == "candidate"),
        "all_ranked_files_have_cited_ids": all(json.loads(r["automatic_citation_id_audit_json"])["every_ranked_file_has_at_least_one_cited_id"] for r in output_rows if r["model_status"] == "candidate"),
        "input_sha256": sha(RUN / "test-inputs.jsonl"),
        "generations_sha256": sha(RUN / "generations.jsonl"),
        "review_packet": str(out),
        "review_packet_sha256": sha(out),
        "references_read": False,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
