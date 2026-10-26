"""Adapt default GitHub matrix display names without changing cached observations.

The legacy collector expects include-added values in default display names;
GitHub actually labels the original matrix axes. Normalize only a unique exact
display-name match, never infer durations or assign ambiguous rows.
"""
import base64
from cicd_critical_path.algorithm import instance_names, matrix_rows, parse_workflow, MissingData
from cicd_critical_path.github import GitHubClient


class MatrixNameAdapter:
    def __init__(self, client=None):
        self.client = client or GitHubClient()
        self.mapping = {}

    def get(self, path):
        response = self.client.get(path)
        if '/contents/.github/workflows/' in path:
            jobs = parse_workflow(base64.b64decode(response['content']).decode())
            mapping = {}
            for job_id, body in jobs.items():
                if body['matrix'] is None or body['name'] != job_id:
                    continue
                rows = matrix_rows(body['matrix'])
                axes = [k for k in body['matrix'] if k not in ('include', 'exclude')]
                for row, expected in zip(rows, instance_names(job_id, body)):
                    actual = job_id + ' (' + ', '.join(str(row[k]) for k in axes if k in row) + ')'
                    if actual in mapping and mapping[actual] != expected:
                        raise MissingData('Ambiguous default matrix display name')
                    mapping[actual] = expected
            self.mapping = mapping
        return response

    def pages(self, path, key, limit=None):
        rows = self.client.pages(path, key, limit)
        if key == 'jobs':
            return [{**row, 'name': self.mapping.get(row['name'], row['name'])} for row in rows]
        return rows
