"""Minimal integration edits, exclusively in the isolated proposal."""
import json
from pathlib import Path
OUT=Path(__file__).resolve().parent
P=OUT/'proposed/devops_portal'
assert json.loads((OUT/'phase2-gate.json').read_text())['regression_exit']==0

def edit(name, old, new):
    path=P/name
    text=path.read_text(encoding='utf-8')
    assert text.count(old)==1, name
    path.write_text(text.replace(old,new),encoding='utf-8')

edit('portal/settings.py',"INSTALLED_APPS = [*INSTALLED_APPS, 'supervisor.apps.SupervisorConfig']",
     "INSTALLED_APPS = [*INSTALLED_APPS, 'supervisor.apps.SupervisorConfig', 'ci_integration']")
edit('portal/urls.py',"urlpatterns += [path('investigations/', include('supervisor.urls'))]",
     "urlpatterns += [path('investigations/', include('supervisor.urls'))]\nurlpatterns += [path('ci/', include('ci_integration.urls'))]")
edit('workflow/pipeline_models.py',"        from .services.pipeline_manifest import validate_manifest, digest",
     "        if self.mode == self.Mode.OBSERVED_IMPORT and self.manifest_snapshot.get('provider') == 'github_actions':\n"
     "            from ci_integration.validation import observed_pipeline\n"
     "            return observed_pipeline(self)\n"
     "        from .services.pipeline_manifest import validate_manifest, digest")
edit('workflow/pipeline_models.py',"        from .services.pipeline_commands import COMMANDS",
     "        if self.pipeline_run.mode == 'OBSERVED_IMPORT' and self.pipeline_run.manifest_snapshot.get('provider') == 'github_actions':\n"
     "            from ci_integration.validation import observed_job\n"
     "            return observed_job(self)\n"
     "        from .services.pipeline_commands import COMMANDS")
edit('delivery/registry.py',"| {'PIPELINE_MANIFEST'})", "| {'PIPELINE_MANIFEST', 'CI_TEST_REPORT'})")
edit('delivery/evidence_contracts.py',"    'JOB_LOG': Contract({'log': str, 'job_context': dict}),",
     "    'CI_TEST_REPORT': Contract({'cases': list, 'source_job_id': int, 'commit_sha': str}),\n"
     "    'JOB_LOG': Contract({'log': str, 'job_context': dict}),")
edit('delivery/evidence_contracts.py',"    if kind=='JOB_LOG':",
     "    if kind=='CI_TEST_REPORT':\n"
     "        require(p['commit_sha']==commit_sha,'WRONG_COMMIT')\n"
     "        require(type(p['source_job_id']) is int and p['source_job_id']>0)\n"
     "        for r in rows(p['cases'],1000):\n"
     "            require(isinstance(r.get('name'),str) and 0<len(r['name'])<=240)\n"
     "            require(r.get('outcome') in ('pass','fail','error','skipped'))\n"
     "            require(r.get('duration_s') is None or finite(r['duration_s']))\n"
     "    elif kind=='JOB_LOG':")
edit('delivery/templates/delivery/base.html','<a href="{% url \'home\' %}">Connexion backend</a>',
     '<a href="{% url \'ci:index\' %}">Pipelines CI importés</a><a href="{% url \'home\' %}">Connexion backend</a>')
