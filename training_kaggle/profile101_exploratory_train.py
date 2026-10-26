"""Kaggle-only recipe. No test loading; stop before training if usable train <100."""
import os
os.environ['CUDA_VISIBLE_DEVICES']='0'
os.environ['TOKENIZERS_PARALLELISM']='false'
import gc
import hashlib
import importlib.metadata
import json
import time
from pathlib import Path
import torch
from datasets import Dataset
from transformers import AutoTokenizer,AutoModelForCausalLM,BitsAndBytesConfig,EarlyStoppingCallback,set_seed
from peft import LoraConfig,prepare_model_for_kbit_training,PeftModel
from trl import SFTTrainer,SFTConfig
from frozen_eval_common import render,canonical

MODEL='Qwen/Qwen3-4B-Instruct-2507'
REV='cdbee75f17c01a7cc42f958dc650907174af0554'
SEED=42
MAX_LENGTH=8192
MAX_OUTPUT=512
MIN_TRAIN=100 # User's threshold remains in force; no automatic lowering.
PACKAGES={'torch':'2.8.0','transformers':'4.56.2','trl':'0.23.1','peft':'0.17.1','datasets':'4.0.0',
          'accelerate':'1.10.1','bitsandbytes':'0.47.0','numpy':'1.26.4','jsonschema':'4.23.0','matplotlib':'3.10.6'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,d):Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    root=Path('/kaggle/working')/('idp101-'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime()))
    root.mkdir(exist_ok=False)
    files=list(Path('/kaggle/input').rglob('manifest.json'))
    matches=[]
    for f in files:
        try:
            m=json.loads(f.read_text());ok=m.get('dataset')=='LogChunks extraction only' and (f.parent/'train.jsonl').is_file() and (f.parent/'val.jsonl').is_file()
            if ok:matches.append(f)
        except Exception:pass
    assert len(matches)==1,'Attach exactly one verified 1_01 dataset with train/val/manifest; never attach test'
    manifest_path=matches[0];data=manifest_path.parent;manifest=json.loads(manifest_path.read_text())
    versions={p:importlib.metadata.version(p) for p in PACKAGES}
    for p,v in PACKAGES.items():assert versions[p].split('+')[0]==v,(p,versions[p],v)
    assert torch.cuda.is_available() and torch.cuda.device_count()==1,'One GPU only; CUDA_VISIBLE_DEVICES=0'
    gpu=torch.cuda.get_device_name(0);assert 'T4' in gpu,'This recipe is preconfigured for a single T4'
    set_seed(SEED)
    tok=AutoTokenizer.from_pretrained(MODEL,revision=REV)
    if tok.pad_token_id is None:tok.pad_token=tok.eos_token
    datasets={};audit={};source={}
    for split in ('train','val'):
        f=data/(split+'.jsonl');assert sha(f)==manifest['files'][f.name]['sha256'],'Dataset hash mismatch'
        source[split]=sha(f);rows=[json.loads(s) for s in f.read_text().splitlines()];prepared=[];detail=[]
        for r in rows:
            prompt=render('qwen',r)
            target=canonical({'status':'ok','start_line':None,'end_line':None,'quote':r['target']['evidence'][0]['quote'],'authorizes_execution':False})
            pp=tok.encode(prompt,add_special_tokens=False);cc=tok.encode(target,add_special_tokens=False)+[tok.eos_token_id]
            ok=len(pp)+MAX_OUTPUT<=MAX_LENGTH and len(cc)<=MAX_OUTPUT
            detail.append({'id':r['id'],'project':r['project'],'prompt_tokens':len(pp),'json_tokens_with_eos':len(cc),
                           'admitted':ok,'reason':None if ok else 'prompt_or_complete_json_exceeds_frozen_budget'})
            if ok:
                prepared.append({'input_ids':pp+cc,'attention_mask':[1]*(len(pp)+len(cc)),
                                 'labels':[-100]*len(pp)+cc,'prompt_tokens':len(pp)})
        audit[split]={'total':len(rows),'admitted':len(prepared),'excluded':len(rows)-len(prepared),'cases':detail}
        datasets[split]=Dataset.from_list(prepared)
    save(root/'length-audit.json',audit)
    run={'model':MODEL,'revision':REV,'seed':SEED,'packages':versions,'source_dataset_sha256':source,
         'gpu':gpu,'single_gpu':True,'NF4':True,'compute_dtype':'float16','max_length':MAX_LENGTH,
         'max_output':MAX_OUTPUT,'min_train_required':MIN_TRAIN,'max_epochs':3,'smoke_steps':30,
         'task':'exact excerpt only','status':'prototype exploratoire','test_opened':False,
         'training_executed':False,'position_bias':'69/153 in last decile','output_loss':'JSON plus EOS; prompt labels=-100'}
    save(root/'run-manifest.json',run)
    if audit['train']['admitted']<MIN_TRAIN:
        save(root/'BLOCKED.json',{'reason':'usable_train_below_100','actual':audit['train']['admitted'],
              'user_decision_required':True,'training_executed':False,'do_not_raise_limits_or_change_prompt':True})
        raise RuntimeError(f"STOP: {audit['train']['admitted']} usable train (<100). Preserve length-audit; ask user before changing budget or threshold.")
    assert len(datasets['val'])>0,'No usable validation'
    quant=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float16)
    def load():
        base=AutoModelForCausalLM.from_pretrained(MODEL,revision=REV,quantization_config=quant,device_map={'':0},torch_dtype=torch.float16,attn_implementation='sdpa')
        assert base.config._commit_hash==REV,'Loaded revision mismatch'
        base.config.use_cache=False
        return prepare_model_for_kbit_training(base,use_gradient_checkpointing=True)
    lora=LoraConfig(r=8,lora_alpha=16,lora_dropout=.05,bias='none',task_type='CAUSAL_LM',
                    target_modules=['q_proj','k_proj','v_proj','o_proj','gate_proj','up_proj','down_proj'])
    class Collator:
        def __call__(self,batch):
            size=max(len(r['input_ids']) for r in batch);result={}
            for key in ('input_ids','attention_mask','labels'):
                pad=tok.pad_token_id if key=='input_ids' else (0 if key=='attention_mask' else -100)
                result[key]=torch.tensor([r[key]+[pad]*(size-len(r[key])) for r in batch],dtype=torch.long)
            for r in batch:assert all(x==-100 for x in r['labels'][:r['prompt_tokens']]) and any(x!=-100 for x in r['labels'])
            return result
    def config(stage):
        smoke=stage=='smoke'
        return SFTConfig(output_dir=str(root/stage),num_train_epochs=3,max_steps=30 if smoke else -1,
             per_device_train_batch_size=1,per_device_eval_batch_size=1,gradient_accumulation_steps=4,
             learning_rate=1e-4,lr_scheduler_type='cosine',warmup_ratio=.03,fp16=True,bf16=False,
             gradient_checkpointing=True,logging_steps=1,eval_strategy='steps' if smoke else 'epoch',
             eval_steps=10 if smoke else None,save_strategy='steps' if smoke else 'epoch',
             save_steps=10 if smoke else 500,save_total_limit=2,load_best_model_at_end=True,
             metric_for_best_model='eval_loss',greater_is_better=False,seed=SEED,data_seed=SEED,
             report_to=[],max_length=MAX_LENGTH,packing=False,completion_only_loss=False,
             dataset_kwargs={'skip_prepare_dataset':True},remove_unused_columns=False,optim='adamw_torch')
    for stage in ('smoke','full'):
        set_seed(SEED);model=load();start=time.perf_counter();torch.cuda.reset_peak_memory_stats()
        trainer=SFTTrainer(model=model,processing_class=tok,peft_config=lora,args=config(stage),
                           train_dataset=datasets['train'],eval_dataset=datasets['val'],data_collator=Collator(),
                           callbacks=[] if stage=='smoke' else [EarlyStoppingCallback(early_stopping_patience=1)])
        actual=trainer.data_collator([datasets['train'][0]])
        assert (actual['labels']==-100).any() and (actual['labels']!=-100).any(),'Loss masking failed'
        result=trainer.train();adapter=root/stage/'adapter';trainer.save_model(str(adapter));tok.save_pretrained(adapter)
        assert (adapter/'adapter_model.safetensors').is_file(),'Adapter not saved'
        history=trainer.state.log_history;save(root/stage/'loss-history.json',history)
        import csv
        with (root/stage/'loss-history.csv').open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=['step','epoch','loss','eval_loss','learning_rate'],extrasaction='ignore')
            writer.writeheader();writer.writerows(history)
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,ax=plt.subplots()
        for key in ('loss','eval_loss'):
            points=[r for r in history if key in r];ax.plot([r['step'] for r in points],[r[key] for r in points],label=key)
        ax.set(xlabel='Optimizer step',ylabel='JSON completion loss');ax.legend();fig.savefig(root/stage/'loss-curves.png',dpi=150);plt.close(fig)
        evals=[x['eval_loss'] for x in history if 'eval_loss' in x]
        save(root/stage/'metrics.json',{'metrics':result.metrics,'seconds':time.perf_counter()-start,
            'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'peak_reserved_bytes':torch.cuda.max_memory_reserved(),
            'val_loss_rises':any(y>x for x,y in zip(evals,evals[1:])),'epochs':trainer.state.epoch})
        assert np_finite(result.metrics['train_loss']),'Nonfinite loss: no full run'
        if stage=='full':
            model=trainer.model.eval();model.config.use_cache=True;outputs=[]
            # All original validation rows are retained; overbudget ones are not silently removed.
            for r in [json.loads(x) for x in (data/'val.jsonl').read_text().splitlines()]:
                prompt=render('qwen',r);ids=tok.encode(prompt,add_special_tokens=False)
                if len(ids)+512>8192:outputs.append({'id':r['id'],'status':'non_evaluable','reason':'prompt_budget'});continue
                inp=torch.tensor([ids],device='cuda');tick=time.perf_counter()
                with torch.inference_mode():generated=model.generate(inp,attention_mask=torch.ones_like(inp),max_new_tokens=512,do_sample=False,pad_token_id=tok.pad_token_id,eos_token_id=tok.eos_token_id)
                suffix=generated[0,len(ids):];stop='natural_eos' if int(suffix[-1])==tok.eos_token_id else ('limit' if len(suffix)>=512 else 'unknown')
                outputs.append({'id':r['id'],'raw':tok.decode(suffix,skip_special_tokens=True),'generated_tokens':len(suffix),'stop_reason':stop,'seconds':time.perf_counter()-tick})
            save(root/'validation-raw.json',outputs)
        del trainer,model;gc.collect();torch.cuda.empty_cache()
    run['training_executed']=True;save(root/'run-manifest.json',run)
    save(root/'SHA256.json',{str(f.relative_to(root)):sha(f) for f in root.rglob('*') if f.is_file()})
    print(str(root))

def np_finite(value):
    import math
    return isinstance(value,(int,float)) and math.isfinite(value)
if __name__=='__main__':main()
