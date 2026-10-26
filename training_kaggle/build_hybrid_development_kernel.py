"""Prepare an isolated private CPU notebook; no submission on import."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    from training_kaggle.evaluate_localization_hf_conditions import SYSTEM_B
    out = HERE / "kaggle-hybrid-development-repro-v2"
    out.mkdir(exist_ok=False)
    names = ["reproduce_hybrid_development.py", "construct_localization_24_inputs.py",
             "construct_localization_24_inputs_v2.py", "LOCALIZATION_HYBRID_PHASE1_ADDENDUM_2_20261011.md",
             "localization_prompt_c_v1.txt", "LOCALIZATION_ABSTENTION_BENCHMARK_PROTOCOL_ADDENDUM_2_20261011.md"]
    files = {name: (HERE / name).read_text(encoding="utf-8") for name in names}
    files["prompt_b.txt"] = SYSTEM_B
    hashes = {name: hashlib.sha256(text.encode()).hexdigest() for name, text in files.items()}
    assert hashes["prompt_b.txt"] == "119d19b6daa1b909c75fe8a49bc589d0384f3c303f105e5626663991e867b4e8"
    files["reservation_manifest.json"] = (HERE / "datasets/localization-hybrid-reservation-v1/manifest.json").read_text()
    hashes["reservation_manifest.json"] = hashlib.sha256(files["reservation_manifest.json"].encode()).hexdigest()
    setup = '''import hashlib, json, os, pathlib, subprocess, tarfile, urllib.request, time
ROOT = pathlib.Path('/kaggle/working/hybrid-development')
ROOT.mkdir(exist_ok=False)
FILES = __FILES__
HASHES = __HASHES__
for name, text in FILES.items():
    raw = text.encode('utf-8')
    assert hashlib.sha256(raw).hexdigest() == HASHES[name]
    (ROOT / name).write_bytes(raw)
(ROOT / 'package_sha256.json').write_text(json.dumps(HASHES, indent=2))
reservation = json.loads(FILES['reservation_manifest.json'])
historical = set()
# Recorded historical IDs, not reference contents, establish reserve exclusions.
for project in ('Codec', 'Csv', 'Gson'):
    assert all(row['cohort']=='development' for row in reservation['cases'] if row['project']==project)
def run(command, name, timeout=1800, cwd=None, env=None):
    start=time.monotonic()
    with (ROOT/(name+'.log')).open('w') as log:
        p=subprocess.run(list(map(str,command)),stdout=log,stderr=subprocess.STDOUT,
                         timeout=timeout,cwd=cwd,env=env)
    print(name,p.returncode,round(time.monotonic()-start,2),flush=True)
    if p.returncode: raise RuntimeError('Setup failure: '+name)
run(['apt-get','update'],'apt-update')
run(['apt-get','install','-y','git','subversion','perl','cpanminus','make','gcc','g++','unzip','libsvn-perl'],'apt-install')
archive=ROOT/'jdk11.tar.gz'
urllib.request.urlretrieve('https://github.com/adoptium/temurin11-binaries/releases/download/jdk-11.0.32.1%2B1/OpenJDK11U-jdk_x64_linux_hotspot_11.0.32.1_1.tar.gz',archive)
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='5c3f68887c325d36d852ba534303e1f5f1f5cae7d6cc1e951d73e0d8e98a058d'
jdk=ROOT/'jdk11'; jdk.mkdir()
with tarfile.open(archive) as tf: tf.extractall(jdk,filter='data')
homes=[path for path in jdk.iterdir() if (path/'bin/java').is_file()]
assert len(homes)==1
JAVA_HOME=homes[0]
assert '11.0.32.1' in (JAVA_HOME/'release').read_text()
env=dict(os.environ,JAVA_HOME=str(JAVA_HOME),TZ='America/Los_Angeles')
env['PATH']=str(JAVA_HOME/'bin')+os.pathsep+env.get('PATH','')
run([JAVA_HOME/'bin/java','-version'],'java-version',env=env)
D4J=ROOT/'defects4j'
run(['git','clone','https://github.com/rjust/defects4j.git',D4J],'clone')
run(['git','checkout','8c16da8230843cdc918eaf4ddb449637f02b83c6'],'checkout-revision',cwd=D4J)
assert subprocess.check_output(['git','-C',str(D4J),'rev-parse','HEAD'],text=True).strip()=='8c16da8230843cdc918eaf4ddb449637f02b83c6'
run(['cpanm','--installdeps','.'],'cpanm',cwd=D4J,env=env)
run(['bash','init.sh'],'initialize',timeout=5400,cwd=D4J,env=env)
import csv
for project in ('Codec','Csv','Gson'):
    with (D4J/'framework/projects'/project/'active-bugs.csv').open() as f:
        active={int(row['bug.id']) for row in csv.DictReader(f)}
    assert set(range(9,17))<=active
run(['python','-m','pip','install','transformers==4.57.1'],'tokenizer-dependencies')
(ROOT/'preflight.json').write_text(json.dumps({'revision':'8c16da8230843cdc918eaf4ddb449637f02b83c6',
 'jdk':'11.0.32.1','projects':['Codec','Csv','Gson'],'generation':False,'cpu_only':True},indent=2))
print('DEVELOPMENT_PREFLIGHT_OK',flush=True)
'''.replace('__FILES__', repr(files)).replace('__HASHES__', repr(hashes))
    reproduction = '''import sys, zipfile, shutil
try:
    run([sys.executable,ROOT/'reproduce_hybrid_development.py','--out',ROOT/'results',
         '--defects4j',D4J,'--java-home',JAVA_HOME,'--prompt-b',ROOT/'prompt_b.txt'],
        'development-run',timeout=40000,env=env)
finally:
    # Keep only experiment evidence and buggy Java snapshots, never D4J metadata/patches.
    results=ROOT/'results'
    snapshot=ROOT/'buggy-sources'; snapshot.mkdir(exist_ok=True)
    if (results/'attempts.json').exists():
        for row in json.loads((results/'attempts.json').read_text())['attempts']:
            if not row.get('exports'): continue
            incident=row['incident_id']; work=results/'artifacts'/incident/'worktree'
            for key in ('dir.src.classes','dir.src.tests'):
                for relative in row['exports'][key].splitlines():
                    root=work/relative
                    assert not pathlib.Path(relative).is_absolute() and '..' not in pathlib.Path(relative).parts
                    for source in root.rglob('*.java'):
                        dest=snapshot/incident/source.relative_to(work)
                        dest.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(source,dest)
    archive=pathlib.Path('/kaggle/working/hybrid-development-evidence.zip')
    exported={}
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for path in ROOT.rglob('*'):
            if not path.is_file(): continue
            rel=path.relative_to(ROOT)
            if any(part in ('defects4j','jdk11','worktree','builder-worktrees') for part in rel.parts): continue
            if rel.name=='jdk11.tar.gz': continue
            exported[str(rel)]=hashlib.sha256(path.read_bytes()).hexdigest()
            z.write(path,rel)
        z.writestr('exported_sha256.json',json.dumps(exported,indent=2))
    pathlib.Path('/kaggle/working/archive_sha256.json').write_text(json.dumps({archive.name:hashlib.sha256(archive.read_bytes()).hexdigest()},indent=2))
    print('ARCHIVE',archive,flush=True)
'''
    nb = {"cells": [{"cell_type": "markdown", "metadata": {}, "source": ["# Development reproduction only: Codec/Csv/Gson\nNo model inference; Jackson remains sealed."]}] +
          [{"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": cell.splitlines(True)} for cell in (setup, reproduction)],
          "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}}, "nbformat": 4, "nbformat_minor": 5}
    (out / "reproduction.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps({"id": "chamsdl/idp-hybrid-development-reproduction-v1", "title": "IDP Hybrid Development Reproduction v1",
       "code_file": "reproduction.ipynb", "language": "python", "kernel_type": "notebook", "is_private": True,
       "enable_gpu": False, "enable_internet": True, "dataset_sources": [], "competition_sources": [], "kernel_sources": []}, indent=2))
    (out / "package_sha256.json").write_text(json.dumps(hashes, indent=2))
    for cell in nb["cells"]:
        if cell["cell_type"] == "code": compile("".join(cell["source"]), "notebook-cell", "exec")
    print(json.dumps({"out": str(out), "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()}}, indent=2))


if __name__ == "__main__":
    main()
