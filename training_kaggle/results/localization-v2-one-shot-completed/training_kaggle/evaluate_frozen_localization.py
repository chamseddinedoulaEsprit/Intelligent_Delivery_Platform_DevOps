"""Inference-only comparison. References are read only after all generations."""
import argparse
import hashlib
import json
import os
from pathlib import Path

MODEL = 'Qwen/Qwen3-4B-Instruct-2507'
REVISION = 'cdbee75f17c01a7cc42f958dc650907174af0554'
SYSTEM = '''Analyze only the supplied failure evidence. Return exactly one JSON object:
{"task":"fault_localization","status":"candidate",
"ranked_files":["exact candidate file paths, best first"],"evidence_ids":[],
"explanation":"short evidence-based explanation","confidence":null,
"authorizes_execution":false}.
The status field must contain exactly one of these strings: "candidate" or
"insufficient_evidence". Never join these strings or copy an enum description.
Select only files present in tool_outputs.candidates. Do not repeat files.
Cite only supplied evidence IDs. A stack frame or candidate is not proof of root cause.
Abstain with an empty ranked_files list when evidence is insufficient.
Never invent a confidence probability or authorize an action.'''


def read_rows(path):
    return [json.loads(x) for x in Path(path).read_text(encoding='utf-8').splitlines() if x.strip()]


def validate(raw, request):
    try:
        answer = json.loads(raw)
    except (ValueError, TypeError):
        return None, ['invalid_json']
    if not isinstance(answer, dict):
        return None, ['not_object']
    errors = []
    files = answer.get('ranked_files')
    ids = answer.get('evidence_ids')
    allowed_files = {c['file'] for c in request['tool_outputs']['candidates']}
    allowed_ids = {e['id'] for e in request['evidence']}
    if not isinstance(files, list) or any(not isinstance(f, str) for f in files):
        errors.append('invalid_files')
    elif len(files) != len(set(files)) or not set(files) <= allowed_files:
        errors.append('unknown_or_duplicate_files')
    if not isinstance(ids, list) or any(not isinstance(i, str) for i in ids):
        errors.append('invalid_evidence')
    elif len(ids) != len(set(ids)) or not set(ids) <= allowed_ids:
        errors.append('unknown_or_duplicate_evidence')
    if answer.get('task') != request['task']:
        errors.append('task_mismatch')
    if answer.get('confidence', 'missing') is not None:
        errors.append('invented_confidence')
    if answer.get('authorizes_execution') is not False:
        errors.append('execution_authorization')
    status = answer.get('status')
    if status not in ('candidate', 'insufficient_evidence'):
        errors.append('invalid_status')
    elif status == 'candidate' and (not files or not ids):
        errors.append('unsupported_candidate')
    elif status == 'insufficient_evidence' and files:
        errors.append('invalid_abstention')
    if not isinstance(answer.get('explanation'), str) or not answer['explanation'].strip():
        errors.append('missing_explanation')
    return answer, errors


