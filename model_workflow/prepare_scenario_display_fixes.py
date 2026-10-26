"""Reviewable corrections identified during real scenario testing."""
import difflib
import hashlib
import json
from pathlib import Path


def main():
    source = Path('model_workflow/selected_dashboard.js')
    before = source.read_text(encoding='utf-8')
    changes = [
        ("    const response = await fetch(path,", "    for (let attempt = 0; attempt < 4; attempt++) {\n    const response = await fetch(path,"),
        ("    const value = await response.json(); if (!response.ok) throw Error(value.error || 'Erreur API'); return value;", "    const value = await response.json();\n    if (response.status === 429 && attempt < 3) { $('state').textContent = 'Quota local atteint ; nouvelle tentative dans 10 secondes…'; await new Promise(resolve => setTimeout(resolve, 10000)); continue; }\n    if (!response.ok) throw Error(value.error || 'Erreur API'); return value;\n    }"),
        ("      if (data.facts.critical_path)", "      if (data.analysis?.summary || data.analysis?.explanation || data.analysis?.message) target.append(node('p', data.analysis.summary || data.analysis.explanation || data.analysis.message));\n      const missing = [...new Set([...(data.analysis?.missing || []), ...(data.facts?.missing || [])])];\n      if (missing.length) target.append(node('p', 'Données ou validations manquantes : ' + missing.join(', ')));\n      if (data.analyzer === '2.08') target.append(node('h3', 'Classement selon la politique fourni ; efficacité des remédiations non évaluée'), node('pre', JSON.stringify(data.facts.policy_ranking || {}, null, 2)));\n      if (data.analyzer === '4.02') target.append(node('h3', 'Propagation calculée ; probabilités de panne aval indisponibles'), node('pre', JSON.stringify(data.facts.deterministic_propagation || {}, null, 2)));\n      if (data.analyzer === '3.03') {\n        target.append(node('h3', 'Résultats OSV sur le périmètre déclaré'), node('p', 'Scan partiel si les dépendances transitives ne sont pas résolues. Les alias peuvent désigner le même problème.'));\n        for (const finding of data.facts.findings || []) target.append(node('p', finding.package + ' ' + finding.version + ' · ' + finding.vulnerability + ' · ' + finding.severity));\n      }\n      if (data.analyzer === '3.04') for (const change of data.facts.changes || []) target.append(node('h4', change.path), node('pre', JSON.stringify(change, null, 2)));\n      if (data.facts.critical_path)"),
        ("        if (row.proposal) target.append", "        if (row.status === 'blocked') target.append(node('strong', 'Proposition bloquée par le contrôle : ' + (row.error || 'format ou références non admissibles')));\n        if (row.verification?.decision_agreement === false) target.append(node('strong', 'Désaccord entre le modèle et le calcul spécialisé : proposition non confirmée, revue humaine requise.'));\n        if (row.verification?.reference_valid === false) target.append(node('p', 'Références non validées.'));\n        if (row.specialist?.computed) target.append(node('p', 'Décision du calcul spécialisé : ' + row.specialist.computed.decision));\n        if (row.proposal) target.append"),
        ("if (['completed', 'failed', 'cancelled'].includes(job.state)) { render(job.result || {}); return; }", "if (['completed', 'failed', 'cancelled'].includes(job.state)) {\n          if (job.state === 'failed') throw Error(job.result?.error || 'Échec de la tâche ; consulter ses journaux.');\n          if (job.state === 'cancelled') throw Error('Analyse annulée.');\n          if (!job.result || typeof job.result !== 'object') throw Error('Résultat indisponible.');\n          render(job.result); return;\n        }"),
        ("setTimeout(resolve, 1000)", "setTimeout(resolve, 1500)"),
    ]
    after = before
    for old, new in changes:
        assert after.count(old) == 1, old
        after = after.replace(old, new)
    out = Path('artifacts/all-presentation-scenarios-20261013/corrections')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'selected_dashboard.proposed.js').write_bytes(after.encode('utf-8'))
    (out / 'integration-proposee.diff').write_text(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), fromfile='a/model_workflow/selected_dashboard.js', tofile='b/model_workflow/selected_dashboard.js')), encoding='utf-8')
    (out / 'hashes.json').write_text(json.dumps({'before': hashlib.sha256(source.read_bytes()).hexdigest(), 'proposed': hashlib.sha256(after.encode()).hexdigest()}, indent=2), encoding='utf-8')
    print('Frontend correction diff prepared. Existing file unchanged.')


if __name__ == '__main__':
    main()
