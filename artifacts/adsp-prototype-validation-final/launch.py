"""Start only the isolated demo. No installs, migrations or production writes."""
import os,sys,subprocess,sqlite3
from pathlib import Path
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
PORTAL=OUT/'demo/devops_portal'
PYTHON=ROOT/'devops_portal/.venv/Scripts/python.exe'
def ca_bundle():
    # Mozilla CA list (certifi, already installed): GitHub's current certificate chain may be missing from
    # the Windows store, and the CI import then fails with "ci_unavailable". Verification stays complete.
    try:
        import certifi
        return certifi.where()
    except ImportError:
        return ''
def environment():
    extra={'SSL_CERT_FILE':ca_bundle()} if ca_bundle() and not os.environ.get('SSL_CERT_FILE') else {}
    return {**os.environ,**extra,'PYTHONPATH':str(ROOT),'PYTHONDONTWRITEBYTECODE':'1','DJANGO_SETTINGS_MODULE':'portal.demo_settings'}
def main():
    assert PYTHON.is_file(),'Existing Python environment missing; nothing installed automatically'
    db=PORTAL/'runtime/portal.sqlite3';assert db.is_file(),'Initialize isolated demo database first'
    assert db.resolve()!=ROOT/'devops_portal/runtime/portal.sqlite3'
    with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as c:
        assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
        assert c.execute("select count(*) from django_migrations where app='prototype_lab'").fetchone()[0]==1,'Demo migration is missing'
    # --insecure: serve the demo's local CSS/JS although DEBUG=False; acceptable only because the
    # server listens on loopback (127.0.0.1). A production deployment uses collectstatic + a web server.
    cmd=[str(PYTHON),'-B',str(PORTAL/'manage.py'),'runserver','127.0.0.1:8010','--noreload','--insecure','--settings=portal.demo_settings']
    print('Isolated demo: http://127.0.0.1:8010/validation/ ; no production changes',flush=True)
    raise SystemExit(subprocess.call(cmd,cwd=PORTAL,env=environment(),shell=False))
if __name__=='__main__':main()
