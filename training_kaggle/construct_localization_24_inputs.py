"""Build patch-blind, source-only candidate inputs for the 24-case campaign."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
from pathlib import Path

MODEL = "Qwen/Qwen3-4B-Instruct-2507"
REVISION = "cdbee75f17c01a7cc42f958dc650907174af0554"
SEED = 20261010
MAX_CANDIDATES = 7
MAX_EXCERPT_TOKENS = 320
MAX_PROMPT_TOKENS = 4096
PROMPT_B_SHA256 = "119d19b6daa1b909c75fe8a49bc589d0384f3c303f105e5626663991e867b4e8"
CHAT_TEMPLATE_SHA256 = "64f85b198065d0fba2a81f37e10ed68161ce2c19a754c7100e67e0ca2ee9c326"
CONSTRUCTION_PROTOCOL_SHA256 = "c77178c3d38a36c11fee0d4250d2068c36db2d8bc27fd50eb7d474efbbc285ac"
CONSTRUCTION_ADDENDUM_2_SHA256 = "523917d044b23eda0353014e7f5fa0e9b9c43945ca5051dbeaab172f765f50d6"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def package_name(path: Path, source_root: Path) -> tuple[str, ...]:
    text = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"(?m)^\s*package\s+([\w.]+)\s*;", text)
    if m:
        return tuple(m.group(1).split("."))
    return tuple(path.parent.relative_to(source_root).parts)


def norm_name(value: str) -> tuple[str, frozenset[str]]:
    value = Path(value).stem
    value = re.sub(r"(?i)^test", "", value)
    value = re.sub(r"(?i)(testcase|tests|test)$", "", value)
    pieces = re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?=[A-Z][a-z]|\b)|\d+", value)
    pieces = [p.lower() for p in pieces if p]
    return "".join(pieces), frozenset(pieces)


def jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


def package_distance(a: tuple[str, ...], b: tuple[str, ...]) -> int:
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return (len(a) - n) + (len(b) - n)


def test_fqcn(test_name: str) -> str:
    return test_name.split("::", 1)[0]


def source_for_fqcn(fqcn: str, source_root: Path) -> Path | None:
    rel = Path(*fqcn.split("."))
    if "$" in rel.name:
        rel = rel.with_name(rel.name.split("$", 1)[0])
    direct = source_root / rel.with_suffix(".java")
    return direct if direct.is_file() else None


def test_source_for_fqcn(fqcn: str, test_root: Path) -> Path | None:
    rel = Path(*fqcn.split("."))
    if "$" in rel.name:
        rel = rel.with_name(rel.name.split("$", 1)[0])
    direct = test_root / rel.with_suffix(".java")
    if direct.is_file():
        return direct
    matches = [p for p in test_root.rglob(rel.name + ".java") if p.is_file()]
    exact = [p for p in matches if tuple(p.relative_to(test_root).with_suffix("").parts[:-1]) == tuple(rel.parts[:-1])]
    return exact[0] if len(exact) == 1 else None


def parse_frames(trace: str):
    pattern = re.compile(r"\bat\s+([\w.$]+)\.([\w$<>]+)\(([^():]+\.java):(\d+)\)")
    return [
        {"fqcn": m.group(1).replace("$", "."), "method": m.group(2),
         "filename": m.group(3), "line": int(m.group(4))}
        for m in pattern.finditer(trace)
    ]


def extract_excerpt(path: Path, anchor_line: int, tokenizer) -> str:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines:
        return ""
    center = max(0, min(len(lines) - 1, anchor_line - 1))
    lo = hi = center
    selected = lines[lo:hi + 1]
    def count(text: str) -> int:
        return len(tokenizer.encode(text, add_special_tokens=False))
    if count("\n".join(selected)) > MAX_EXCERPT_TOKENS:
        ids = tokenizer.encode(lines[center], add_special_tokens=False)[:MAX_EXCERPT_TOKENS]
        return tokenizer.decode(ids, skip_special_tokens=True)
    while lo > 0 or hi + 1 < len(lines):
        next_lo = lo - 1 if lo > 0 else lo
        next_hi = hi + 1 if hi + 1 < len(lines) else hi
        candidate = lines[next_lo:next_hi + 1]
        if count("\n".join(candidate)) > MAX_EXCERPT_TOKENS:
            break
        lo, hi, selected = next_lo, next_hi, candidate
    return "\n".join(selected)


def method_line(path: Path, preferred: str, fallback_line: int) -> tuple[str, int]:
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    if preferred:
        rx = re.compile(r"\b" + re.escape(preferred) + r"\s*\(")
        for i, line in enumerate(lines, 1):
            if rx.search(line):
                return preferred, i
    rx = re.compile(r"\b(?:public|protected|private)\s+(?:static\s+)?[\w<>?,.\[\] ]+\s+(\w+)\s*\(")
    for i, line in enumerate(lines, 1):
        m = rx.search(line)
        if m:
            return m.group(1), i
    return preferred or "", max(1, fallback_line)


def make_messages(request: dict, system_b: str):
    allowed_files = sorted({c["file"] for c in request["tool_outputs"]["candidates"]})
    allowed_evidence = sorted({e["id"] for e in request["evidence"]})
    request_json = json.dumps(request, ensure_ascii=False, sort_keys=True)
    user_content = (
        "AUTHORIZED CANDIDATE FILES (choose only from this list):\n"
        + json.dumps(allowed_files, ensure_ascii=False)
        + "\nPERMITTED EVIDENCE IDS (cite only IDs from this list):\n"
        + json.dumps(allowed_evidence, ensure_ascii=False)
        + "\nREQUEST JSON:\n" + request_json
    )
    return [{"role": "system", "content": system_b}, {"role": "user", "content": user_content}]


def build_case(row: dict, traces_dir: Path, worktrees_dir: Path, source_roots: dict,
               tokenizer, rng: random.Random) -> tuple[dict, dict]:
    incident = row["sample_id"]
    project, bug = incident.rsplit("-", 1)
    worktree = worktrees_dir / incident
    roots = source_roots.get(incident)
    if not roots:
        raise ValueError(f"Defects4J source-root exports missing for {incident}")
    src_roots = [worktree / p for p in roots["production"]]
    test_roots = [worktree / p for p in roots.get("tests", [])]
    if not src_roots or any(not p.is_dir() for p in src_roots):
        raise FileNotFoundError(f"Exact buggy checkout lacks exported production roots: {incident}")
    if any(p.is_absolute() or ".." in p.parts for p in [Path(x) for x in roots["production"] + roots.get("tests", [])]):
        raise ValueError(f"Unsafe Defects4J source-root export for {incident}: {roots}")
    trace_path = traces_dir / incident / "stack_trace.txt"
    trace = trace_path.read_text(encoding="utf-8", errors="replace")
    tests = row["input"]["context"]["failing_tests"]
    source_files = sorted({p for root in src_roots for p in root.rglob("*.java") if p.is_file()},
                          key=lambda p: p.relative_to(worktree).as_posix())
    src_pkg = {p: package_name(p, next(root for root in src_roots if p.is_relative_to(root)))
               for p in source_files}
    provenance: dict[Path, set[str]] = {}
    anchors: dict[Path, tuple[str, int]] = {}
    trace_order: list[Path] = []
    test_info = []
    test_packages = []
    resolved_tests = []

    for frame in parse_frames(trace):
        p = next((candidate for root in src_roots
                  if (candidate := source_for_fqcn(frame["fqcn"], root)) is not None), None)
        if p:
            provenance.setdefault(p, set()).add("error_trace")
            anchors.setdefault(p, (frame["method"], frame["line"]))
            if p not in trace_order:
                trace_order.append(p)

    for name in tests:
        fqcn = test_fqcn(name)
        test_file = next((candidate for root in test_roots
                          if (candidate := test_source_for_fqcn(fqcn, root)) is not None), None)
        if not test_file:
            test_info.append({"test": name, "source_resolved": False})
            continue
        pkg = package_name(test_file, next(root for root in test_roots if test_file.is_relative_to(root)))
        test_packages.append(pkg)
        resolved_tests.append((name, pkg))
        test_simple = fqcn.rsplit(".", 1)[-1]
        test_norm, test_tokens = norm_name(test_simple)
        test_info.append({"test": name, "source_resolved": True,
                          "path": test_file.relative_to(worktree).as_posix(),
                          "package": ".".join(pkg)})
        ranked = []
        for src in source_files:
            src_norm, src_tokens = norm_name(src.stem)
            exact = int(bool(test_norm) and test_norm == src_norm)
            score = 1.0 if exact else jaccard(test_tokens, src_tokens)
            dist = package_distance(pkg, src_pkg[src])
            if exact or score > 0:
                ranked.append((-exact, -score, dist, src.relative_to(worktree).as_posix(), src))
        for item in sorted(ranked):
            src = item[-1]
            provenance.setdefault(src, set()).add("test_name_match")
            anchors.setdefault(src, ("", 1))

    # Add same-package production sources using deterministic package/name/path order.
    ref_packages = list(test_packages)
    for frame in parse_frames(trace):
        parts = tuple(frame["fqcn"].split(".")[:-1])
        if parts:
            ref_packages.append(parts)
    same_pkg_ranked = []
    for src in source_files:
        src_norm, src_tokens = norm_name(src.stem)
        best_dist = min((package_distance(pkg, src_pkg[src]) for pkg in ref_packages), default=10**6)
        best_score = max((jaccard(norm_name(test_fqcn(t).rsplit(".", 1)[-1])[1], src_tokens)
                          for t in tests), default=0.0)
        same_pkg_ranked.append((best_dist, -best_score, src.relative_to(worktree).as_posix(), src))
    for dist, _, _, src in sorted(same_pkg_ranked):
        if dist == 0:
            provenance.setdefault(src, set()).add("same_package")
            anchors.setdefault(src, ("", 1))

    ordered_paths = []
    for src in trace_order:
        if src not in ordered_paths:
            ordered_paths.append(src)
    def test_source_key(path: Path):
        scored = []
        src_norm, src_tokens = norm_name(path.stem)
        for test_name, pkg in resolved_tests:
            test_norm, test_tokens = norm_name(test_fqcn(test_name).rsplit(".", 1)[-1])
            exact = int(bool(test_norm) and test_norm == src_norm)
            score = 1.0 if exact else jaccard(test_tokens, src_tokens)
            if exact or score > 0:
                scored.append((-exact, -score, package_distance(pkg, src_pkg[path])))
        best = min(scored, default=(0, 0, 10**6))
        return (*best, path.relative_to(worktree).as_posix())
    test_sorted = sorted(
        (p for p in provenance if "test_name_match" in provenance[p] and p not in ordered_paths),
        key=test_source_key)
    for src in test_sorted:
        if src not in ordered_paths:
            ordered_paths.append(src)
    same_sorted = sorted(
        (p for p in provenance if "same_package" in provenance[p] and p not in ordered_paths),
        key=lambda p: (min((package_distance(pkg, src_pkg[p]) for pkg in ref_packages), default=10**6),
                       -max((jaccard(norm_name(test_fqcn(t).rsplit(".", 1)[-1])[1], norm_name(p.stem)[1])
                             for t in tests), default=0.0),
                       p.relative_to(worktree).as_posix()))
    for src in same_sorted:
        if src not in ordered_paths:
            ordered_paths.append(src)

    selected = ordered_paths[:MAX_CANDIDATES]
    candidates, evidence, provenance_rows = [], [], []
    trace_id = "ev-trace-" + sha((incident + "\0" + trace).encode())[:20]
    evidence.append({"id": trace_id, "source": "local_reproduction_trace", "content": trace})
    for src in selected:
        rel = src.relative_to(worktree).as_posix()
        method, line = method_line(src, *anchors.get(src, ("", 1)))
        excerpt = extract_excerpt(src, line, tokenizer)
        evidence_id = "ev-code-" + sha((incident + "\0" + rel + "\0" + excerpt).encode())[:20]
        evidence.append({"id": evidence_id, "source": "buggy_source_excerpt", "file": rel,
                         "content": excerpt})
        candidates.append({"file": rel, "method": method, "line": line,
                           "evidence_id": evidence_id})
        provenance_rows.append({"file": rel, "source_types": sorted(provenance[src]),
                                "selected_before_shuffle_rank": len(provenance_rows) + 1,
                                "excerpt_tokens": len(tokenizer.encode(excerpt, add_special_tokens=False))})
    before = [c["file"] for c in candidates]
    rng.shuffle(candidates)
    after = [c["file"] for c in candidates]
    request = {
        "task": "fault_localization", "incident_id": incident,
        "context": {"project": project, "failing_tests": tests,
                    "reproduction_status": "reproduced", "error_trace_evidence_id": trace_id},
        "tool_outputs": {"candidates": candidates}, "evidence": evidence,
    }
    metadata = {"incident_id": incident, "candidate_count_source_files": len(candidates),
                "candidate_paths_before_shuffle": before, "candidate_paths_after_shuffle": after,
                "candidate_selection": provenance_rows, "test_sources": test_info,
                "prompt_tokens": None, "prompt_status": None}
    return request, metadata


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", type=Path, required=True)
    ap.add_argument("--traces", type=Path, required=True)
    ap.add_argument("--worktrees", type=Path, required=True)
    ap.add_argument("--source-roots", type=Path, required=True)
    ap.add_argument("--source-roots-audit", type=Path, required=True)
    ap.add_argument("--system-prompt", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    from transformers import AutoTokenizer
    system_b = args.system_prompt.read_text(encoding="utf-8")
    assert sha(system_b.encode("utf-8")) == PROMPT_B_SHA256
    queue = [json.loads(x) for x in args.queue.read_text(encoding="utf-8").splitlines() if x.strip()]
    assert len(queue) == 24 and len({x["sample_id"] for x in queue}) == 24
    source_roots = json.loads(args.source_roots.read_text(encoding="utf-8"))
    source_roots_audit = json.loads(args.source_roots_audit.read_text(encoding="utf-8"))
    if source_roots_audit.get("source_roots") != source_roots:
        raise ValueError("Source-root map differs from its pinned audit")
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    template_sha = sha(str(tokenizer.chat_template).encode("utf-8"))
    assert template_sha == CHAT_TEMPLATE_SHA256, template_sha
    args.out.mkdir(parents=True, exist_ok=False)
    audit_copy = args.out / "source_roots_audit.json"
    audit_copy.write_bytes(args.source_roots_audit.read_bytes())
    requests, metadata = [], []
    rng = random.Random(SEED)
    for row in queue:
        request, detail = build_case(row, args.traces, args.worktrees, source_roots, tokenizer, rng)
        prompt_ids = tokenizer.apply_chat_template(make_messages(request, system_b),
                                                   tokenize=True, add_generation_prompt=True,
                                                   return_tensors="pt")
        n = int(prompt_ids["input_ids"].shape[-1])
        detail["prompt_tokens"] = n
        detail["prompt_status"] = "eligible_length" if n <= MAX_PROMPT_TOKENS else "non_evaluable_prompt_too_long"
        requests.append(request); metadata.append(detail)
    input_path = args.out / "inputs.jsonl"
    input_path.write_text("".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in requests),
                          encoding="utf-8")
    counts = {p: {"cases": sum(x["incident_id"].startswith(p + "-") for x in metadata),
                  "source_candidates": sum(x["candidate_count_source_files"] for x in metadata
                                            if x["incident_id"].startswith(p + "-")),
                  "length_eligible": sum(x["incident_id"].startswith(p + "-") and x["prompt_tokens"] <= MAX_PROMPT_TOKENS for x in metadata),
                  "fewer_than_three_sources": sum(x["incident_id"].startswith(p + "-") and x["candidate_count_source_files"] < 3 for x in metadata)}
              for p in ("Compress", "Jsoup", "Time")}
    manifest = {"schema": "localization-24-inputs-v1", "model": MODEL, "revision": REVISION,
                "seed": SEED, "max_source_candidates": MAX_CANDIDATES,
                "max_excerpt_tokens": MAX_EXCERPT_TOKENS, "max_prompt_tokens": MAX_PROMPT_TOKENS,
                "construction_protocol_sha256": CONSTRUCTION_PROTOCOL_SHA256,
                "construction_addendum_2_sha256": CONSTRUCTION_ADDENDUM_2_SHA256,
                "source_roots_audit_sha256": sha(audit_copy.read_bytes()),
                "prompt_b_sha256": sha(system_b.encode()), "chat_template_sha256": template_sha,
                "queue_sha256": sha(args.queue.read_bytes()), "inputs_sha256": sha(input_path.read_bytes()),
                "rows": len(requests), "project_counts": counts,
                "references_opened": False, "patches_opened": False, "bm25_used": False,
                "model_weights_loaded": False, "model_evaluation_performed": False,
                "decision_threshold_evaluable_cases": 12,
                "cases": metadata}
    manifest_path = args.out / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"inputs_sha256": manifest["inputs_sha256"], "manifest_sha256": sha(manifest_path.read_bytes()),
                      "rows": len(requests), "projects": counts,
                      "source_counts": [(x["incident_id"], x["candidate_count_source_files"]) for x in metadata],
                      "prompt_lengths": [(x["incident_id"], x["prompt_tokens"], x["prompt_status"]) for x in metadata]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
