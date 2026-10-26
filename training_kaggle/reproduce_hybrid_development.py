"""Development-only bounded Defects4J reproduction; tokenizer, never model weights."""
import argparse
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import time
from pathlib import Path

REV = "8c16da8230843cdc918eaf4ddb449637f02b83c6"
PROJECTS = ("Codec", "Csv", "Gson")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(argv, folder, stage, seconds, env):
    folder.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    with (folder / (stage + ".stdout.txt")).open("w") as stdout, (folder / (stage + ".stderr.txt")).open("w") as stderr:
        import signal
        process = subprocess.Popen(list(map(str, argv)), stdout=stdout, stderr=stderr, env=env, start_new_session=True)
        timeout = False
        try:
            code = process.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            timeout = True
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            code = process.returncode
    result = {"command": list(map(str, argv)), "exit_code": code, "timeout": timeout,
              "elapsed_seconds": round(time.monotonic()-start, 3)}
    (folder / (stage + ".json")).write_text(json.dumps(result, indent=2))
    return result


def main(args):
    if os.name != "posix":
        raise RuntimeError("Linux required")
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    d4j = args.defects4j
    checkout_rev = subprocess.check_output(["git", "-C", str(d4j), "rev-parse", "HEAD"], text=True).strip()
    assert checkout_rev == REV
    env = dict(os.environ, JAVA_HOME=str(args.java_home), TZ="America/Los_Angeles")
    env["PATH"] = str(args.java_home / "bin") + os.pathsep + env.get("PATH", "")
    java = subprocess.run([str(args.java_home / "bin/java"), "-version"], capture_output=True, text=True, check=True)
    assert 'version "11.' in java.stderr
    (out / "java-version.txt").write_text(java.stderr)
    executable = d4j / "framework/bin/defects4j"
    ledger, successes, replacements = [], [], []
    for project in PROJECTS:
        failed_slots = []
        for bug in range(9, 17):
            if bug >= 13 and not failed_slots:
                break
            incident = f"{project}-{bug}"
            replacement_for = failed_slots.pop(0) if bug >= 13 else None
            folder = out / "artifacts" / incident
            work = folder / "worktree"
            result = {"incident_id": incident, "project": project, "replacement_for": replacement_for,
                      "status": "pending", "cohort": "development"}
            stages = [("checkout", [executable, "checkout", "-p", project, "-v", f"{bug}b", "-w", work], 600)]
            checkout = command(stages[0][1], folder, "checkout", 600, env)
            if checkout["timeout"] or checkout["exit_code"]:
                result.update(status="timeout" if checkout["timeout"] else "checkout_failed", failure_stage="checkout")
            else:
                exports = {}
                for prop in ("dir.src.classes", "dir.src.tests", "tests.trigger"):
                    run = command([executable, "export", "-p", prop, "-w", work], folder, prop, 60, env)
                    if run["timeout"] or run["exit_code"]:
                        result.update(status="export_failed", failure_stage=prop)
                        break
                    exports[prop] = (folder / (prop + ".stdout.txt")).read_text().strip()
                if result["status"] == "pending":
                    result["exports"] = exports
                    compile_run = command([executable, "compile", "-w", work], folder, "compile", 600, env)
                    if compile_run["timeout"] or compile_run["exit_code"]:
                        result.update(status="timeout" if compile_run["timeout"] else "build_failed", failure_stage="compile")
                    else:
                        test = command([executable, "test", "-r", "-w", work], folder, "test", 300, env)
                        trace = (work / "failing_tests").read_text(errors="replace") if (work / "failing_tests").exists() else ""
                        (folder / "stack_trace.txt").write_text(trace)
                        expected = set(exports["tests.trigger"].splitlines())
                        observed = set(re.findall(r"^--- (.+)$", trace, re.M))
                        result.update(status="timeout" if test["timeout"] else "test_command_failed" if test["exit_code"] else
                                      "reproduced" if expected and expected <= observed else "trigger_mismatch",
                                      failure_stage=None if expected and expected <= observed and not test["timeout"] and not test["exit_code"] else "test")
                        result["expected_tests"] = sorted(expected)
                        result["observed_tests"] = sorted(observed)
            if result["status"] == "reproduced":
                successes.append(result)
            else:
                failed_slots.append(replacement_for or incident)
            if replacement_for:
                replacements.append({"primary": replacement_for, "attempt": incident, "status": result["status"]})
            ledger.append(result)
            (folder / "metadata.json").write_text(json.dumps(result, indent=2))
            (out / "attempts.json").write_text(json.dumps({"attempts": ledger, "replacements": replacements}, indent=2))
            print(incident, result["status"], flush=True)
    # Freeze reproduced inputs only after measurements. No weights are loaded.
    from transformers import AutoTokenizer
    import construct_localization_24_inputs as pool
    import construct_localization_24_inputs_v2 as budgets
    tokenizer = AutoTokenizer.from_pretrained(pool.MODEL, revision=pool.REVISION)
    assert hashlib.sha256(str(tokenizer.chat_template).encode()).hexdigest() == pool.CHAT_TEMPLATE_SHA256
    system_b = args.prompt_b.read_text()
    assert hashlib.sha256(system_b.encode()).hexdigest() == pool.PROMPT_B_SHA256
    pool.MAX_CANDIDATES = 4
    budgets.MAX_EXCERPT_TOKENS = 256
    budgets.NOTICE = budgets.NOTICE.replace("128", "256")
    extraction = []
    anchor_reasons = {}

    def method_line(path, preferred, fallback):
        lines = path.read_text(errors="replace").splitlines()
        if preferred and 1 <= fallback <= len(lines):
            anchor_reasons[str(path)] = "trace_line"
            return preferred, fallback
        pattern = re.compile(r"(?:public|protected|private)\s+[^;={}]+\b([\w$]+)\s*\([^;]*\)")
        matches = [(i+1, m[1]) for i, line in enumerate(lines) if (m := pattern.search(line))]
        chosen = next(((n, name) for n, name in matches if name == preferred), None) if preferred else None
        if not chosen:
            chosen = matches[0] if matches else (next((i+1 for i, line in enumerate(lines) if line.strip()), 1), "")
            anchor_reasons[str(path)] = "first_method_declaration" if matches else "first_nonblank_line"
        else:
            anchor_reasons[str(path)] = "trace_method_declaration"
        return chosen[1], chosen[0]

    def excerpt(path, anchor, tok):
        lines = path.read_text(errors="replace").splitlines()
        notice = "// [SOURCE OUTSIDE ANCHOR WINDOW OMITTED]"
        index = min(max(anchor-1, 0), max(len(lines)-1, 0))
        low, high = index, index+1
        def fits(text):
            # Account for escaped serialized evidence, as well as raw excerpt.
            return max(len(tok.encode(text, add_special_tokens=False)),
                       len(tok.encode(json.dumps(text), add_special_tokens=False))) <= 256
        text = "\n".join(lines[low:high])
        token_cut = False
        if not fits(text + "\n" + notice):
            ids = tok.encode(text, add_special_tokens=False)
            while ids and not fits(tok.decode(ids) + "\n" + notice):
                ids.pop()
            text = tok.decode(ids)
            token_cut = True
        else:
            for radius in range(1, len(lines)+1):
                changed = False
                for left in (True, False):
                    a, b = (max(0, index-radius), high) if left else (low, min(len(lines), index+radius+1))
                    candidate = "\n".join(lines[a:b])
                    if (a, b) != (low, high) and fits(candidate + "\n" + notice):
                        low, high, text, changed = a, b, candidate, True
                if not changed:
                    break
        empty = not text.strip()
        extraction.append({"source_sha256": sha(path), "file": str(path), "anchor_line": anchor,
                           "anchor_reason": anchor_reasons.get(str(path)),
                           "original_source_tokens": len(tok.encode("\n".join(lines), add_special_tokens=False)),
                           "retained_content_tokens": len(tok.encode(text, add_special_tokens=False)),
                           "line_start": low+1, "line_end": high, "empty": empty, "token_cut": token_cut})
        return text + ("\n" + notice if low > 0 or high < len(lines) or token_cut else "")

    pool.method_line, pool.extract_excerpt = method_line, excerpt
    roots, rows = {}, []
    worktrees = out / "builder-worktrees"
    traces = out / "builder-traces"
    worktrees.mkdir(); traces.mkdir()
    for result in successes:
        incident = result["incident_id"]
        src = result["exports"]["dir.src.classes"]
        tests = result["exports"]["dir.src.tests"]
        roots[incident] = {"production": src.splitlines(), "tests": tests.splitlines()}
        # Symlinks are local to this isolated Linux campaign; no access bypass.
        (worktrees / incident).symlink_to((out / "artifacts" / incident / "worktree").resolve(), target_is_directory=True)
        (traces / incident).mkdir()
        shutil.copyfile(out / "artifacts" / incident / "stack_trace.txt", traces / incident / "stack_trace.txt")
        rows.append({"sample_id": incident, "input": {"context": {"failing_tests": result["expected_tests"]}}})
    requests, details = [], []
    rng = random.Random(20261010)
    for row in rows:
        before = len(extraction)
        req, meta = pool.build_case(row, traces, worktrees, roots, tokenizer, random.Random(20261010))
        req, detail = budgets.prepare_case(req, meta, rng, system_b, tokenizer)
        detail["excerpt_audit"] = extraction[before:]
        detail["empty_excerpts"] = sum(x["empty"] for x in extraction[before:])
        detail["empty_trace_centered_excerpts"] = sum(x["empty"] and x["anchor_reason"] in ("trace_line", "trace_method_declaration") for x in extraction[before:])
        requests.append(req); details.append(detail)
    inputs = out / "development-inputs.jsonl"
    inputs.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in requests))
    (out / "measurement.json").write_text(json.dumps({"cases": details, "inputs_sha256": sha(inputs),
        "attempts": ledger, "model_weights_loaded": False, "generation_executed": False,
        "reference_files_read_by_experiment": False, "cohort": "development", "status": "prototype"}, indent=2))
    print("DEVELOPMENT_MEASURED", len(details), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--defects4j", type=Path, required=True)
    parser.add_argument("--java-home", type=Path, required=True)
    parser.add_argument("--prompt-b", type=Path, required=True)
    main(parser.parse_args())