def score(results, references, planned):
    ranks = []
    for row in results:
        files = row['parsed']['ranked_files'] if row['schema_valid'] else []
        targets = references[row['incident_id']]
        ranks.append(next((i+1 for i, f in enumerate(files) if f in targets), None))
    n = len(results)
    return {'available_cases': n, 'planned_cases': planned, 'unavailable_cases': planned-n,
        'json_valid': sum(r['parsed'] is not None for r in results),
        'schema_valid': sum(r['schema_valid'] for r in results),
        'abstentions': sum(r['schema_valid'] and r['parsed']['status']=='insufficient_evidence' for r in results),
        'patch_location_top1': sum(r==1 for r in ranks)/n,
        'patch_location_top3': sum(r is not None and r<=3 for r in ranks)/n,
        'patch_location_mrr': sum(1/r for r in ranks if r)/n,
        'top1_over_planned_cases': sum(r==1 for r in ranks)/planned,
        'semantic_review': 'pending', 'expert_validated': False,
        'scope': 'Patch-file overlap, not confirmed causal correctness; legacy adapters tested with a common new schema.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--benchmark', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--adapter', action='append', default=[], help='NAME=PATH')
    parser.add_argument('--inspect-only', action='store_true')
    args = parser.parse_args()
    root = Path(args.benchmark)
    freeze = json.loads((root/'freeze_manifest.json').read_text(encoding='utf-8'))
    split = freeze.get('split', 'test')
    if split not in ('test', 'validation'):
        raise ValueError('Unsupported evaluation split')
    data = root/(split+'-inputs.jsonl')
    expected = next(v for k,v in freeze['sha256'].items() if k.replace('\\','/').endswith('/'+data.name))
    if hashlib.sha256(data.read_bytes()).hexdigest() != expected:
        raise ValueError('Frozen inputs changed')
    requests = read_rows(data)
    if len(requests) != freeze['available_inputs'] or len({r['incident_id'] for r in requests}) != len(requests):
        raise ValueError('Invalid benchmark inventory')
    adapters = dict(s.split('=', 1) for s in args.adapter)
    if len(adapters) != len(args.adapter) or 'base' in adapters:
        raise ValueError('Duplicate/reserved experiment name')
    for path in adapters.values():
        config = json.loads((Path(path)/'adapter_config.json').read_text())
        if config['base_model_name_or_path'] != MODEL:
            raise ValueError('Adapter base model mismatch')
    summary = {'split':split, 'prompt_version':'localization-v2-explicit-enum',
        'experiments': ['base', *adapters], 'available_cases': len(requests),
        'planned_cases': freeze['planned_cases'], 'training_executed': False,
        'prompt_sha256': hashlib.sha256(SYSTEM.encode()).hexdigest(), 'model': MODEL,
        'revision': REVISION, 'max_input_tokens': 32768, 'max_new_tokens': 512,
        'do_sample': False, 'seed': 42, 'input_sha256': expected,
        'attention_implementation': 'sdpa', 'sdpa_backend': 'custom_bounded_matmul',
        'sdpa_native_gqa': False, 'attention_compute': 'exact_query_blocks_128'}
    if args.inspect_only:
        print(json.dumps(summary, indent=2)); return
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=False)
    os.environ['CUDA_VISIBLE_DEVICES'] = '0'
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig, set_seed
    from peft import PeftModel
    from transformers.modeling_utils import ALL_ATTENTION_FUNCTIONS
    from bounded_attention import bounded_attention
    # Keep SDPA mask construction while replacing its unavailable T4 kernel.
    ALL_ATTENTION_FUNCTIONS.register('sdpa', bounded_attention)
    if not torch.cuda.is_available():
        raise RuntimeError('Run this evaluation on a Kaggle GPU')
    set_seed(42)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    model = AutoModelForCausalLM.from_pretrained(MODEL, revision=REVISION,
        quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4',
            bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=dtype),
        device_map={'':0}, torch_dtype=dtype, attn_implementation='sdpa')
    encoded = []
    for request in requests:
        prompt = tokenizer.apply_chat_template([{'role':'system','content':SYSTEM},
            {'role':'user','content':json.dumps(request, ensure_ascii=False)}],
            tokenize=True, add_generation_prompt=True, return_tensors='pt')
        if prompt.shape[1] > summary['max_input_tokens']:
            raise ValueError('Input too long; no silent truncation: '+request['incident_id'])
        encoded.append(prompt)
    summary.update(gpu=torch.cuda.get_device_name(0), input_token_lengths=[p.shape[1] for p in encoded],
        adapter_sha256={name:{p.name:hashlib.sha256(p.read_bytes()).hexdigest()
            for p in Path(path).glob('*') if p.is_file() and p.suffix in ('.json','.safetensors')}
            for name,path in adapters.items()})
    (out/'manifest.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    results = {}
    for name in ['base', *adapters]:
        if name != 'base':
            if isinstance(model, PeftModel):
                model.load_adapter(adapters[name], adapter_name=name, is_trainable=False)
                model.set_adapter(name)
            else:
                model = PeftModel.from_pretrained(model, adapters[name], adapter_name=name, is_trainable=False)
        model.eval()
        results[name] = []
        with (out/(name+'-generations.jsonl')).open('w',encoding='utf-8') as handle:
            for request, cpu_prompt in zip(requests, encoded):
                prompt = cpu_prompt.to(model.device)
                with torch.inference_mode():
                    generated = model.generate(prompt, attention_mask=torch.ones_like(prompt),
                        do_sample=False, max_new_tokens=512, pad_token_id=tokenizer.eos_token_id,
                        logits_to_keep=1)
                raw = tokenizer.decode(generated[0,prompt.shape[1]:],skip_special_tokens=True)
                # Release per-case tensors before processing the next long input.
                del generated, prompt
                torch.cuda.empty_cache()
                parsed, errors = validate(raw, request)
                row = {'incident_id':request['incident_id'],'response':raw,'parsed':parsed,
                    'schema_valid':not errors,'errors':errors,'semantic_review':'pending'}
                results[name].append(row)
                handle.write(json.dumps(row,ensure_ascii=False)+'\n'); handle.flush()
                print(name, request['incident_id'], 'schema_valid=',not errors, flush=True)
    # Load oracle metadata only after all model generations have been saved.
    packets_path = root/'review_packets.jsonl'
    expected_ref = next(v for k,v in freeze['sha256'].items() if k.replace('\\','/').endswith('/review_packets.jsonl'))
    if hashlib.sha256(packets_path.read_bytes()).hexdigest() != expected_ref:
        raise ValueError('Frozen references changed')
    packets = read_rows(packets_path)
    if any(p['split']!=split for p in packets):
        raise ValueError('Reference split mismatch')
    refs = {p['input']['incident_id']:p['reference']['patch_touched_files'] for p in packets}
    metrics = {name:score(rows, refs, freeze['planned_cases']) for name, rows in results.items()}
    (out/'comparison_metrics.json').write_text(json.dumps(metrics,indent=2),encoding='utf-8')
    print(json.dumps(metrics,indent=2))


if __name__ == '__main__':
    main()
