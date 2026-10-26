"""Count development prompts before inference, using actual served GGUF tokenizers."""
import argparse
import json
import urllib.request
from pathlib import Path
from training_kaggle.extraction101_eval_common import load_dev,tokenizer_from_show,render,sha,prompt_token_count

REVISION='cdbee75f17c01a7cc42f958dc650907174af0554'
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--data',required=True);ap.add_argument('--out',required=True)
    ap.add_argument('--prefix',default='token-lengths')
    a=ap.parse_args();out=Path(a.out)
    if (out/(a.prefix+'.json')).exists():raise FileExistsError('Token audit already exists')
    dev,_=load_dev(a.data);rows=dev['train']+dev['val'];records=[]
    tokenizers={m:tokenizer_from_show(out/(m+'-show.json')) for m in ('llama','qwen')}
    official=out/'qwen-official-tokenizer.json'
    url=f'https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/resolve/{REVISION}/tokenizer.json'
    if not official.exists():
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'IDP-tokenizer-audit'}),timeout=40) as response:
            official.write_bytes(response.read())
    from tokenizers import Tokenizer
    reference=Tokenizer.from_file(str(official));mismatches=[]
    for r in rows:
        rec={'id':r['id'],'partition':r['partition'],'project':r['project'],'log_chars':len(r['input']['log']),
             'truncated_at_corpus_construction':True,'new_truncation_applied':False,'models':{}}
        for model,tok in tokenizers.items():
            prompt=render(model,r);ids=tok.encode(prompt,add_special_tokens=False).ids
            retryids=tok.encode(render(model,r,retry=True),add_special_tokens=False).ids
            pc=prompt_token_count(tok,prompt,model);rc=prompt_token_count(tok,render(model,r,retry=True),model)
            rec['models'][model]={'log_tokens':len(tok.encode(r['input']['log'],add_special_tokens=False).ids),
                                  'prompt_tokens':pc,'retry_prompt_tokens':rc,'context_limit':8192,
                                  'implicit_runtime_bos_tokens':1 if model=='llama' else 0,
                                  'output_reserve':512,'eligible':max(pc,rc)+512<=8192}
            if model=='qwen' and ids!=reference.encode(prompt,add_special_tokens=False).ids:mismatches.append(r['id'])
        rec['joint_eligible']=all(x['eligible'] for x in rec['models'].values());records.append(rec)
    result={'rows':records,'test_opened':False,'model_generations':0,'qwen_revision':REVISION,
            'qwen_official_url':url,'qwen_official_sha256':sha(official),'qwen_gguf_vs_official_mismatches':mismatches,
            'tokenizer_metadata_sha256':{m:sha(out/(m+'-show.json')) for m in tokenizers},
            'llama_verification':'GGUF-derived tokenizer; runtime prompt_eval_count confirmation required before scoring',
            'joint_eligible':sum(r['joint_eligible'] for r in records),
            'summary':{m:{'prompt_min':min(r['models'][m]['prompt_tokens'] for r in records),
                          'prompt_max':max(r['models'][m]['prompt_tokens'] for r in records),
                          'ineligible':sum(not r['models'][m]['eligible'] for r in records)} for m in tokenizers}}
    (out/(a.prefix+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    with (out/(a.prefix+'.csv')).open('x',encoding='utf-8') as f:
        import csv
        writer=csv.writer(f);writer.writerow(['id','partition','project','log_chars','llama_log_tokens','llama_prompt_tokens','qwen_log_tokens','qwen_prompt_tokens','joint_eligible','truncated_at_construction'])
        for r in records:writer.writerow([r['id'],r['partition'],r['project'],r['log_chars'],r['models']['llama']['log_tokens'],r['models']['llama']['prompt_tokens'],r['models']['qwen']['log_tokens'],r['models']['qwen']['prompt_tokens'],r['joint_eligible'],True])
    print(json.dumps({k:result[k] for k in ('joint_eligible','summary','qwen_gguf_vs_official_mismatches')},indent=2))
    if mismatches:raise SystemExit('Tokenizer mismatch: no inference permitted')

if __name__=='__main__':main()
