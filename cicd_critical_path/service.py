from .algorithm import InvalidWorkflow, MissingData, analyze_dag, scenarios
from .github import collect
from analysis_services.explanations import failure, finish


def analyze_critical_path(repo, workflow, runs=10, *, github_client=None, llm_client=None, out='artifacts/runs', use_llm=True):
    try:
        jobs, statistics, provenance = collect(repo, workflow, runs, github_client)
        durations = {j: row['duration_s'] for j, row in statistics.items()}
        facts = {**provenance, **analyze_dag(jobs, durations), 'status': 'ok',
                 'duration_statistics': statistics, 'candidate_actions': scenarios(jobs, durations),
                 'low_confidence_jobs': [j for j, row in statistics.items() if row['low_confidence']],
                 'evidence_ids': ['DAG-001'] + ['JOB-' + j for j in jobs],
                 'limitations': ['Unlimited parallel resources; queue times and runner contention excluded.',
                                 'Median of historical jobs is not an observed single run.',
                                 'What-if actions are hypotheses, never executed.']}
        facts['evidence_ids'] += [a['action_id'] for a in facts['candidate_actions']]
        return finish('4.09', facts, client=llm_client, out=out, use_llm=use_llm)
    except InvalidWorkflow as exc:
        result = failure('error', 'invalid_workflow: ' + str(exc))
        result['facts'] = {'status': 'invalid_workflow'}
        return result
    except MissingData as exc:
        return failure('needs_data', str(exc))
    except Exception:
        return failure('error', 'Critical-path analysis failed; inspect workflow and data availability.')
