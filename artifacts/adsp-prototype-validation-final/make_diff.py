"""Package the isolated demo delta; this never applies it to the main portal."""
import subprocess
from pathlib import Path
OUT=Path(__file__).resolve().parent; DEMO=OUT/'demo'
subprocess.run(['git','-c','core.fsmonitor=false','add','-A'],cwd=DEMO,check=True)
patch=subprocess.run(['git','-c','core.fsmonitor=false','diff','--cached','--binary','40367da','--'],cwd=DEMO,check=True,capture_output=True).stdout
(OUT/'application-diff.patch').write_bytes(patch)
(OUT/'evidence/demo-diff-stat.txt').write_text(subprocess.run(['git','-c','core.fsmonitor=false','diff','--cached','--stat','40367da','--'],cwd=DEMO,check=True,capture_output=True,text=True).stdout,encoding='utf-8')
