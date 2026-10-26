"""Technical audit of localization drafts; never issues human approvals."""
import argparse
import hashlib
import html
import json
import re
from collections import Counter
from pathlib import Path

from training_kaggle.evaluate_frozen_localization import validate
from training_kaggle.train_qlora import encode
from training_kaggle.curate_localization_context import is_trace_signature


SENSITIVE_PATTERNS = {
    'email': re.compile(r'(?<![\w.])[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}(?![\w.])'),
    'private_key': re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
    'token_marker': re.compile(r'(?i)\b(?:api[_-]?key|access[_-]?token|secret[_-]?key)\s*[:=]\s*["\']?[^\s"\']{12,}'),
}
ORACLE_KEYS = {'reference', 'patch_touched_files', 'expected_output', 'target_metadata'}


def keys_in(value):
    if isinstance(value, dict):
        for key, child in value.items():
            yield key
            yield from keys_in(child)
    elif isinstance(value, list):
        for child in value:
            yield from keys_in(child)


def project_license(incident, artifacts_root):
    worktree = artifacts_root / incident / 'worktree'
    if not worktree.is_dir():
        return {'status': 'license_file_not_found', 'files': []}
    files = []
    for path in worktree.rglob('*'):
        if not path.is_file() or any(part in {'.git', 'target', 'build', 'build-tests'} for part in path.parts):
            continue
        rel_parts = path.relative_to(worktree).parts
        # Keep project-level notices and Jackson's checked-in META-INF license;
        # ignore bundled dependency notices that can belong to another project.
        if len(rel_parts) > 2 and not (len(rel_parts) >= 4 and rel_parts[-3:-1] == ('resources', 'META-INF')):
            continue
        name = path.name.lower()
        if name.startswith(('license', 'licence', 'copying', 'notice')):
            rel = str(path.relative_to(worktree))
            if len(rel) > 240:
                continue
            data = path.read_bytes()
            text = data[:20000].decode('utf-8', errors='replace').lower()
            terms = [term for term in ('apache license', 'apache (software) license', 'gnu lesser general public license',
                'gnu general public license', 'mit license', 'bsd license', 'eclipse public license')
                if term in text]
            files.append({'path': rel, 'sha256': hashlib.sha256(data).hexdigest(),
                'license_terms_detected': (['apache license'] if 'apache (software) license' in terms and 'apache license' not in terms else []) + terms})
    if not files:
        return {'status': 'license_file_not_found', 'files': []}
    terms = sorted({t for f in files for t in f['license_terms_detected']})
    return {'status': 'file_found_needs_human_compatibility_review', 'files': files[:12],
        'license_terms_detected': terms}
