# Model-comparison protocol - addendum 1 - 2026-10-11

[FAIT] Additive clarification to model-comparison protocol v1. No comparison executed, no weights loaded. Historical protocols and guard remain unchanged.

## Official use and conversation formatting

[FAIT] All three official tokenizer configurations expose a `chat_template`. Apply each model's own pinned template to the same semantic two-message sequence: the frozen system instruction C, then the exact same user request with identical JSON bytes. Do not manually concatenate template tokens or share one model's template across models. Set `add_generation_prompt=True`, tokenize once, record rendered token length and tokenizer/template hashes. Use only the model-specific required control flags; raw system and user content remain identical.

[FAIT] Qwen3-4B-Instruct-2507 is the non-thinking 2507 instruct release and its pinned template has no `enable_thinking` control. Qwen3-8B's official template supports an `enable_thinking` parameter; explicitly call `apply_chat_template(..., enable_thinking=False)` and verify the rendered prompt omits the thinking prefix before any experiment. If installed tokenizer rejects this argument, or the rendered prompt retains a thinking prefix, mark Qwen3-8B excluded without substituting another prompt. Qwen2.5-Coder-7B-Instruct uses its own pinned template and has no Qwen3 thinking toggle. Sources: official model cards/configs in `results/hybrid-model-metadata-20261011/`.

[FAIT] Use identical frozen C as system message for all models. Do not use the model card's sample system prompt or add model-specific system wording. The template may add model-specific control tokens; that is intrinsic to applying the model's official template and is logged.

## Choice rule and T4 preflight

[FAIT] Choice is by model size, never by highest score. Pick the smallest eligible model that passes EVERY preregistered schema, guard, file, citation and directional abstention threshold. A larger model is eligible only if the smaller model fails and the larger passes all thresholds. If several larger models pass, pick the smallest of them. If none pass, retain Qwen3-4B as prototype reference without activation. Do not trade safety threshold failures for ranking/quality metrics.

[INTERPRÉTATION] Before campaign, separately load each pinned model on a Kaggle T4 using the common NF4/double-quant/FP16 setup. Measure load success, model/config/template/revision hashes, peak allocated and reserved GPU memory at load, after one fixed fictional short forward pass and after releasing each model; record CUDA/GPU and library versions. This is a technical preflight, not a benchmark generation. No cohort cases or outputs are used. Any failure marks that model ineligible; do not change quantization, dtype, offload, prompt or context to make it fit. If fictional preflight fixture itself is insufficient to establish the maximum context budget, it proves load only, not campaign memory sufficiency.

[INCONNU] T4 memory compatibility and actual peak consumption have not been measured. No model is currently declared eligible on T4.
