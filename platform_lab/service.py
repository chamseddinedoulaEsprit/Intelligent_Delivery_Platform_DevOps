"""Stop only this workspace's exact loopback API process; never kill by name."""
import argparse
import json
import os
import signal
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def owned(port,data):
    matches=[];expected=Path(data).resolve()
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit():continue
        try:
            args=(proc/'cmdline').read_bytes().decode().strip('\0').split('\0')
            if '-m' not in args or args[args.index('-m')+1]!='platform_lab.api':continue
            if (proc/'cwd').resolve()!=ROOT:continue
            if '--port' not in args or args[args.index('--port')+1]!=str(port):continue
            if '--data' not in args or (ROOT/args[args.index('--data')+1]).resolve()!=expected:continue
            matches.append(int(proc.name))
        except (FileNotFoundError,PermissionError,IndexError,ProcessLookupError):continue
    return matches

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['status','stop']);p.add_argument('--port',type=int,default=8003);p.add_argument('--data',required=True)
    a=p.parse_args();matches=owned(a.port,a.data)
    if len(matches)>1:raise RuntimeError('Ambiguous ownership; no process signalled')
    if a.action=='stop' and matches:
        os.kill(matches[0],signal.SIGINT)
        deadline=time.monotonic()+15
        while owned(a.port,a.data) and time.monotonic()<deadline:time.sleep(.1)
    print(json.dumps({'owned_processes':owned(a.port,a.data),'signalled':matches if a.action=='stop' else [],'scope':str(ROOT)}))
if __name__=='__main__':main()
