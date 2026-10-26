"""Prepare CPU bf16 merge and Q4_K_M export for the verified profile 3.05 v2 adapter."""
import argparse
import json
from pathlib import Path

from training_kaggle.prepare_profile107_export import build as build_export
from training_kaggle.profile_campaign import sha


ADAPTER = Path("training_kaggle/results/profile305-contract-v2-completed-20261012/idp-profile-3-05-20261012T194648Z/train/adapter")


def build(out):
    out = build_export(out, adapter=ADAPTER)
    path = out / "conversion.ipynb"
    notebook = json.loads(path.read_text(encoding="utf-8"))
    for cell in notebook["cells"]:
        source = "".join(cell["source"])
        source = source.replace("ollama-profile107-gitbugs-v3-q4km", "ollama-profile305-iac-v2-q4km")
        source = source.replace("idp-profile107-merge-work", "idp-profile305-merge-work")
        source = source.replace("idp-profile107-gitbugs-v3-q4_k_m.gguf", "idp-profile305-iac-v2-q4_k_m.gguf")
        source = source.replace('"profile_id": "1.07"', '"profile_id": "3.05"')
        source = source.replace("GitBugs_duplicate_links_templated_explanations",
                                "Checkov_public_fixtures_tool_interpretation_contract_v2")
        source = source.replace("exact completed 1.07 training", "exact completed 3.05 contract-v2 training")
        source = source.replace("profil 1.07", "profil 3.05")
        if cell["cell_type"] == "code":
            compile(source, "<305 conversion>", "exec")
        cell["source"] = source.splitlines(keepends=True)
    path.write_text(json.dumps(notebook, ensure_ascii=False, indent=2), encoding="utf-8")
    metadata_path = out / "kernel-metadata.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata.update(id="chamsdl/idp-profile305-iac-v2-gguf", title="IDP Profile305 IaC V2 GGUF",
                    kernel_sources=["chamsdl/idp-profile-3-05-contract-v2"])
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    preparation_path = out / "PREPARATION.json"
    preparation = json.loads(preparation_path.read_text(encoding="utf-8"))
    preparation.update(profile_id="3.05", notebook_sha256=sha(path),
                       source_kernel="chamsdl/idp-profile-3-05-contract-v2",
                       local_ollama_tag="idp-qwen3-iac-305:contract-v2-q4_k_m")
    preparation_path.write_text(json.dumps(preparation, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    print(build(parser.parse_args().out))
