"""A v2: constrained machine labels, French explanation, no response repair.

The first API execution translated the machine decision. Preserve that invalid
trace; constrain the request schema rather than replacing the returned decision.
Adaptive diagnostic protocol in llm.py remains unchanged.
"""
import copy
from .llm import explain as previous_explain
from .contracts import DECISIONS
from lab.llm import OllamaClient

VERSION='specialist-explanation-v2'

class ConstrainedClient(OllamaClient):
    def __init__(self,client,aid):self.client=client;self.aid=aid
    def request(self,*args,**kwargs):return self.client.request(*args,**kwargs)
    def chat(self,payload,timeout):
        payload=copy.deepcopy(payload)
        payload['format']['properties']['decision']={'type':'string','enum':['needs_data',*DECISIONS[self.aid].split()]}
        payload['format']['properties']['evidence_id']={'type':'string','pattern':'^E[0-9a-f]{12}$'}
        payload['messages'][0]['content']+=' decision is an exact machine token: never translate it or replace it with the idea name. Only summary and next_check are French.'
        self.request_payload=payload
        return self.client.chat(payload,timeout)

def explain(aid,result,*,client=None,**kwargs):
    original=client or OllamaClient();wrapped=ConstrainedClient(original,aid)
    value=previous_explain(aid,result,client=wrapped,**kwargs)
    value.update(version=VERSION,request=getattr(wrapped,'request_payload',None),
       execution_kind='real_ollama' if isinstance(original,OllamaClient) else 'simulated_client',
       protocol_note='Machine-token schema constrained before generation; no output correction')
    return value
