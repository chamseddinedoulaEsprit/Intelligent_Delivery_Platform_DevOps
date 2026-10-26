"""Dedicated reviewed-localization trainer. No implicit admission of drafts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from training_kaggle.localization_contract import inspect
from training_kaggle.train_qlora import encode
from training_kaggle.evaluate_frozen_localization import MODEL, REVISION
from training_kaggle.inspect_localization_weak_corpus import inspect_weak_splits


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',required=True);p.add_argument('--out',required=True)
    p.add_argument('--inspect-only',action='store_true');p.add_argument('--smoke-steps',type=int,default=0)
    p.add_argument('--max-length',type=int,default=2048)
    p.add_argument('--weak-patch',action='store_true',
        help='Explicitly train on weak Defects4J patch-file overlap labels; never marks them reviewed or causal.')
    a=p.parse_args()
    parts=inspect_weak_splits(a.data) if a.weak_patch else inspect(a.data)
    summary={'schema':'localization-weak-patch-v1' if a.weak_patch else 'localization-reviewed-v1',
        'rows':{k:len(v) for k,v in parts.items()},
        'model':MODEL,'revision':REVISION,'rank':8,'alpha':16,'learning_rate':1e-4,
        'epochs':2,'max_length':a.max_length,'seed':42,'expert_validated':False,
        'supervision':'weak_patch_file_overlap' if a.weak_patch else 'human_reviewed',
        'causal_validated':False if a.weak_patch else None,
        'smoke_steps':a.smoke_steps,
        'data_sha256':{k:hashlib.sha256((Path(a.data)/(k+'.jsonl')).read_bytes()).hexdigest() for k in parts}}
    if a.inspect_only:print(json.dumps(summary,indent=2));return
    os.environ['CUDA_VISIBLE_DEVICES']='0'
    import torch
    from transformers import AutoTokenizer,AutoModelForCausalLM,BitsAndBytesConfig,Trainer,TrainingArguments,set_seed
    from peft import LoraConfig,get_peft_model,prepare_model_for_kbit_training
    from datasets import Dataset
    if not torch.cuda.is_available():raise RuntimeError('Kaggle CUDA GPU required')
    out=Path(a.out);out.mkdir(parents=True,exist_ok=False)
    summary['phase']='loading_tokenizer_and_model'
    (out/'manifest.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    try:
        set_seed(42);tokenizer=AutoTokenizer.from_pretrained(MODEL,revision=REVISION)
        tokenizer.pad_token=tokenizer.eos_token;tokenizer.padding_side='right'
        encoded={k:[encode(r,tokenizer,a.max_length) for r in rows] for k,rows in parts.items()}
        # Eager autograd at the bounded training length; inference-only custom
        # attention is deliberately not imported into this training process.
        model=AutoModelForCausalLM.from_pretrained(MODEL,revision=REVISION,
            quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',
                bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.float16),
            device_map={'':0},torch_dtype=torch.float16,attn_implementation='eager')
    except Exception as exc:
        summary.update(phase='model_load_or_encoding_failed',error_type=type(exc).__name__,error=str(exc))
        (out/'failure.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
        raise
    model.config.use_cache=False;model=prepare_model_for_kbit_training(model)
    model=get_peft_model(model,LoraConfig(r=8,lora_alpha=16,lora_dropout=.05,
        target_modules=['q_proj','k_proj','v_proj','o_proj'],bias='none',task_type='CAUSAL_LM'))
    summary.update(phase='training',gpu=torch.cuda.get_device_name(0),input_lengths={k:[len(x['input_ids']) for x in rows] for k,rows in encoded.items()})
    (out/'manifest.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    def collate(batch):
        size=max(len(x['input_ids']) for x in batch)
        return {k:torch.tensor([x[k]+[fill]*(size-len(x[k])) for x in batch])
            for k,fill in [('input_ids',tokenizer.pad_token_id),('attention_mask',0),('labels',-100)]}
    trainer=Trainer(model=model,args=TrainingArguments(output_dir=str(out/'checkpoints'),
        per_device_train_batch_size=1,per_device_eval_batch_size=1,gradient_accumulation_steps=8,
        learning_rate=1e-4,num_train_epochs=2,max_steps=a.smoke_steps if a.smoke_steps else -1,
        fp16=True,gradient_checkpointing=True,eval_strategy='epoch',save_strategy='epoch',
        save_total_limit=2,logging_steps=1,report_to='none',seed=42,optim='adamw_torch'),
        train_dataset=Dataset.from_list(encoded['train']),eval_dataset=Dataset.from_list(encoded['validation']),data_collator=collate)
    metrics=trainer.train().metrics
    trainer.save_model(str(out/'adapter'));tokenizer.save_pretrained(out/'adapter')
    (out/'training_metrics.json').write_text(json.dumps(metrics,indent=2))
    (out/'validation_loss.json').write_text(json.dumps(trainer.evaluate(),indent=2))
    (out/'training_log_history.json').write_text(json.dumps(trainer.state.log_history,indent=2))


if __name__=='__main__':main()
