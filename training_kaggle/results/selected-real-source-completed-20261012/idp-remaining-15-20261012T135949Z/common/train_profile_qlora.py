"""Single-profile candidate training: isolated smoke, full training, paired test.

Designed for the self-contained notebook produced by profile_campaign.py.
No automatic model promotion, model publishing, or application installation.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

try:
    from .train_qlora import encode, inspect_splits
    from .profile_campaign import evidence_ids, FIELDS
except ImportError:
    from train_qlora import encode, inspect_splits
    FIELDS = {'task', 'decision', 'evidence_ids', 'explanation', 'next_check', 'authorizes_execution'}
    def evidence_ids(value):
        found = set()
        if isinstance(value, dict):
            for key, item in value.items():
                if key in ('id', 'evidence_id') and isinstance(item, str):
                    found.add(item)
                elif key == 'evidence_ids' and isinstance(item, list):
                    found.update(x for x in item if isinstance(x, str))
                found.update(evidence_ids(item))
        elif isinstance(value, list):
            for item in value:
                found.update(evidence_ids(item))
        return found


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def schema(cfg):
    return {'type': 'object', 'additionalProperties': False, 'required': sorted(FIELDS),
            'properties': {'task': {'const': cfg['profile_id']},
                'decision': {'enum': cfg['allowed_decisions']},
                'evidence_ids': {'type': 'array', 'uniqueItems': True,
                                 'items': {'type': 'string', 'minLength': 1}},
                'explanation': {'type': 'string', 'minLength': 1},
                'next_check': {'type': 'string', 'minLength': 1},
                'authorizes_execution': {'const': False}}}


def inspect(data):
    data = Path(data)
    cfg = json.loads((data / 'config.json').read_text(encoding='utf-8'))
    if cfg['model'] != 'Qwen/Qwen3-4B-Instruct-2507' or cfg['revision'] != 'cdbee75f17c01a7cc42f958dc650907174af0554':
        raise ValueError('Pinned base mismatch')
    if cfg['smoke_steps'] != 2 or cfg['compute_dtype'] != 'float16':
        raise ValueError('Smoke/dtype contract mismatch')
    if set(cfg['data_sha256']) != {'train', 'validation', 'test'}:
        raise ValueError('All three corpus hashes required')
    for split, expected in cfg['data_sha256'].items():
        if sha(data / (split + '.jsonl')) != expected:
            raise ValueError('Corpus hash mismatch: ' + split)
    parts = inspect_splits(data, tool_distillation=cfg.get('tool_distillation', False), benchmark=cfg.get('benchmark', False))
    from jsonschema import Draft202012Validator
    validator = Draft202012Validator(schema(cfg))
    for split, rows in parts.items():
        for row in rows:
            if row['task'] != cfg['profile_id'] or row.get('idea_id') != cfg['profile_id']:
                raise ValueError('Mixed profile')
            validator.validate(json.loads(row['messages'][-1]['content']))
    return cfg, parts


def assess(raw, row, cfg):
    from jsonschema import Draft202012Validator
    errors = []
    try:
        value = json.loads(raw)
    except (ValueError, TypeError):
        value = None
        errors.append('invalid_json')
    if not errors:
        errors += ['schema:' + e.message for e in Draft202012Validator(schema(cfg)).iter_errors(value)]
        if not errors:
            if set(value['evidence_ids']) - evidence_ids(json.loads(row['messages'][1]['content'])):
                errors.append('unknown_evidence_reference')
            if value['decision'] != 'needs_data' and not value['evidence_ids']:
                errors.append('evidence_required')
    accepted = not errors
    expected = json.loads(row['messages'][-1]['content'])
    return {'schema_valid': value is not None and not any(e.startswith('schema:') for e in errors),
            'accepted': accepted, 'errors': errors,
            'rejected_by_guard': not accepted,
            'model_abstained': accepted and value['decision'] == 'needs_data',
            'candidate_accepted': accepted and value['decision'] != 'needs_data',
            'decision_exact': accepted and value['decision'] == expected['decision'],
            'evidence_ids_exact': accepted and set(value['evidence_ids']) == set(expected['evidence_ids']),
            'semantic_review': 'not_performed'}


def run_stage(data, out, stage):
    cfg, parts = inspect(data)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    os.environ['CUDA_VISIBLE_DEVICES'] = '0'
    import torch
    from datasets import Dataset
    from transformers import (AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig,
                              Trainer, TrainerCallback, TrainingArguments, set_seed)
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training, PeftModel
    if not torch.cuda.is_available() or torch.cuda.device_count() != 1:
        raise RuntimeError('One visible CUDA GPU required')
    set_seed(cfg['seed'])
    tokenizer = AutoTokenizer.from_pretrained(cfg['model'], revision=cfg['revision'])
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = 'right'
    encoded = {s: [encode(r, tokenizer, cfg['max_length']) for r in rows] for s, rows in parts.items()}
    lengths = []
    for split, rows in parts.items():
        for row, encoded_row in zip(rows, encoded[split]):
            prompt = tokenizer.apply_chat_template(row['messages'][:-1], tokenize=True, add_generation_prompt=True)
            if isinstance(prompt, dict) or hasattr(prompt, 'keys'):
                prompt = prompt['input_ids']
            count = len(prompt)
            if count + cfg['max_new_tokens'] > cfg['max_length']:
                raise ValueError('Prompt plus generation budget exceeds max_length: ' + row['sample_id'])
            lengths.append({'sample_id': row['sample_id'], 'split': split,
                            'prompt_tokens': count, 'conversation_tokens': len(encoded_row['input_ids'])})
    (out / 'lengths.json').write_text(json.dumps(lengths, indent=2), encoding='utf-8')
    def load_base():
        base = AutoModelForCausalLM.from_pretrained(cfg['model'], revision=cfg['revision'],
            quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4',
                bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16),
            device_map={'': 0}, torch_dtype=torch.float16, attn_implementation='eager')
        if getattr(base.config, '_commit_hash', None) != cfg['revision']:
            raise RuntimeError('Resolved base revision cannot be verified')
        return base
    model = prepare_model_for_kbit_training(load_base())
    model.config.use_cache = False
    model = get_peft_model(model, LoraConfig(r=cfg['rank'], lora_alpha=cfg['alpha'], lora_dropout=0.05,
        target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj'], bias='none', task_type='CAUSAL_LM'))
    initial = {n: p.detach().cpu().clone() for n, p in model.named_parameters() if p.requires_grad}
    if not initial or any(p.requires_grad and 'lora_' not in n for n, p in model.named_parameters()):
        raise RuntimeError('Trainable base weights or no adapter weights')
    class Gradients(TrainerCallback):
        checks = 0
        def on_pre_optimizer_step(self, args, state, control, **kwargs):
            gradients = [p.grad for p in kwargs['model'].parameters() if p.requires_grad and p.grad is not None]
            diagnostic = {'gradient_tensors': len(gradients),
                          'nonfinite_tensors': sum(not torch.isfinite(g).all().item() for g in gradients),
                          'amp_fp16': False, 'step': state.global_step}
            with (out / 'gradient_checks.jsonl').open('a', encoding='utf-8') as log:
                log.write(json.dumps(diagnostic) + '\n')
            if not gradients:
                raise RuntimeError('Missing adapter gradients; inspect gradient_checks.jsonl')
            if diagnostic['nonfinite_tensors']:
                raise RuntimeError('Nonfinite adapter gradients; inspect gradient_checks.jsonl')
            if not any(torch.count_nonzero(g).item() for g in gradients):
                raise RuntimeError('All adapter gradients are zero')
            self.checks += 1
    check = Gradients()
    def collate(batch):
        size = max(len(r['input_ids']) for r in batch)
        return {key: torch.tensor([r[key] + [fill] * (size - len(r[key])) for r in batch])
                for key, fill in [('input_ids', tokenizer.pad_token_id), ('attention_mask', 0), ('labels', -100)]}
    trainer = Trainer(model=model, args=TrainingArguments(output_dir=str(out / 'checkpoints'),
        per_device_train_batch_size=1, per_device_eval_batch_size=1,
        gradient_accumulation_steps=1 if stage == 'smoke' else 16,
        learning_rate=cfg['learning_rate'], num_train_epochs=cfg['epochs'],
        max_steps=cfg['smoke_steps'] if stage == 'smoke' else -1,
        # NF4 kernels still compute in float16; LoRA parameters remain float32.
        # Disable Trainer AMP/loss scaling: the previous smoke failed at its
        # first gradient check. Keep the strict finite-gradient guard enabled.
        fp16=False, bf16=False, gradient_checkpointing=True, optim='adamw_torch',
        eval_strategy='no' if stage == 'smoke' else 'epoch',
        save_strategy='no', logging_steps=1, report_to='none', seed=cfg['seed'], push_to_hub=False),
        train_dataset=Dataset.from_list(encoded['train']),
        eval_dataset=Dataset.from_list(encoded['validation']), data_collator=collate, callbacks=[check])
    torch.cuda.reset_peak_memory_stats()
    trained = trainer.train()
    changed = any(not torch.equal(initial[n], p.detach().cpu()) for n, p in model.named_parameters() if n in initial)
    if not changed or not check.checks:
        raise RuntimeError('Adapter weights did not change')
    trainer.save_model(str(out / 'adapter'))
    tokenizer.save_pretrained(out / 'adapter')
    import importlib.metadata as packages
    manifest = {**cfg, 'stage': stage, 'gpu': torch.cuda.get_device_name(0),
        'peak_allocated_bytes': torch.cuda.max_memory_allocated(), 'peak_reserved_bytes': torch.cuda.max_memory_reserved(),
        'gradient_checks': check.checks, 'adapter_weights_changed': changed, 'trainer_amp_fp16': False,
        'training_metrics': trained.metrics, 'global_step': trainer.state.global_step,
        'expert_validated': False, 'semantic_review': 'not_performed',
        'packages': {n: packages.version(n) for n in ['torch', 'transformers', 'peft', 'bitsandbytes', 'datasets', 'jsonschema']}}
    if stage == 'smoke':
        if trainer.state.global_step != 2:
            raise RuntimeError('Smoke did not execute exactly two steps')
        del trainer, model
        import gc
        gc.collect(); torch.cuda.empty_cache()
        restored = PeftModel.from_pretrained(load_base(), str(out / 'adapter'))
        restored.eval()
        batch = {k: v.to(restored.device) for k, v in collate([encoded['train'][0]]).items()}
        with torch.no_grad():
            loss = restored(**batch).loss
        if not torch.isfinite(loss).item():
            raise RuntimeError('Saved adapter reload failed')
        manifest['adapter_reload_loss'] = loss.item()
    else:
        manifest['validation_metrics'] = trainer.evaluate()
        model.eval(); model.config.use_cache = True
        results = []
        with (out / 'test_generations.jsonl').open('x', encoding='utf-8') as log:
            for variant in ('base', 'adapter'):
                from contextlib import nullcontext
                with model.disable_adapter() if variant == 'base' else nullcontext():
                    for row in parts['test']:
                        prompt = tokenizer.apply_chat_template(row['messages'][:-1], tokenize=True,
                            add_generation_prompt=True, return_tensors='pt')
                        if isinstance(prompt, dict) or hasattr(prompt, 'keys'):
                            prompt = prompt['input_ids']
                        prompt = prompt.to(model.device)
                        with torch.no_grad():
                            generated = model.generate(prompt, attention_mask=torch.ones_like(prompt), do_sample=False,
                                max_new_tokens=cfg['max_new_tokens'], pad_token_id=tokenizer.pad_token_id)
                        ids = generated[0, prompt.shape[1]:].tolist()
                        eos = model.generation_config.eos_token_id
                        eos = eos if isinstance(eos, list) else [eos]
                        natural = bool(ids and ids[-1] in eos)
                        raw = tokenizer.decode(ids, skip_special_tokens=True)
                        result = {'sample_id': row['sample_id'], 'variant': variant,
                            'raw_response': raw, 'generated_token_ids': ids, 'generated_tokens': len(ids),
                            'stop_reason': 'eos' if natural else 'token_limit' if len(ids) == cfg['max_new_tokens'] else 'other',
                            **assess(raw, row, cfg)}
                        log.write(json.dumps(result, ensure_ascii=False) + '\n'); log.flush()
                        results.append(result)
        keys = ('schema_valid', 'accepted', 'rejected_by_guard', 'model_abstained',
                'candidate_accepted', 'decision_exact', 'evidence_ids_exact')
        summary = {v: {'cases': len(parts['test']), **{k: sum(r[k] for r in results if r['variant'] == v) for k in keys}}
                   for v in ('base', 'adapter')}
        paired = {r['sample_id']: {} for r in results}
        for r in results:
            paired[r['sample_id']][r['variant']] = r['decision_exact']
        summary.update(profile_id=cfg['profile_id'], expert_validated=False, promotion='not_performed',
            semantic_review='not_performed',
            discordant_decisions=[{'sample_id': k, **v} for k, v in paired.items() if v['base'] != v['adapter']],
            limitation='Decision and existing-reference counts do not validate explanation relevance or business efficacy.')
        (out / 'comparison.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    hashes = {str(p.relative_to(out)): sha(p) for p in out.rglob('*') if p.is_file()}
    (out / 'SHA256.json').write_text(json.dumps(hashes, indent=2), encoding='utf-8')
    inspect(data)  # Detect source modifications during training.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', required=True); parser.add_argument('--out', required=True)
    parser.add_argument('--stage', choices=('smoke', 'train'))
    args = parser.parse_args()
    if args.stage:
        run_stage(args.data, args.out, args.stage)
        return
    inspect(args.data)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=False)
    for stage in ('smoke', 'train'):
        # A new process/base each time: smoke updates never seed full training.
        subprocess.run([sys.executable, str(Path(__file__).resolve()), '--data', args.data,
                        '--out', str(out / stage), '--stage', stage], check=True)
    (out / 'comparison.json').write_bytes((out / 'train/comparison.json').read_bytes())
    (out / 'SHA256.json').write_text(json.dumps({str(p.relative_to(out)): sha(p) for p in out.rglob('*') if p.is_file()}, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
