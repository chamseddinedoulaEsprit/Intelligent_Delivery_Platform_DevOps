"""Strict construction audit only. Does not modify requests or runtime guards."""
import json
import re
from pathlib import PurePosixPath


def normalize(value):
    return re.sub(r"\s+", " ", str(value).replace("\\", "/")).casefold()


def audit(request):
    candidates = request["tool_outputs"]["candidates"]
    names = set()
    methods = set()
    links = {c.get("evidence_id") for c in candidates if c.get("evidence_id")}
    for candidate in candidates:
        path = PurePosixPath(candidate["file"].replace("\\", "/"))
        names.update(normalize(x) for x in (str(path), path.name, path.stem))
        if candidate.get("method"):
            methods.add(normalize(candidate["method"]))
    violations = []
    for evidence in request.get("evidence", []):
        serialized = normalize(json.dumps(evidence, ensure_ascii=False, sort_keys=True))
        for name in sorted(names):
            if name and re.search(r"(?<![\w$])" + re.escape(name) + r"(?![\w$])", serialized):
                violations.append({"evidence_id": evidence.get("id"), "reason": "candidate_named", "match": name})
        content = normalize(evidence.get("content", ""))
        for method in sorted(methods):
            if re.search(r"\bat\s+[^\n]+\." + re.escape(method) + r"\s*\(", content):
                violations.append({"evidence_id": evidence.get("id"), "reason": "candidate_method_frame", "match": method})
        for key in ("file", "candidate_file", "linked_file", "related_file"):
            if evidence.get(key) and normalize(evidence[key]) in names:
                violations.append({"evidence_id": evidence.get("id"), "reason": "structured_candidate_link", "field": key})
    context = normalize(json.dumps(request.get("context", {}), sort_keys=True))
    for evidence_id in sorted(links):
        if normalize(evidence_id) in context:
            violations.append({"evidence_id": evidence_id, "reason": "diagnostic_context_candidate_evidence_link"})
    return {"passed": not violations, "violations": violations,
            "semantic_indirect_links_proven_absent": False}
