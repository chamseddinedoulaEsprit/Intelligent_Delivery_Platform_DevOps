"""QLoRA training entry point; no credential printing or remote publishing.

Use inspected, human-reviewed JSONL splits. --lab-smoke permits fictional data
only for testing the training machinery; its artifacts are never expert models.
"""
import argparse
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path


def instant(value):
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        raise ValueError('Timezone required')
    return dt


def inspect_splits(directory, lab_smoke=False, tool_distillation=False, benchmark=False):
    parts = {}
    ids, families = set(), set()
    for split in ('train', 'validation', 'test'):
        path = Path(directory) / (split + '.jsonl')
        rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
        if not rows:
            raise ValueError('Empty split: ' + split)
        current = set()
        for row in rows:
            for key in ('sample_id', 'family_id', 'repository_id', 'source_dataset', 'task', 'messages', 'decision_at', 'available_at'):
                if not row.get(key):
                    raise ValueError('Missing ' + key)
            if row['sample_id'] in ids:
                raise ValueError('Duplicate sample identity')
            ids.add(row['sample_id'])
            if row['family_id'] in families:
                raise ValueError('Family leakage across splits')
            current.add(row['family_id'])
            if instant(row['available_at']) > instant(row['decision_at']):
                raise ValueError('Future input observation')
            if benchmark == 'public_tool_source':
                try:
                    from .public_tool_contract import validate_row
                except ImportError:
                    from public_tool_contract import validate_row
                validate_row(row, directory)
            elif benchmark == 'nab_observed_tool':
                try:
                    from .nab_corpus_contract import validate_row
                except ImportError:
                    from nab_corpus_contract import validate_row
                validate_row(row, directory)
            elif benchmark == 'gitbugs_duplicate_links':
                if row.get('source_dataset') != 'GitBugs' or row.get('annotation_provenance') != 'dataset_duplicate_links':
                    raise ValueError('GitBugs duplicate-link provenance required')
                if row.get('synthetic') is not False or row.get('training_approved') is not False or row.get('license_spdx') != 'CC-BY-4.0':
                    raise ValueError('Benchmark dataset labels are not human explanation approvals')
                context = json.loads(row['messages'][1]['content'])
                target = json.loads(row['messages'][-1]['content'])
                candidates = {d['id'] for d in context['documents']}
                expected = row.get('duplicate_candidate_ids')
                if not expected or not set(expected) <= candidates or target.get('evidence_ids') != expected:
                    raise ValueError('Duplicate target absent or unknown citation')
                if target.get('decision') != 'retrieved' or target.get('authorizes_execution') is not False:
                    raise ValueError('Invalid retrieval benchmark target')
                if row.get('source_artifact') in row['messages'][1]['content'] or 'duplicate_candidate_ids' in context:
                    raise ValueError('Duplicate reference leaked into model input')
            elif benchmark:
                if row.get('source_dataset') != 'RCAEval-RE2-SS' or row.get('annotation_provenance') != 'benchmark_ground_truth':
                    raise ValueError('Inspected RCAEval benchmark labels required')
                if row.get('synthetic') is not False or row.get('benchmark_injected_fault') is not True or row.get('license') != 'MIT':
                    raise ValueError('Benchmark provenance mismatch')
                context=json.loads(row['messages'][1]['content'])
                target=json.loads(row['messages'][-1]['content'])
                if target.get('evidence_ids') != [context['evidence_id']] or target.get('authorizes_execution') is not False:
                    raise ValueError('Invalid benchmark references or execution permission')
                if row['source_artifact'] in row['messages'][1]['content']:
                    raise ValueError('Label-bearing case path leaked into prompt')
            elif tool_distillation:
                if row.get('synthetic') is not True or row.get('annotation_provenance') != 'specialist_tool_generated':
                    raise ValueError('Tool distillation requires explicit synthetic tool supervision')
                if row.get('training_approved') is not False:
                    raise ValueError('Synthetic tool supervision is not human approval')
                if not row.get('source_artifact') or not row.get('template_family'):
                    raise ValueError('Tool and template provenance required')
                context = json.loads(row['messages'][1]['content'])
                target = json.loads(row['messages'][-1]['content'])
                if target.get('decision') != context['computed']['decision'] or target.get('evidence_ids') != [context['evidence_id']]:
                    raise ValueError('Generated target differs from supplied tool evidence')
                if target.get('authorizes_execution') is not False:
                    raise ValueError('Execution must remain disabled')
            elif not lab_smoke:
                if row.get('synthetic') is not False or row.get('training_approved') is not True:
                    raise ValueError('Real reviewed data required; fictional examples cannot train an expert')
                if row.get('annotation_provenance') != 'human_reviewed' or not row.get('source_artifact'):
                    raise ValueError('Human annotation and original artifact reference required')
                if not row.get('label_available_at'):
                    raise ValueError('label_available_at required for temporal validation')
                if instant(row['label_available_at']) < instant(row['decision_at']):
                    raise ValueError('Label time precedes decision; inspect target semantics')
            messages = row['messages']
            if [m['role'] for m in messages] != ['system', 'user', 'assistant']:
                raise ValueError('Exactly one system/user/assistant turn required')
            answer = json.loads(messages[-1]['content'])
            if not isinstance(answer, dict) or not isinstance(answer.get('decision'), str):
                raise ValueError('JSON answer with decision required')
            if answer.get('task') != row['task']:
                raise ValueError('Task mismatch')
        families.update(current)
        parts[split] = rows
    if not lab_smoke and not tool_distillation and not benchmark:
        for earlier, later in (('train', 'validation'), ('validation', 'test')):
            if max(instant(r['label_available_at']) for r in parts[earlier]) >= min(instant(r['decision_at']) for r in parts[later]):
                raise ValueError('Chronological label leakage between ' + earlier + ' and ' + later)
    return parts


