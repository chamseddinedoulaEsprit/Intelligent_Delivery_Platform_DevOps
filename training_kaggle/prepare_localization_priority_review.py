"""Create a compact review queue; this script never approves an annotation."""
import argparse
import json
from pathlib import Path


AMBIGUOUS = {'JacksonCore-1', 'Lang-8', 'Math-2'}


def build(packets_path: Path, targeted_path: Path) -> str:
    rows = [json.loads(line) for line in packets_path.read_text(encoding='utf-8').splitlines() if line.strip()]
    targeted = {r['incident_id']: r for r in json.loads(targeted_path.read_text(encoding='utf-8'))}
    selected = [r for r in rows if r['previous_answer_schema_errors'] or r['input']['incident_id'] in AMBIGUOUS]
    lines = [
        '# Revue prioritaire du profil 2.03',
        '',
        'Ce document extrait 16 dossiers des 74 conversations train : les 13 anciennes réponses devenues invalides et trois traces ambiguës. Aucun avis humain ni approbation n’est déduit de cette liste.',
        '',
        '| Dossier | Motif de priorité | Proposition actuelle | Preuves citées | Décision requise |',
        '| --- | --- | --- | --- | --- |',
    ]
    for row in selected:
        incident = row['input']['incident_id']
        errors = row['previous_answer_schema_errors']
        reasons = []
        if errors:
            reasons.append('Ancienne réponse invalide : ' + ', '.join(errors))
        if incident in AMBIGUOUS:
            reasons.append('Message officiel/local divergent')
        answer = row['candidate_answer']
        target = ', '.join(answer['ranked_files']) if answer['ranked_files'] else 'abstention'
        refs = ', '.join(answer['evidence_ids']) if answer['evidence_ids'] else 'aucune'
        decision = 'Vérifier la réponse contre l’entrée sélectionnée, la licence et la confidentialité'
        if incident in AMBIGUOUS:
            decision += ' ; vérifier la divergence de trace'
        lines.append(f"| {incident} | {' ; '.join(reasons)} | {target} | {refs} | {decision} |")
    lines.extend(['', '## Trois reproductions ciblées', ''])
    for incident in sorted(AMBIGUOUS):
        item = targeted[incident]
        lines.extend([
            f'### {incident}', '',
            f"- Officiel : `{'; '.join(item['official_errors'])}`",
            f"- Local précédent : `{'; '.join(item['prior_local_errors'])}`",
            f"- Local ciblé : `{'; '.join(item['targeted_local_errors'])}`",
            f"- Reproduction : `{item['reproduction_status']}`. Équivalence sémantique et causale : non vérifiées.",
            '',
        ])
    lines.extend([
        '## Comment rendre la décision', '',
        'Ouvrir `datasets/localization-answer-review-v2/review.html` et rechercher l’ID du dossier. Lire l’entrée sélectionnée et les extraits de preuve, puis comparer à la proposition ; le fichier corrigé historique reste une référence faible et n’est pas une preuve causale. Pour les trois écarts, consulter aussi `datasets/localization-targeted-reproduction-v1/targeted_message_review.json` et les traces. Reporter la décision uniquement dans une copie de `datasets/localization-answer-review-v2/review_decisions_template.json`. Les autres dossiers resteront `pending`. Aucune approbation ne doit être portée par le générateur.',
        '',
    ])
    return '\n'.join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packets', type=Path, default=Path('training_kaggle/datasets/localization-answer-review-v2/review_packets.jsonl'))
    parser.add_argument('--targeted', type=Path, default=Path('training_kaggle/datasets/localization-targeted-reproduction-v1/targeted_message_review.json'))
    parser.add_argument('--out', type=Path, default=Path('training_kaggle/LOCALIZATION_PRIORITY_REVIEW_2_03.md'))
    args = parser.parse_args()
    args.out.write_text(build(args.packets, args.targeted), encoding='utf-8')
    print(args.out)