def audit_row(row, tokenizer, artifacts_root):
    request = row['input']
    answer = row['candidate_answer']
    candidate_files = {c['file'] for c in request['tool_outputs']['candidates']}
    evidence = {e['id']: e for e in request['evidence']}
    cited = [evidence.get(i) for i in answer['evidence_ids']]
    trace = next((e for e in request['evidence'] if e.get('source') == 'local_reproduction'), None)
    trace_blocks = trace['content'].split('--- ')[1:] if trace else []
    trace_signatures = all(any(is_trace_signature(line) for line in block.splitlines()) for block in trace_blocks)
    trace_path = Path(trace['artifact']) if trace else None
    trace_hash_ok = (trace_path is not None and trace_path.is_file()
        and hashlib.sha256(trace_path.read_bytes()).hexdigest() == trace['sha256'])
    source_observations = []
    incident = request['incident_id']
    for e in request['evidence']:
        if e.get('source') != 'buggy_source_excerpt':
            continue
        path = artifacts_root / incident / 'worktree' / e['file']
        exists = path.is_file()
        digest_ok = exists and hashlib.sha256(path.read_bytes()).hexdigest() == e['sha256']
        header = path.read_text(encoding='utf-8', errors='replace')[:2500] if exists else ''
        source_observations.append({'evidence_id': e['id'], 'source_exists': exists,
            'full_source_sha256_matches': digest_ok,
            'apache_license_header_observed': 'Apache License, Version 2.0' in header,
            'license_human_review': 'pending'})
    serialized = json.dumps(request, ensure_ascii=False)
    flags = [name for name, regex in SENSITIVE_PATTERNS.items() if regex.search(serialized)]
    length = len(encode({'messages': row['draft_messages']}, tokenizer, 2048)['input_ids'])
    reference = row.get('reference') or {}
    overlap = sorted(set(answer['ranked_files']) & set(reference.get('patch_touched_files', [])))
    project_lic = project_license(incident, artifacts_root)
    problems = validate(json.dumps(answer, ensure_ascii=False), request)[1]
    if answer['status'] == 'candidate':
        technical_assessment = ('La trace montre le test et la signature de l’échec ; l’extrait cité montre du code du fichier candidat. '
            'Ces éléments motivent une piste, mais ne démontrent pas que ce fichier cause l’échec. '
            'Les candidats proviennent d’une heuristique de localisation.')
        limitations = ['La causalité n’est pas démontrée par une trace de pile et un extrait seul.',
            'L’ordre des candidats est heuristique ; la référence de patch reste faible et séparée.',
            'La personne qui relit doit confirmer que le fichier et l’explication sont défendables.']
    else:
        technical_assessment = ('La proposition s’abstient parce qu’aucun candidat n’est cité. '
            'Vérifier que les éléments écartés ou les candidats encore présents ne suffisent effectivement pas.')
        limitations = ['L’abstention peut être trop prudente si un candidat du contexte est défendable.',
            'Une abstention ne corrige pas une preuve utile retirée lors de la sélection.']
    findings = []
    if problems: findings.append('invalid_schema')
    if not trace_signatures: findings.append('missing_retained_failure_signature')
    if not trace_hash_ok: findings.append('trace_provenance_mismatch')
    if any(not s['full_source_sha256_matches'] for s in source_observations):
        findings.append('source_provenance_mismatch')
    if ORACLE_KEYS & set(keys_in(request)): findings.append('oracle_key_in_input')
    if any(e is None for e in cited): findings.append('unknown_citation')
    if any(path not in candidate_files for path in answer['ranked_files']):
        findings.append('ranked_file_not_candidate')
    if flags: findings.append('privacy_pattern_requires_review')
    return {'sample_id': row['sample_id'], 'split': row['split'], 'incident_id': incident,
        'input_sha256': row['input_sha256'], 'response_sha256': row['candidate_answer_sha256'],
        'status': answer['status'], 'ranked_files': answer['ranked_files'],
        'candidate_files': sorted(candidate_files), 'cited_evidence_ids': answer['evidence_ids'],
        'trace_blocks': len(trace_blocks), 'all_retained_trace_blocks_have_failure_signature': trace_signatures,
        'trace_full_sha256_matches': trace_hash_ok, 'source_observations': source_observations,
        'project_license_evidence': project_lic,
        'technical_assessment': technical_assessment, 'limitations': limitations,
        'tokens_with_response': length, 'schema_errors': problems,
        'reference_patch_overlap_for_audit_only': overlap,
        'privacy_pattern_types': flags, 'technical_findings': findings,
        'semantic_support': 'unreviewed', 'causal_validity': 'unverified',
        'license_review': 'pending', 'privacy_review': 'pending',
        'human_review': 'pending', 'training_approved': False}


