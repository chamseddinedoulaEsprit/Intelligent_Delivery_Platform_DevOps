# Prototype evaluation slides

## Slide A — How we evaluated

Decisive lines were pre-proposed by an assistant (Codex), cross-checked independently (Claude), and validated line by line by one human annotator (CD), without using the methods under evaluation, in an initial gold set (N=14 logs; 8 conceptual failure types). We compared full-log TF-IDF, TF-IDF on bounded windows, a naive first-`error`-line baseline, and a hybrid of generic explicit-error rules plus TF-IDF. Scores include raw Hit@1/Hit@3 and a strict deduplicated view (N=10 text-and-category groups initially). The methods were frozen with SHA-256 before a hold-out from unseen repositories (N=11 annotated logs, N=8 strict groups). A strict mode counted method crashes as misses. A documented one-line mapping fix changed no ranking rule; Claude/Codex cross-review checked the annotation and implementation reports. These are small-sample comparisons, not predictive-accuracy estimates.

Speaker note (FR): Nous avons comparé les méthodes sur des lignes annotées par un humain, puis sur des dépôts non vus, en comptant les plantages comme des échecs.

## Slide B — Decisive-line extraction (1.01)

Initial set (N=14 annotated logs; deduplicated N=10 strict groups):

| Method | Raw Hit@1 | Raw Hit@3 | Dedup Hit@1 | Dedup Hit@3 |
|---|---:|---:|---:|---:|
| Full log TF-IDF | 0.2857 | 0.2857 | 0.1000 | 0.1000 |
| Bounded windows | 0.5000 | 0.7143 | 0.4000 | 0.7000 |
| First line containing “error” | 0.4286 | — | 0.3000 | — |
| Hybrid | 0.5714 | 0.7857 | 0.5000 | 0.8000 |

Hold-out from unseen repositories (N=11 annotated logs; deduplicated N=8 strict groups):

| Method | Raw Hit@1 | Raw Hit@3 | Dedup Hit@1 | Dedup Hit@3 |
|---|---:|---:|---:|---:|
| Full log TF-IDF | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| Bounded windows | 0.0000 | 0.2727 | 0.0000 | 0.2083 |
| First line containing “error” | 0.0909 | — | 0.1250 | — |
| Hybrid v1.0.1 | 0.3636 | 0.3636 | 0.2500 | 0.2500 |

The hybrid improved Hit@1 over bounded windows on the hold-out, but the gain is modest and descriptive (N=11 logs, about 6 conceptual failure types). The frozen hybrid crashed on 5/11 hold-out logs; strict scoring counted those as misses. Its one-line robustness fix did not change the measured scores.

Speaker note (FR): L'hybride repère plus souvent la ligne décisive, mais le petit jeu de validation ne permet pas de généraliser ce gain.

## Slide C — End-to-end on a real pipeline

For public `encode/httpx` run `37009481166` (N=1 run), the earlier state had 3/16 ideas READY with prior manual additions. After the integrated import, 4/16 were READY automatically: 1.01, 2.02, 4.04 and 4.09. The hybrid cited log line 621, a `ResourceWarning`, and supplied it as a provenance-linked OBSERVATION to 2.02. This makes 2.02 eligible for analysis; it does not establish the cause or prove that analysis executed. 1.07, 2.03, 4.02 and 4.03 remained WAITING_DATA because GitHub evidence lacked `INCIDENT_HISTORY`, `COMPONENT_MAP`, `PIPELINE_STATES` and `METRIC_SERIES`; the JUnit report was absent or ambiguous. The demo database's SHA-256 was identical before and after the isolated test (N=1 database copy).

Speaker note (FR): Le vrai pipeline débloque quatre idées sans ajout manuel, tandis que les autres attendent des preuves que GitHub ne fournit pas ici.
