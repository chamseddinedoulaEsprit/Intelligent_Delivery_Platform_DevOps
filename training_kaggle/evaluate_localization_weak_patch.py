"""Compare base Qwen and a weak-patch adapter on the held-out weak split."""
import argparse
import json
import os
from pathlib import Path

from training_kaggle.evaluate_frozen_localization import MODEL, REVISION, validate
from training_kaggle.inspect_localization_weak_corpus import inspect_weak_splits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True)
    parser.add_argument("--adapter", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    parts = inspect_weak_splits(args.data)
    rows = parts["validation"]
    requests = [json.loads(row["messages"][1]["content"]) for row in rows]
    references = [row["weak_target_files"] for row in rows]
    adapter_path = Path(args.adapter)
    adapter_config = json.loads((adapter_path / "adapter_config.json").read_text(encoding="utf-8"))
    if adapter_config.get("base_model_name_or_path") != MODEL:
        raise ValueError("Adapter base model mismatch")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=False)
    os.environ["CUDA_VISIBLE_DEVICES"] = "0"
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, set_seed
    if not torch.cuda.is_available():
        raise RuntimeError("Kaggle CUDA GPU required")
    set_seed(42)
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)

    def load_base():
        return AutoModelForCausalLM.from_pretrained(MODEL, revision=REVISION,
            quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=dtype),
            device_map={"": 0}, torch_dtype=dtype, attn_implementation="eager")

    prompts = [tokenizer.apply_chat_template(row["messages"][:2], tokenize=True,
        add_generation_prompt=True, return_tensors="pt") for row in rows]
    if any(prompt.shape[1] > 2048 for prompt in prompts):
        raise ValueError("Validation input exceeds 2048 tokens; refusing truncation")

    def generate(model, name):
        model.eval()
        generations = []
        with (out / f"{name}-generations.jsonl").open("w", encoding="utf-8") as handle:
            for request, prompt_cpu in zip(requests, prompts):
                prompt = prompt_cpu.to(model.device)
                with torch.inference_mode():
                    generated = model.generate(prompt, attention_mask=torch.ones_like(prompt),
                        do_sample=False, max_new_tokens=256, pad_token_id=tokenizer.eos_token_id)
                raw = tokenizer.decode(generated[0, prompt.shape[1]:], skip_special_tokens=True)
                parsed, errors = validate(raw, request)
                item = {"incident_id": request["incident_id"], "response": raw,
                        "parsed": parsed, "schema_valid": not errors, "errors": errors}
                generations.append(item)
                handle.write(json.dumps(item, ensure_ascii=False) + "\n")
                handle.flush()
                del generated, prompt
                torch.cuda.empty_cache()
                print(name, request["incident_id"], "schema_valid=", not errors, flush=True)
        return generations

    base_model = load_base()
    base_results = generate(base_model, "base")
    del base_model
    torch.cuda.empty_cache()
    adapted_model = PeftModel.from_pretrained(load_base(), adapter_path, is_trainable=False)
    adapter_results = generate(adapted_model, "weak_adapter")
    del adapted_model
    torch.cuda.empty_cache()

    def metrics(generations):
        reciprocal = []
        for result, target in zip(generations, references):
            files = result["parsed"]["ranked_files"] if result["schema_valid"] else []
            rank = next((i + 1 for i, path in enumerate(files) if path in target), None)
            reciprocal.append(1 / rank if rank is not None else 0.0)
        return {"cases": len(generations),
            "json_valid": sum(x["parsed"] is not None for x in generations),
            "schema_valid": sum(x["schema_valid"] for x in generations),
            "patch_overlap_top1": sum(x == 1 for x in reciprocal) / len(reciprocal),
            "patch_overlap_top3": sum(x > 0 for x in reciprocal) / len(reciprocal),
            "patch_overlap_mrr": sum(reciprocal) / len(reciprocal),
            "label_semantics": "weak patch-file overlap, not verified causal localization"}

    report = {"schema": "localization-weak-patch-evaluation-v1", "model": MODEL,
        "revision": REVISION, "split": "validation", "project_count": len({r["repository_id"] for r in rows}),
        "project_names": sorted({r["repository_id"] for r in rows}),
        "base": metrics(base_results), "weak_adapter": metrics(adapter_results),
        "expert_validated": False, "causal_validated": False, "semantic_review": "not_performed"}
    (out / "weak_patch_metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
