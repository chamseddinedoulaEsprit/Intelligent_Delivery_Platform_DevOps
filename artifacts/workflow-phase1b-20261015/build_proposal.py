"""Create review overlays/diff only. No modification of the running application."""
from pathlib import Path
import difflib
import hashlib
import json

FOLDER = Path(__file__).resolve().parent
ROOT = FOLDER.parents[1]
PROPOSED = FOLDER / 'proposed'


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


def stage(path, text):
    destination = PROPOSED / path
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding='utf-8', newline='\n')


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError('Source changed; inspect before regenerating the proposal.')
    return text.replace(old, new)


def main():
    services = read('devops_portal/console/services.py')
    services = replace_once(services, 'class Backend:', '''class BackendError(RuntimeError):
    def __init__(self, code, status_code=None):
        self.code = code
        self.status_code = status_code
        self.portal_status = status_code if status_code in (401, 403, 429) else 503
        super().__init__(code)


class Backend:''')
    old = """        response = self.session.request(method, settings.IDP_API + path, json=payload, timeout=(3, 30), allow_redirects=False)
        response.raise_for_status()
        return response.json()"""
    new = """        try:
            response = self.session.request(method, settings.IDP_API + path, json=payload, timeout=(3, 30), allow_redirects=False)
        except (requests.Timeout, TimeoutError):
            raise BackendError('backend_timeout') from None
        except requests.RequestException:
            raise BackendError('backend_unavailable') from None
        if response.status_code not in (200, 201, 202):
            code = {401: 'backend_unauthorized', 403: 'backend_operator_role_required', 429: 'backend_rate_limited'}.get(response.status_code, 'backend_unavailable')
            raise BackendError(code, response.status_code)
        try:
            return response.json()
        except ValueError:
            raise BackendError('backend_invalid_response') from None"""
    services = replace_once(services, old, new)
    services = replace_once(services, "    body = json.dumps({'id': str(run.id)", "    from .authorization import safe_payload\n    body = json.dumps(safe_payload({'id': str(run.id)")
    services = replace_once(services, "'state': run.state}, ensure_ascii=False, sort_keys=True, indent=2).encode()", "'state': run.state}), ensure_ascii=False, sort_keys=True, indent=2).encode()")
    stage('devops_portal/console/services.py', services)

    base = read('devops_portal/templates/base.html')
    base = replace_once(base, '{% if request.session.owner %}', '{% if request.user.is_authenticated %}<span>{{ request.user.get_username }}</span>')
    stage('devops_portal/templates/base.html', base)

    home = read('devops_portal/templates/home.html')
    start = home.index('{% if not logged_in %}')
    end = home.index('{% else %}', start)
    login = '''{% if not logged_in %}<section><h2>Connexion au portail</h2><p>Utilisez votre compte Django. L'accès au serveur d'analyse est associé séparément après connexion.</p><form action="/login/" method="post">{% csrf_token %}<input type="hidden" name="action" value="login"><label for="username">Nom d'utilisateur</label><input id="username" name="username" maxlength="150" required autocomplete="username"><label for="password">Mot de passe</label><input id="password" type="password" name="password" required autocomplete="current-password"><p><button>Se connecter</button></p></form></section>
'''
    home = home[:start] + login + home[end:]
    controls = '''{% else %}<section><h2>Autorisation du serveur d'analyse</h2><p>Votre identité Django et vos projets restent indépendants du jeton backend.</p>{% if backend_connected %}<p>Un jeton est associé à cette session. Sa validité est revérifiée lors des demandes. Le rôle n'est pas exposé par l'API : 8005 autorise ou refuse chaque soumission.</p><form action="/login/" method="post">{% csrf_token %}<input type="hidden" name="action" value="backend_disconnect"><button>Retirer l'autorisation backend</button></form>{% else %}<p>Aucune autorisation backend associée. Vos données locales restent consultables ; les nouvelles analyses nécessitent un jeton valide.</p>{% endif %}<form action="/login/" method="post">{% csrf_token %}<input type="hidden" name="action" value="backend_connect"><label for="token">Jeton personnel du serveur 8005</label><input id="token" type="password" name="token" required minlength="32" maxlength="512" autocomplete="off"><p><button>Associer ou remplacer le jeton</button></p></form></section>'''
    home = replace_once(home, '{% else %}<section><h2>1. Situer votre besoin', controls + '<section><h2>1. Situer votre besoin')
    home = replace_once(home, '<button>Préparer le plan d’analyse</button>', '<button {% if not backend_connected %}disabled{% endif %}>Préparer le plan d’analyse</button>')
    # Existing mojibake/question-mark labels are deliberately left for phase 1C's separate diff.
    stage('devops_portal/templates/home.html', home)

    entries = {}
    diff = []
    for proposed in sorted(PROPOSED.rglob('*')):
        if not proposed.is_file():
            continue
        relative = proposed.relative_to(PROPOSED).as_posix()
        current = ROOT / relative
        before = current.read_text(encoding='utf-8') if current.is_file() else ''
        after = proposed.read_text(encoding='utf-8')
        diff.extend(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                    fromfile='a/' + relative if current.is_file() else '/dev/null', tofile='b/' + relative))
        entries[relative] = {'before_sha256': hashlib.sha256(current.read_bytes()).hexdigest() if current.is_file() else None,
                             'proposed_sha256': hashlib.sha256(proposed.read_bytes()).hexdigest()}
    (FOLDER / 'integration-proposee.diff').write_text(''.join(diff), encoding='utf-8', newline='\n')
    (FOLDER / 'source-hashes.json').write_text(json.dumps({'applied': False, 'files': entries}, indent=2), encoding='utf-8')
    print(json.dumps({'applied': False, 'proposed_files': list(entries)}, indent=2))


if __name__ == '__main__':
    main()
