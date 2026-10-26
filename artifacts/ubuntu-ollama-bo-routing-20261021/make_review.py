"""Build the review patch from the tested isolated copy without editing the portal."""
from difflib import unified_diff
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MAIN = ROOT / 'devops_portal'
ISOLATED = ROOT / 'artifacts/adsp-prototype-validation-final/demo/devops_portal'

copied = (
    'console/services.py',
    'console/tests.py',
    'supervisor/advisor.py',
    'supervisor/test_advisor.py',
    'supervisor/tests.py',
)
proposed = {path: (ISOLATED / path).read_text(encoding='utf-8') for path in copied}

settings_path = 'portal/settings.py'
settings = (MAIN / settings_path).read_text(encoding='utf-8')
needle = "IDP_MODEL = os.environ.get('IDP_ORCHESTRATOR_MODEL', 'idp-qwen3-code-localization-base:q4_k_m')\n"
block = needle + """IDP_BO_MODELS = {
    'developer': os.environ.get('IDP_DEVELOPER_MODEL', 'idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m'),
    'investigation': os.environ.get('IDP_INVESTIGATION_MODEL', 'idp-qwen3-code-localization-base:q4_k_m'),
    'security': os.environ.get('IDP_SECURITY_MODEL', 'idp-qwen3-iac-305:contract-v2-q4_k_m'),
    'delivery': os.environ.get('IDP_DELIVERY_MODEL', 'idp-qwen3-anomaly-403:nab-v1-q4_k_m'),
}
"""
if settings.count(needle) != 1:
    raise RuntimeError('settings anchor diverged')
proposed[settings_path] = settings.replace(needle, block)

template_path = 'supervisor/templates/supervisor/detail.html'
template = (MAIN / template_path).read_text(encoding='utf-8')
anchor = "{% if investigation.summary.planning_advice %}<p>Conseil de priorité : {{ investigation.summary.planning_advice.source }} · {{ investigation.summary.planning_advice.order|join:', ' }} · {{ investigation.summary.planning_advice.fallback_reason }}</p>{% endif %}\n"
profile_line = "{% for profile in investigation.summary.planning_advice.profiles %}<p>Profil {{ profile.business_objective }} : {{ profile.model }} · {{ profile.source }}{% if profile.fallback_reason %} · {{ profile.fallback_reason }}{% endif %}</p>{% endfor %}\n"
if template.count(anchor) != 1:
    raise RuntimeError('template anchor diverged')
proposed[template_path] = template.replace(anchor, anchor + profile_line)

new_path = 'supervisor/model_routing.py'
proposed[new_path] = (ISOLATED / new_path).read_text(encoding='utf-8')

parts = []
manifest = []
for relative in sorted(proposed):
    target = MAIN / relative
    old = target.read_text(encoding='utf-8') if target.exists() else ''
    new = proposed[relative]
    if old == new:
        raise RuntimeError(f'empty change: {relative}')
    parts.append(f'diff --git a/devops_portal/{relative} b/devops_portal/{relative}\n')
    if not target.exists():
        parts.append('new file mode 100644\n')
    parts.extend(unified_diff(old.splitlines(True), new.splitlines(True),
        fromfile=f'a/devops_portal/{relative}' if target.exists() else '/dev/null',
        tofile=f'b/devops_portal/{relative}'))
    manifest.append({'path': f'devops_portal/{relative}',
        'before_sha256': sha256(old.encode()).hexdigest() if target.exists() else None,
        'after_sha256': sha256(new.encode()).hexdigest(),
        'bytes': len(new.encode())})

patch = ''.join(parts)
(HERE / 'integration-proposee.diff').write_text(patch, encoding='utf-8', newline='\n')
(HERE / 'files-sha256.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'files': len(manifest), 'patch_sha256': sha256(patch.encode()).hexdigest(),
    'patch_bytes': len(patch.encode())}))
