import json
from pathlib import Path


def md(source):
    return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(keepends=True)}


def code(source):
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source.splitlines(keepends=True),
    }


cells = [
    md("""# Export de la base Qwen3 pour Ollama (sans adaptateur)

Ce notebook n'entraîne rien et ne charge aucun adaptateur. Il convertit la base HF à une révision immuable vers GGUF BF16 puis Q4_K_M. Il s'arrête avant le téléchargement du modèle si le commit llama.cpp ne contient pas l'enregistrement `Qwen3ForCausalLM`.
"""),
    code("""import hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path

BASE_MODEL = "Qwen/Qwen3-4B-Instruct-2507"
BASE_REVISION = "cdbee75f17c01a7cc42f958dc650907174af0554"
LLAMA_CPP_REPO = "https://github.com/ggml-org/llama.cpp.git"
# Pin captured from ggml-org/llama.cpp master on 2026-10-11; the next cell
# verifies the Qwen3 converter registration at this exact commit.
LLAMA_CPP_COMMIT = "a9d27ac693ff0a1d3cba449c912c2b891904a4c7"
OUT = Path("/kaggle/working/ollama-qwen3-base-q4km-rerun-v5")
OUT.mkdir(parents=True, exist_ok=False)
DIAGNOSTICS = OUT / "diagnostics"
DIAGNOSTICS.mkdir()
WORK = Path("/tmp/idp-qwen3-base-work-v5")
WORK.mkdir(parents=True, exist_ok=False)

def run_cmd(label, args, **kwargs):
    try:
        result = subprocess.run(args, text=True, capture_output=True, **kwargs)
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""
        if isinstance(stdout, bytes):
            stdout = stdout.decode("utf-8", errors="replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", errors="replace")
        (DIAGNOSTICS / (label + ".stdout.txt")).write_text(stdout, encoding="utf-8")
        (DIAGNOSTICS / (label + ".stderr.txt")).write_text(stderr, encoding="utf-8")
        (DIAGNOSTICS / (label + ".exitcode.txt")).write_text("TIMEOUT\\n", encoding="utf-8")
        raise RuntimeError(f"Stage {label} timed out; full logs saved under {DIAGNOSTICS}") from exc
    (DIAGNOSTICS / (label + ".stdout.txt")).write_text(result.stdout or "", encoding="utf-8")
    (DIAGNOSTICS / (label + ".stderr.txt")).write_text(result.stderr or "", encoding="utf-8")
    (DIAGNOSTICS / (label + ".exitcode.txt")).write_text(str(result.returncode) + "\\n", encoding="utf-8")
    print(f"[{label}] returncode={result.returncode}")
    if result.stdout:
        print(result.stdout[-3000:])
    if result.stderr:
        print(result.stderr[-5000:])
    if result.returncode:
        raise RuntimeError(f"Stage {label} failed; full logs saved under {DIAGNOSTICS}")
    return result

print({"base": BASE_MODEL, "revision": BASE_REVISION, "llama_cpp_commit": LLAMA_CPP_COMMIT})
"""),
    code("""# Fetch only the pinned toolchain commit outside Kaggle's published output folder.
repo = Path("/tmp/idp-qwen3-llama.cpp")
repo.mkdir()
run_cmd("git_init", ["git", "-C", str(repo), "init"])
run_cmd("git_remote", ["git", "-C", str(repo), "remote", "add", "origin", LLAMA_CPP_REPO])
run_cmd("git_fetch", ["git", "-C", str(repo), "fetch", "--depth", "1", "origin", LLAMA_CPP_COMMIT])
run_cmd("git_checkout", ["git", "-C", str(repo), "checkout", "--detach", "FETCH_HEAD"])
actual = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
assert actual == LLAMA_CPP_COMMIT, (actual, LLAMA_CPP_COMMIT)
qwen_converter = (repo / "conversion" / "qwen.py").read_text(encoding="utf-8")
assert '"Qwen3ForCausalLM"' in qwen_converter and "MODEL_ARCH.QWEN3" in qwen_converter, "Pinned llama.cpp commit lacks Qwen3 registration; stop before HF download."
print("Pinned converter contains Qwen3ForCausalLM and GGUF QWEN3 registration.")
"""),
    code("""# Install the converter's declared Python requirements and build CPU tools.
run_cmd("pip_install", [sys.executable, "-m", "pip", "install", "-r", str(repo / "requirements.txt"), "huggingface_hub"])
build = repo / "build"
run_cmd("cmake_configure", ["cmake", "-S", str(repo), "-B", str(build), "-DGGML_CUDA=OFF", "-DLLAMA_BUILD_TESTS=OFF", "-DLLAMA_BUILD_EXAMPLES=ON"])
run_cmd("cmake_build", ["cmake", "--build", str(build), "--target", "llama-quantize", "llama-cli", "-j", "2"])
"""),
    code("""# Download exactly the pinned base revision; no adapter is requested.
from huggingface_hub import snapshot_download
model_dir = Path(snapshot_download(repo_id=BASE_MODEL, revision=BASE_REVISION, local_dir=str(WORK / "qwen3-base-hf")))
cfg = json.loads((model_dir / "config.json").read_text(encoding="utf-8"))
assert cfg.get("architectures", [None])[0] == "Qwen3ForCausalLM", cfg.get("architectures")
print("HF config architecture:", cfg["architectures"][0])
"""),
    code("""# Convert to BF16 GGUF then quantize to Q4_K_M.
f16_gguf = WORK / "qwen3-4b-instruct-2507-bf16.gguf"
q4_gguf = OUT / "qwen3-4b-instruct-2507-bf16-q4_k_m.gguf"
run_cmd("convert_hf_to_gguf", [sys.executable, str(repo / "convert_hf_to_gguf.py"), str(model_dir), "--outfile", str(f16_gguf), "--outtype", "bf16"])
quantizer = build / "bin" / "llama-quantize"
run_cmd("quantize_q4_k_m", [str(quantizer), str(f16_gguf), str(q4_gguf), "Q4_K_M"])
assert q4_gguf.is_file() and q4_gguf.stat().st_size > 1_000_000_000
f16_gguf.unlink()
shutil.rmtree(model_dir, ignore_errors=True)
print("Removed transient BF16 GGUF and HF snapshot; retained Q4_K_M artifact only.")
"""),
    code("""# Smoke-load with llama.cpp; archive outputs and content hashes.
cli = build / "bin" / "llama-cli"
smoke = run_cmd("llama_cli_smoke", [str(cli), "-m", str(q4_gguf), "-c", "4096", "-p", "Réponds uniquement par ce JSON: {\\\"ok\\\":true}", "-n", "8", "--temp", "0", "--no-display-prompt"], timeout=1800)
(OUT / "llama-cli-smoke.stdout.txt").write_text(smoke.stdout, encoding="utf-8")
(OUT / "llama-cli-smoke.stderr.txt").write_text(smoke.stderr, encoding="utf-8")
assert smoke.returncode == 0, smoke.stderr[-5000:]

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

manifest = {
    "model": BASE_MODEL,
    "model_revision": BASE_REVISION,
    "architecture": "Qwen3ForCausalLM",
    "llama_cpp_repo": LLAMA_CPP_REPO,
    "llama_cpp_commit": actual,
    "conversion_dtype": "bf16",
    "quantization": "Q4_K_M",
    "adapter_included": False,
    "gguf_file": q4_gguf.name,
    "gguf_bytes": q4_gguf.stat().st_size,
    "gguf_sha256": sha256(q4_gguf),
    "smoke_test_returncode": smoke.returncode,
    "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
}
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\\n", encoding="utf-8")
modelfile = "\\n".join([
    "FROM ./" + q4_gguf.name,
    "PARAMETER temperature 0",
    "PARAMETER seed 42",
    "PARAMETER num_ctx 4096",
    "",
])
(OUT / "Modelfile").write_text(modelfile, encoding="utf-8")
print(json.dumps(manifest, indent=2))
print("Download the GGUF, manifest.json, Modelfile, and smoke logs directly from Kaggle outputs.")
"""),
]

notebook = {
    "cells": cells,
    "metadata": {
        "kaggle": {"accelerator": "nvidiaTeslaT4", "dataSources": [], "isInternetEnabled": True},
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.10.12"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}
Path(__file__).with_name("conversion.ipynb").write_text(json.dumps(notebook, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
