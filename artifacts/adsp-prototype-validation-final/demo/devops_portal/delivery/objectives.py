"""Objectives table for one pipeline: reuses dispatch.capabilities, no new business calculation."""
from delivery.registry import SPECS, title
from delivery.services import dispatch

OBJECTIVES = (
    ('developer', 'BO1 · Réduire le temps de blocage des développeurs'),
    ('investigation', 'BO2 · Automatisation sûre et explicable'),
    ('security', 'BO3 · Réduire les échecs de déploiement évitables'),
    ('delivery', 'BO4 · Visibilité et prévisibilité des livraisons'),
)
DONE = {'SUCCEEDED': 'terminée', 'FAILED': 'échouée', 'NEEDS_DATA': 'données insuffisantes'}
RUNNING = ('QUEUED', 'RUNNING')


def objectives(user, run_id):
    rows = dispatch.capabilities(user, run_id)
    by_capability = {}
    for row in rows:
        by_capability.setdefault(row['analyzer'], []).append(row)
    table = []
    for role, label in OBJECTIVES:
        items = []
        for capability in sorted(k for k, spec in SPECS.items() if spec.objective == role):
            found = by_capability.get(capability, [])
            done = next((r for r in found if r['analysis_status'] in DONE), None)
            running = next((r for r in found if r['analysis_status'] in RUNNING), None)
            if done:
                state, detail = 'faite', DONE[done['analysis_status']]
            elif running:
                state, detail = 'en cours', 'analyse demandée, en attente du worker'
            elif any(r['admissible'] for r in found):
                state, detail = 'admissible', 'preuves suffisantes ; analyse à demander'
            elif found:
                messages = []
                for r in found:
                    for item in r['reasons']:
                        if item['message'] not in messages:
                            messages.append(item['message'])
                state, detail = 'en attente de preuves', ' '.join(messages[:3])
            else:
                state, detail = 'non concernée', 'Aucun événement correspondant dans ce pipeline.'
            items.append({'capability': capability, 'title': title(capability), 'state': state, 'detail': detail})
        table.append({'label': label, 'items': items,
                      'ready': sum(i['state'] in ('admissible', 'faite') for i in items)})
    return table