def encode(row, tokenizer, max_length):
    # Compare token prefixes: never silently train on user/system tokens.
    def ids(value):
        # Transformers versions may return a list or a BatchEncoding here.
        if isinstance(value, dict) or hasattr(value, 'keys'):
            value = value['input_ids']
        if hasattr(value, 'tolist'):
            value = value.tolist()
        if value and isinstance(value[0], list):
            if len(value) != 1:
                raise ValueError('Expected one chat conversation')
            value = value[0]
        if not isinstance(value, list) or not all(isinstance(x, int) for x in value):
            raise TypeError('Chat tokenizer must return token IDs')
        return value
    prompt = ids(tokenizer.apply_chat_template(row['messages'][:-1], tokenize=True, add_generation_prompt=True))
    whole = ids(tokenizer.apply_chat_template(row['messages'], tokenize=True, add_generation_prompt=False))
    if whole[:len(prompt)] != prompt:
        raise ValueError('Chat template prefix mismatch; completion mask must be reviewed')
    if len(whole) > max_length:
        raise ValueError('Sample exceeds token limit; curate evidence instead of silently truncating')
    labels = [-100] * len(prompt) + whole[len(prompt):]
    if all(x == -100 for x in labels):
        raise ValueError('No supervised assistant tokens')
    return {'input_ids': whole, 'attention_mask': [1] * len(whole), 'labels': labels}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--model', default='Qwen/Qwen3-4B-Instruct-2507')
    parser.add_argument('--revision', default='main')
    parser.add_argument('--lab-smoke', action='store_true')
    parser.add_argument('--tool-distillation', action='store_true')
    parser.add_argument('--benchmark', action='store_true')
    parser.add_argument('--inspect-only', action='store_true')
    parser.add_argument('--max-length', type=int, default=1024)
    parser.add_argument('--epochs', type=float, default=1)
    parser.add_argument('--rank', type=int, default=8)
    parser.add_argument('--learning-rate', type=float, default=1e-4)
    args = parser.parse_args()
    if sum((args.lab_smoke,args.tool_distillation,args.benchmark))>1:
        parser.error('Choose one explicit supervision regime')
    parts = inspect_splits(args.data, args.lab_smoke, args.tool_distillation, args.benchmark)
    summary = {'split_rows': {k: len(v) for k, v in parts.items()}, 'lab_smoke': args.lab_smoke,
               'tool_distillation': args.tool_distillation,
               'benchmark_ground_truth': args.benchmark,
               'expert_validated': False, 'note': 'Metadata assertions require human audit; hashes are not truth verification.'}
    if args.inspect_only:
        print(json.dumps(summary)); return
    out = Path(args.out)
    if out.exists():
        raise ValueError('Output exists; preserve previous experiments and choose a new directory')
    # Trainer may select DataParallel when two T4s are visible, even when the
    # quantized model is explicitly placed on cuda:0. Isolate before CUDA init.
    os.environ['CUDA_VISIBLE_DEVICES'] = '0'
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA GPU required for this Kaggle QLoRA recipe')
    if torch.cuda.device_count() != 1:
        raise RuntimeError('This QLoRA recipe requires exactly one visible GPU')
    from datasets import Dataset
    from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig, Trainer, TrainingArguments, set_seed
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    set_seed(42)
    bf16 = torch.cuda.is_bf16_supported()
    dtype = torch.bfloat16 if bf16 else torch.float16
    token = os.environ.get('HF_TOKEN')
    tokenizer = AutoTokenizer.from_pretrained(args.model, revision=args.revision, token=token)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = 'right'
    encoded = {k: [encode(row, tokenizer, args.max_length) for row in rows] for k, rows in parts.items()}
    model = AutoModelForCausalLM.from_pretrained(args.model, revision=args.revision, token=token,
        quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4',
            bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=dtype),
        device_map={'': 0}, torch_dtype=dtype, attn_implementation='eager')
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model)
    model = get_peft_model(model, LoraConfig(r=args.rank, lora_alpha=2 * args.rank, lora_dropout=0.05,
        target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj'], bias='none', task_type='CAUSAL_LM'))
    def collate(batch):
        size = max(len(x['input_ids']) for x in batch)
        return {key: torch.tensor([x[key] + [fill] * (size - len(x[key])) for x in batch])
            for key, fill in [('input_ids', tokenizer.pad_token_id), ('attention_mask', 0), ('labels', -100)]}
    out.mkdir(parents=True)
    import importlib.metadata as packages
    summary.update(model=args.model, requested_revision=args.revision,
        resolved_revision=getattr(model.config, '_commit_hash', None),
        gpu=torch.cuda.get_device_name(0), gpu_count=torch.cuda.device_count(),
        gpu_memory_bytes=torch.cuda.get_device_properties(0).total_memory,
        config={'rank': args.rank, 'epochs': args.epochs, 'max_length': args.max_length,
                'learning_rate': args.learning_rate, 'seed': 42, 'single_gpu': True},
        packages={k: packages.version(k) for k in ['torch', 'transformers', 'peft', 'datasets', 'bitsandbytes', 'accelerate']},
        data_sha256={k: hashlib.sha256((Path(args.data)/(k+'.jsonl')).read_bytes()).hexdigest() for k in parts})
    (out/'manifest.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    trainer = Trainer(model=model,
        args=TrainingArguments(output_dir=str(out/'checkpoints'), per_device_train_batch_size=1,
            per_device_eval_batch_size=1, gradient_accumulation_steps=16, learning_rate=args.learning_rate,
            num_train_epochs=args.epochs, bf16=bf16, fp16=not bf16, gradient_checkpointing=True,
            eval_strategy='epoch', save_strategy='epoch', save_total_limit=2,
            logging_steps=1, report_to='none', seed=42, optim='adamw_torch', push_to_hub=False),
        train_dataset=Dataset.from_list(encoded['train']), eval_dataset=Dataset.from_list(encoded['validation']),
        data_collator=collate)
    trained = trainer.train()
    trainer.save_model(str(out/'adapter'))
    tokenizer.save_pretrained(out/'adapter')
    (out/'training_metrics.json').write_text(json.dumps(trained.metrics, indent=2))
    (out/'validation_metrics.json').write_text(json.dumps(trainer.evaluate(), indent=2))
    # Held-out generation: the assistant/oracle answer is never sent to generate.
    model.eval(); model.config.use_cache = True
    results = []
    for row in parts['test']:
        prompt = tokenizer.apply_chat_template(row['messages'][:-1], tokenize=True, add_generation_prompt=True, return_tensors='pt').to(model.device)
        with torch.no_grad():
            generated = model.generate(prompt, attention_mask=torch.ones_like(prompt), max_new_tokens=384,
                do_sample=False, pad_token_id=tokenizer.pad_token_id)
        raw = tokenizer.decode(generated[0, prompt.shape[1]:], skip_special_tokens=True)
        expected = json.loads(row['messages'][-1]['content'])
        try:
            parsed = json.loads(raw)
            valid = isinstance(parsed, dict)
        except (ValueError, TypeError):
            parsed = {}; valid = False
        results.append({'sample_id': row['sample_id'], 'task': row['task'], 'response': raw,
            'json_valid': valid, 'decision_exact': valid and parsed.get('decision') == expected['decision'],
            'evidence_ids_exact': valid and parsed.get('evidence_ids') == expected.get('evidence_ids'),
            'human_semantic_review': 'pending'})
    (out/'test_generations.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in results))
    per_task = {}
    for task in sorted({r['task'] for r in results}):
        selected = [r for r in results if r['task'] == task]
        per_task[task] = {'rows':len(selected), **{key:sum(r[key] for r in selected) for key in ('json_valid','decision_exact','evidence_ids_exact')}}
    (out/'test_metrics.json').write_text(json.dumps({'rows': len(results), 'per_task': per_task,
        'json_valid': sum(r['json_valid'] for r in results),
        'decision_exact': sum(r['decision_exact'] for r in results),
        'evidence_ids_exact': sum(r['evidence_ids_exact'] for r in results),
        'expert_validated': False, 'semantic_review': 'pending',
        'scope': 'RCAEval injected-fault benchmark; disjoint service/fault families, single system, explanations not independently annotated' if args.benchmark else 'Synthetic specialist-output interpretation; shared templates, no real-incident generalization claim' if args.tool_distillation else 'Fictional machinery smoke test' if args.lab_smoke else 'One held-out evaluation; business efficacy not established'}, indent=2))
    print('Saved adapter and evaluation to ' + str(out))


if __name__ == '__main__':
    main()