def run(train, validation, out, tokenizer_path, artifacts_root):
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(tokenizer_path, local_files_only=True)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    source_rows = []
    for path in (Path(train), Path(validation)):
        for line in path.read_text(encoding='utf-8').splitlines():
            if line.strip():
                source_row = json.loads(line)
                source_rows.append(source_row)
                rows.append(audit_row(source_row, tokenizer, Path(artifacts_root)))
    (out / 'case_audit.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
    summary = {'rows': len(rows), 'split_counts': dict(Counter(r['split'] for r in rows)),
        'status_counts': dict(Counter(r['status'] for r in rows)),
        'technical_findings': dict(Counter(f for r in rows for f in r['technical_findings'])),
        'trace_hash_ok': sum(r['trace_full_sha256_matches'] for r in rows),
        'all_selected_blocks_with_signature': sum(r['all_retained_trace_blocks_have_failure_signature'] for r in rows),
        'max_tokens': max(r['tokens_with_response'] for r in rows),
        'source_evidence_items': sum(len(r['source_observations']) for r in rows),
        'source_hash_ok': sum(s['full_source_sha256_matches'] for r in rows for s in r['source_observations']),
        'apache_header_observed': sum(s['apache_license_header_observed'] for r in rows for s in r['source_observations']),
        'human_approved': 0, 'training_executed': False,
        'scope': 'Technical consistency and pattern scan only; no semantic, causal, license or privacy approval.'}
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    panels = []
    for src, audit in zip(source_rows, rows):
        evidence = {item['id']: item for item in src['input']['evidence']}
        cited = [evidence[x] for x in src['candidate_answer']['evidence_ids'] if x in evidence]
        license_evidence = audit['project_license_evidence']
        panels.append('<details><summary>' + html.escape(src['input']['incident_id']) +
            ' — ' + html.escape(src['split']) + ' — ' + html.escape(src['candidate_answer']['status']) + '</summary>' +
            '<p>Contrôles techniques : ' + html.escape(', '.join(audit['technical_findings']) or 'aucune anomalie automatique') +
            '. Support sémantique et causalité restent à décider.</p>' +
            '<h3>Réponse proposée</h3><pre>' + html.escape(json.dumps(src['candidate_answer'], ensure_ascii=False, indent=2)) + '</pre>' +
            '<h3>Preuves citées dans le prompt</h3><pre>' + html.escape(json.dumps(cited, ensure_ascii=False, indent=2)) + '</pre>' +
            '<h3>Justification technique et limites</h3><p>' + html.escape(audit['technical_assessment']) + '</p><pre>' +
            html.escape(json.dumps(audit['limitations'], ensure_ascii=False, indent=2)) + '</pre>' +
            '<h3>Constats automatiques</h3><pre>' + html.escape(json.dumps({
                'tokens': audit['tokens_with_response'], 'trace_hash_ok': audit['trace_full_sha256_matches'],
                'trace_signatures_retained': audit['all_retained_trace_blocks_have_failure_signature'],
                'source_hashes': audit['source_observations'], 'privacy_pattern_types': audit['privacy_pattern_types'],
                'project_license_evidence': license_evidence,
                'patch_overlap_for_audit_only': audit['reference_patch_overlap_for_audit_only']},
                ensure_ascii=False, indent=2)) + '</pre>' +
            '<h3>À décider par une personne</h3><ul><li>Les preuves citées soutiennent-elles ce fichier et le niveau de certitude de l’explication ?</li>' +
            '<li>Si le lien causal n’est pas démontré, corriger ou rejeter la proposition.</li>' +
            '<li>Confirmer les droits d’usage SFT à partir des licences détectées ; leur présence seule ne vaut pas autorisation juridique.</li>' +
            '<li>Confirmer l’absence de données privées ou sensibles, au-delà des motifs automatiquement détectés.</li></ul>' +
            '<h3>Référence de patch séparée — ne constitue pas une preuve</h3><pre>' +
            html.escape(json.dumps(src.get('reference'), ensure_ascii=False, indent=2)) + '</pre></details>')
    page = ('<!doctype html><meta charset="utf-8"><title>Revue technique localisation 2.03</title>' +
        '<style>body{font:16px system-ui;margin:2rem;max-width:1200px}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f4f6;padding:1rem}details{margin:1rem 0}</style>' +
        '<h1>Audit et revue — profil 2.03</h1><p>92 dossiers, tous en attente de décision humaine. Les contrôles automatiques ne valident pas la sémantique, la causalité, les licences ni la confidentialité. Les références de patch sont affichées séparément.</p>' + ''.join(panels))
    (out / 'review.html').write_text(page, encoding='utf-8')
    return summary


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--train', type=Path, default=Path('training_kaggle/datasets/localization-answer-review-v2/review_packets.jsonl'))
    p.add_argument('--validation', type=Path, default=Path('training_kaggle/datasets/localization-validation-answer-review-v3/review_packets.jsonl'))
    p.add_argument('--out', type=Path, default=Path('training_kaggle/datasets/localization-technical-audit-v9'))
    p.add_argument('--tokenizer', type=Path, default=Path('idp-multitask-20261008-195130/adapter'))
    p.add_argument('--artifacts', type=Path, default=Path('training_kaggle/datasets/defects4j-reproduction-v3/artifacts'))
    a = p.parse_args()
    print(json.dumps(run(a.train, a.validation, a.out, a.tokenizer, a.artifacts), ensure_ascii=False, indent=2))
