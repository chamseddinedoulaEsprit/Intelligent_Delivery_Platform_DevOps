"""Build sealed, oracle-free ranking inputs from reproduced buggy worktrees.

This tool reads only frozen model inputs and buggy source trees. It never opens
patch labels, reviewed packets, or expected-output files. Candidate paths are
deduplicated, then two independent BM25-retrieved distractors are added per
case. The output is an input-only benchmark directory; labels must be joined
later by a separate scoring step after the input hashes have been frozen.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any


TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]+")
CAMEL_RE = re.compile(r"([a-z0-9])([A-Z])")
STOPWORDS = {
    "org", "com", "net", "java", "junit", "test", "tests", "assert",
    "assertion", "failed", "failure", "error", "exception", "expected",
    "actual", "was", "but", "the", "and", "for", "with", "from", "that",
    "this", "when", "then", "should", "null", "true", "false", "line",
    "at", "method", "class", "void", "public", "private", "static",
    "return", "new", "int", "string", "file", "source", "src", "main",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def tokens(text: str) -> list[str]:
    split = CAMEL_RE.sub(r"\1 \2", text)
    values = [m.group(0).lower() for m in TOKEN_RE.finditer(split)]
    return [x for x in values if len(x) > 2 and x not in STOPWORDS]


def input_query(row: dict[str, Any]) -> list[str]:
    pieces: list[str] = []
    pieces.extend(row.get("context", {}).get("failing_tests", []))
    for evidence in row.get("evidence", []):
        if evidence.get("source") == "local_reproduction":
            content = str(evidence.get("content", ""))
            lines = content.splitlines()
            # Keep the reproduced exception and test frame, avoiding generic
            # runner stack frames that otherwise dominate lexical retrieval.
            pieces.extend(lines[:5])
            pieces.extend(line for line in lines if "::" in line or "Test.java:" in line)
    return tokens(" ".join(pieces))


def excerpt_around(content: str, query: list[str], max_lines: int = 36) -> tuple[int, str]:
    lines = content.splitlines()
    qset = set(query)
    best_line, best_score = 0, -1
    for index, line in enumerate(lines):
        score = len(qset.intersection(tokens(line)))
        if score > best_score:
            best_line, best_score = index, score
    start = max(0, best_line - max_lines // 3)
    end = min(len(lines), start + max_lines)
    start = max(0, end - max_lines)
    return start + 1, "\n".join(lines[start:end])


def bm25_candidates(worktree: Path, query: list[str]) -> list[dict[str, Any]]:
    files = sorted((worktree / "src" / "main").rglob("*.java"))
    docs: list[tuple[Path, str, list[str]]] = []
    for path in files:
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = path.relative_to(worktree).as_posix()
        doc_tokens = tokens(rel + " " + content)
        if doc_tokens:
            docs.append((path, content, doc_tokens))
    if not docs:
        return []

    qfreq = Counter(query)
    n_docs = len(docs)
    avg_len = sum(len(doc[2]) for doc in docs) / n_docs
    df = Counter()
    term_freqs: list[Counter[str]] = []
    for _, _, doc_tokens in docs:
        freq = Counter(doc_tokens)
        term_freqs.append(freq)
        df.update(freq.keys())

    scored: list[tuple[float, int, Path, str]] = []
    for index, (path, content, doc_tokens) in enumerate(docs):
        freq = term_freqs[index]
        score = 0.0
        for term, q_count in qfreq.items():
            tf = freq.get(term, 0)
            if not tf:
                continue
            idf = math.log(1 + (n_docs - df[term] + 0.5) / (df[term] + 0.5))
            denom = tf + 1.5 * (1 - 0.75 + 0.75 * len(doc_tokens) / max(avg_len, 1))
            score += idf * (tf * 2.5 / denom) * min(q_count, 2)
        if score > 0:
            scored.append((score, index, path, content))
    scored.sort(key=lambda item: (-item[0], item[2].as_posix()))

    results = []
    for score, _, path, content in scored:
        start_line, snippet = excerpt_around(content, query)
        rel = path.relative_to(worktree).as_posix()
        method_match = re.search(r"\b(?:class|interface|enum)\s+(\w+)", content)
        results.append({
            "file": rel,
            "method": method_match.group(1) if method_match else "",
            "line": start_line,
            "score": round(score, 8),
            "source": "bm25_buggy_source_v1",
            "code_excerpt": snippet,
            "source_sha256": sha256_bytes(content.encode("utf-8")),
        })
    return results


def has_oracle_fields(value: Any, path: str = "$") -> list[str]:
    forbidden = {"patch", "patch_touched_files", "weak_targets", "reference", "expected", "ground_truth", "target_files"}
    found: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if key.lower() in forbidden:
                found.append(f"{path}.{key}")
            found.extend(has_oracle_fields(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(has_oracle_fields(child, f"{path}[{index}]"))
    return found


def build(input_path: Path, artifacts_root: Path, output_dir: Path) -> dict[str, Any]:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Refusing to overwrite non-empty output directory: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)
    raw = input_path.read_bytes()
    rows = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    built: list[dict[str, Any]] = []
    excluded: list[dict[str, str]] = []
    retrieval_metadata: list[dict[str, Any]] = []

    for row in rows:
        incident = row["incident_id"]
        worktree = artifacts_root / incident / "worktree"
        if not (worktree / "src" / "main").is_dir():
            excluded.append({"incident_id": incident, "reason": "buggy_main_source_tree_missing"})
            continue

        candidates = row.get("tool_outputs", {}).get("candidates", [])
        candidates_by_file: dict[str, dict[str, Any]] = {}
        for candidate in candidates:
            rel = Path(candidate["file"]).as_posix()
            previous = candidates_by_file.get(rel)
            rank = candidate.get("rank", 10**9)
            if previous is None or rank < previous.get("rank", 10**9):
                candidates_by_file[rel] = dict(candidate)

        query = input_query(row)
        retrieved = bm25_candidates(worktree, query)
        added: list[str] = []
        initial_distinct_count = len(candidates_by_file)
        distractor_target = max(2, 3 - initial_distinct_count)
        for candidate in retrieved:
            rel = candidate["file"]
            if rel in candidates_by_file:
                continue
            # Add at least two independent lexical distractors, and enough to
            # reach three distinct paths when the original set is smaller.
            evidence_id = "code-bm25-" + sha256_bytes((incident + "\0" + rel + "\0" + candidate["source_sha256"]).encode())[:20]
            enriched = {
                "file": rel,
                "method": candidate["method"],
                "line": candidate["line"],
                "rank": None,
                "retrieval_rank": len(added) + 1,
                "heuristic": "bm25_buggy_source_v1",
                "confidence": None,
                "evidence_id": evidence_id,
                "code_excerpt": candidate["code_excerpt"],
                "source_sha256": candidate["source_sha256"],
            }
            candidates_by_file[rel] = enriched
            row.setdefault("evidence", []).append({
                "id": evidence_id,
                "source": "buggy_source_bm25_retrieval",
                "file": rel,
                "sha256": candidate["source_sha256"],
                "excerpt_sha256": sha256_bytes(candidate["code_excerpt"].encode("utf-8")),
                "content": candidate["code_excerpt"],
            })
            added.append(rel)
            if len(added) == distractor_target:
                break

        ordered_original = sorted(candidates_by_file.values(), key=lambda c: (
            c.get("rank") is None,
            c.get("rank") if c.get("rank") is not None else c.get("retrieval_rank", 10**9),
            c["file"],
        ))
        distinct_paths = len({c["file"] for c in ordered_original})
        if len(added) < distractor_target:
            excluded.append({"incident_id": incident, "reason": f"only_{len(added)}_of_{distractor_target}_required_bm25_distractors_found"})
        if distinct_paths < 3:
            excluded.append({"incident_id": incident, "reason": "fewer_than_three_distinct_paths"})
        row["tool_outputs"]["candidates"] = ordered_original
        problems = has_oracle_fields(row)
        if problems:
            raise ValueError(f"Oracle-like field(s) found in model input {incident}: {problems}")
        built.append(row)
        retrieval_metadata.append({
            "incident_id": incident,
            "project": incident.split("-", 1)[0],
            "query_token_count": len(query),
            "existing_distinct_paths": len({Path(c["file"]).as_posix() for c in candidates}),
            "final_distinct_paths": distinct_paths,
            "bm25_distractors_added": added,
            "eligible_minimum_3_paths": distinct_paths >= 3,
            "bm25_parameters": {"k1": 1.5, "b": 0.75, "query_term_cap": 2},
        })

    out_path = output_dir / "test-inputs.jsonl"
    serialized = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in built).encode("utf-8")
    out_path.write_bytes(serialized)
    metadata_path = output_dir / "retrieval-audit.json"
    metadata = {
        "schema": "localization-ranking-inputs-v1",
        "created_utc_date": date.today().isoformat(),
        "source_inputs_sha256": sha256_bytes(raw),
        "output_inputs_sha256": sha256_bytes(serialized),
        "rows_written": len(built),
        "rows_excluded": excluded,
        "model_input_contains_oracle_fields": False,
        "reference_files_opened": False,
        "source_tree": "Defects4J buggy worktrees under artifacts/<incident>/worktree/src/main",
        "retrieval": retrieval_metadata,
        "metrics_not_computed": True,
        "status": "inputs_frozen_before_reference_scoring",
    }
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--artifacts-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.inputs, args.artifacts_root, args.out), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
