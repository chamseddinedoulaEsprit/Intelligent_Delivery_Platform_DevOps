"""Stop only the lab-owned Ollama process, verifying its recorded PID and children."""
import os
import signal
from pathlib import Path
from .common import LAB, RESULTS, command, save, utc


def main():
    recorded=LAB/'results'/'ollama-inspection'/'server.pid'
    pid=int(recorded.read_text().strip())
    arguments=(Path('/proc')/str(pid)/'cmdline').read_bytes().replace(b'\x00',b' ').decode().strip()
    if arguments!='ollama serve':raise ValueError('Recorded PID is not the lab Ollama server; refuse to stop')
    children=[]
    for status in Path('/proc').glob('[0-9]*/status'):
        try:
            parent=next(line.split()[1] for line in status.read_text().splitlines() if line.startswith('PPid:'))
            if parent!=str(pid):continue
            child=int(status.parent.name);cmd=(status.parent/'cmdline').read_bytes().replace(b'\x00',b' ').decode()
            if not cmd.startswith('/usr/local/lib/ollama/llama-server '):raise ValueError('Unexpected server child; refuse to stop')
            children.append(dict(pid=child,command=cmd))
        except (FileNotFoundError,ProcessLookupError,StopIteration):continue
    save(RESULTS/'runtime'/'reset-before.json',dict(at=utc(),pid=pid,command=arguments,children=children,
        memory=command(['free','-b'],10),processes=command(['ps','-eo','pid,ppid,rss,args','--sort=-rss'],10)))
    os.kill(pid,signal.SIGTERM)
    for child in children:
        try:os.kill(child['pid'],signal.SIGTERM)
        except ProcessLookupError:pass
    print('Stopped verified lab-owned Ollama server and its verified model child')


if __name__=='__main__':main()
