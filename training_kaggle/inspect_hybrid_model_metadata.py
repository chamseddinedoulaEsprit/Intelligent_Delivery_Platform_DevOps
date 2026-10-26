"""Download pinned public metadata/tokenizer templates only, never weights."""
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

MODELS = {
    "Qwen/Qwen3-4B-Instruct-2507": "cdbee75f17c01a7cc42f958dc650907174af0554",
    "Qwen/Qwen3-8B": "b968826d9c46dd6066d109eabc6255188de91218",
    "Qwen/Qwen2.5-Coder-7B-Instruct": "c03e6d358207e414f1eca0bb1891e29f1db0e242",
}


def main():
    out = Path("training_kaggle/results/hybrid-model-metadata-20261011")
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    for model, revision in MODELS.items():
        folder = out / model.split("/")[1]
        folder.mkdir()
        sources, hashes = {}, {}
        for name, url in {
            "api.json": f"https://huggingface.co/api/models/{model}/revision/{revision}",
            "tokenizer_config.json": f"https://huggingface.co/{model}/resolve/{revision}/tokenizer_config.json",
            "config.json": f"https://huggingface.co/{model}/resolve/{revision}/config.json",
        }.items():
            with urllib.request.urlopen(url, timeout=30) as response:
                raw = response.read()
            (folder / name).write_bytes(raw)
            sources[name] = url
            hashes[name] = hashlib.sha256(raw).hexdigest()
        info = json.loads((folder / "api.json").read_bytes())
        assert info["sha"] == revision
        tokenizer = json.loads((folder / "tokenizer_config.json").read_bytes())
        template = tokenizer["chat_template"]
        assert isinstance(template, str)
        (folder / "chat_template.jinja").write_bytes(template.encode())
        rows.append({"model": model, "revision": revision, "sources": sources, "sha256": hashes,
                     "chat_template_sha256": hashlib.sha256(template.encode()).hexdigest(),
                     "parameters": info.get("safetensors", {}).get("total"),
                     "requires_nonthinking_switch": "enable_thinking" in template,
                     "weights_loaded": False, "t4_memory_verified": False})
    manifest = {"checked_at": datetime.now(timezone.utc).isoformat(), "models": rows,
                "generation_executed": False, "weights_downloaded": False}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
