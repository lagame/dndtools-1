"""Generate/check phpBB's ID-only art manifest from the reviewed static registry.

No client path is accepted. Existing IDs are retained when an asset is temporarily
unavailable so stored configurations remain readable. Run --write after reviewing
a registry change, then commit the manifest with the assets.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / 'dndtools/static/images/forge-visual'
TARGET = ROOT / 'forum-lab/ext/dndtools/discussions/config/forge_models.json'


def expected():
    raw = (ART / 'registry.json').read_bytes()
    registry = json.loads(raw)
    assert registry['version'] == 1
    previous = json.loads(TARGET.read_text(encoding='utf-8')) if TARGET.exists() else {'models': {}}
    models = dict(previous['models'])
    for key, row in registry['models'].items():
        assert re.fullmatch(r'[a-z][a-z0-9_]{0,49}', key) and row['id'] == key
        asset = row.get('asset') or registry.get('asset')
        assert isinstance(asset, str) and Path(asset).name == asset and '/' not in asset and '\\' not in asset
        path = ART / asset
        if row.get('available') is not True or not path.is_file():
            # Never invent an available image or forget an already saved model ID.
            if key in models:
                models[key] = dict(models[key], available=False)
            continue
        labels = row.get('labels') or {'en': row['label'], 'pt-br': row['label']}
        assert all(isinstance(labels[x], str) and 0 < len(labels[x]) <= 100 for x in ('en', 'pt-br'))
        models[key] = {'labels': labels, 'available': True, 'asset': asset,
                       'asset_sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    assert models, 'No proven art model'
    return {'schema': 'dndtools.forge.saved-models.v1', 'version': 1,
            'registry_sha256': hashlib.sha256(raw).hexdigest(), 'models': models}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = expected()
    if args.write:
        TARGET.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    else:
        assert json.loads(TARGET.read_text(encoding='utf-8')) == result, 'Art/phpBB manifest drift; review and run --write'
    print(json.dumps({'models': list(result['models']), 'registry_sha256': result['registry_sha256'], 'verified': True}))


if __name__ == '__main__':
    main()
