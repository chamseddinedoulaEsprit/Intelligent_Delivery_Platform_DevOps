"""Reuse the successful isolated conversion pipeline for the verified NAB adapter."""
import argparse
import json
from pathlib import Path

from training_kaggle.prepare_profile107_export import build as build_export
from training_kaggle.profile_campaign import sha

ADAPTER = Path('training_kaggle/results/selected-real-source-completed-20261012/idp-remaining-15-20261012T135949Z/4.03/results/train/adapter')


def build(out):
    out = build_export(out, adapter=ADAPTER)
    path = out / 'conversion.ipynb'
    nb = json.loads(path.read_text(encoding='utf-8'))
    for cell in nb['cells']:
        source = ''.join(cell['source'])
        source = source.replace('ollama-profile107-gitbugs-v3-q4km', 'ollama-profile403-nab-v1-q4km')
        source = source.replace('idp-profile107-merge-work', 'idp-profile403-merge-work')
        source = source.replace('idp-profile107-gitbugs-v3-q4_k_m.gguf', 'idp-profile403-nab-v1-q4_k_m.gguf')
        source = source.replace('"profile_id": "1.07"', '"profile_id": "4.03"')
        source = source.replace('GitBugs_duplicate_links_templated_explanations', 'real_metric_observations_tool_interpretation_not_human_anomaly_labels')
        source = source.replace('exact completed 1.07 training', 'exact completed 4.03 training')
        source = source.replace('profil 1.07 entraîné sur GitBugs', 'profil 4.03 entraîné sur NAB')
        if cell['cell_type'] == 'code':
            compile(source, '<403 conversion>', 'exec')
        cell['source'] = source.splitlines(keepends=True)
    path.write_text(json.dumps(nb, ensure_ascii=False, indent=2), encoding='utf-8')
    meta_path = out / 'kernel-metadata.json'
    meta = json.loads(meta_path.read_text())
    meta.update(id='chamsdl/idp-profile403-nab-gguf', title='IDP Profile403 NAB GGUF',
                kernel_sources=['chamsdl/idp-selected-real-source-qlora'])
    meta_path.write_text(json.dumps(meta, indent=2), encoding='utf-8')
    prep_path = out / 'PREPARATION.json'
    prep = json.loads(prep_path.read_text())
    prep.update(profile_id='4.03', notebook_sha256=sha(path),
                source_kernel='chamsdl/idp-selected-real-source-qlora',
                local_ollama_tag='idp-qwen3-anomaly-403:nab-v1-q4_k_m')
    prep_path.write_text(json.dumps(prep, indent=2), encoding='utf-8')
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    print(build(parser.parse_args().out))
