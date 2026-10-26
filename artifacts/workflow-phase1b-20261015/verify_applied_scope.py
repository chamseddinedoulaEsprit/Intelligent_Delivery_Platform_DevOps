"""Read-only source/migration audit against the phase 1B application receipt."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def main():
    receipt = json.loads((OUT / 'application-receipt.json').read_text(encoding='utf-8'))
    proposed = json.loads((OUT / 'source-hashes.json').read_text(encoding='utf-8'))
    expected = {**receipt['protected_hashes'], **receipt['files']}
    differences = [p for p, digest in expected.items()
                   if not (ROOT / p).is_file() or hashlib.sha256((ROOT / p).read_bytes()).hexdigest() != digest]
    proposal_differences = [p for p, digest in receipt['files'].items()
                           if proposed['files'][p]['proposed_sha256'] != digest]
    migration_paths = sorted(p.relative_to(ROOT).as_posix()
        for app in ('workflow', 'console')
        for p in (ROOT / 'devops_portal' / app / 'migrations').glob('*.py'))
    expected_migrations = sorted(p for p in receipt['protected_hashes'] if '/migrations/' in p)
    result = {'matches_reviewed_proposal': not proposal_differences,
              'all_applied_hashes_match': not differences,
              'new_migrations': migration_paths != expected_migrations,
              'source_mismatches': differences, 'proposal_mismatches': proposal_differences,
              'applied_files_checked': len(receipt['files']),
              'protected_files_checked': len(receipt['protected_hashes']),
              'migration_files': migration_paths, 'phase_1C_started': False}
    passed = not differences and not proposal_differences and not result['new_migrations']
    (OUT / 'applied-scope-results.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
