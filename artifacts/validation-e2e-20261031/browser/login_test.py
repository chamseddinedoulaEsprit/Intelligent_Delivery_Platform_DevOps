"""Sign-in and sign-out through the real forms in headless Chrome (temporary account, deleted afterwards).

Regression: the login form has a hidden field named "action", which shadows form.action in the DOM;
the page sent it to "/[object HTMLInputElement]" (404 « Not Found »).
"""
import json
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.request

import live_browser_test as t

HELPER = r'''
import os, sys
sys.path[:0] = [r"C:\Users\chams\OneDrive\Bureau\projetPIDEV\Intelligent_Delivery_Platform_DevOps", r"C:\Users\chams\OneDrive\Bureau\projetPIDEV\Intelligent_Delivery_Platform_DevOps\artifacts\adsp-prototype-validation-final\demo\devops_portal"]
os.environ["DJANGO_SETTINGS_MODULE"] = "portal.demo_settings"
import django; django.setup()
from django.contrib.auth import get_user_model
U = get_user_model()
if sys.argv[1] == "create": U.objects.create_user("tmp-login-check", password=sys.argv[2])
else: U.objects.filter(username="tmp-login-check").delete()
'''


def main():
    password = secrets.token_urlsafe(16)
    subprocess.run([t.PORTAL_PY, '-B', '-c', HELPER, 'create', password], check=True)
    chrome = subprocess.Popen([t.CHROME, '--headless=new', '--remote-debugging-port=9336', '--remote-allow-origins=*',
                               f'--user-data-dir={tempfile.mkdtemp()}', '--no-first-run', 'about:blank'],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                target = next(x for x in json.load(urllib.request.urlopen('http://127.0.0.1:9336/json/list')) if x['type'] == 'page'); break
            except Exception:
                time.sleep(0.2)
        p = t.Page(target['webSocketDebuggerUrl']); p.send('Page.enable')
        t.check('page de connexion affichée', p.goto(t.BASE + '/') and p.js("!!document.querySelector('input[name=password]')"))
        p.js("window.__marker = 1; true")
        submit = "const f = document.querySelector('input[name=password]').form; f.username.value = 'tmp-login-check'; f.password.value = %s; f.querySelector('button').click(); true"
        p.js(submit % json.dumps('mauvais-mot-de-passe'))
        t.check('mauvais mot de passe refusé avec un message', p.wait("document.body.innerText.includes('Identifiants Django invalides')"))
        p.goto(t.BASE + '/')
        p.js("window.__marker = 1; true")
        p.js(submit % json.dumps(password))
        t.check('connexion réussie sans page « Not Found »', p.wait("document.body.innerText.includes('tmp-login-check') && !document.body.innerText.includes('Not Found')"),
                p.js('location.href + " " + document.body.innerText.slice(0, 120)'))
        t.check('connexion sans rechargement complet', p.js('window.__marker') == 1)
        t.check('page suivie en temps réel après connexion', p.wait("document.body.dataset.live === '/ws/live/'"))
        p.js("document.querySelector('form[action=\"/logout/\"] button').click(); true")
        t.check('déconnexion réussie', p.wait("!!document.querySelector('input[name=password]') && !document.body.dataset.live"))
    finally:
        chrome.terminate()
        subprocess.run([t.PORTAL_PY, '-B', '-c', HELPER, 'delete'], check=True)
    passed = sum(ok for _, ok in t.RESULTS)
    print(f'TOTAL {passed}/{len(t.RESULTS)}')
    return 0 if passed == len(t.RESULTS) else 1


if __name__ == '__main__':
    sys.exit(main())
