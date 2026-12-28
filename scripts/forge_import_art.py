"""Inspect and register local Forge artwork without editing its pixels.

Dry-run by default. --apply copies the original bytes and updates the registry.
A model definition JSON must explicitly identify its mask and equipment IDs.
Run after visual inspection; this script does not certify artwork identity.
"""
import argparse
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'dndtools/static/images/forge-visual'


def inspect_image(source):
    from PIL import Image
    with Image.open(source) as image:
        if image.format not in ('PNG', 'WEBP') or getattr(image, 'is_animated', False):
            raise ValueError('Artwork must be a static PNG or WebP image.')
        if not all(256 <= dimension <= 4096 for dimension in image.size):
            raise ValueError('Artwork dimensions must be between 256 and 4096 pixels.')
        if 'A' not in image.getbands():
            raise ValueError('Artwork needs a real alpha channel, not a checkerboard background.')
        histogram = image.getchannel('A').histogram()
        if not histogram[0] or not histogram[255] or histogram[0] == image.width * image.height:
            raise ValueError('Artwork needs both transparent and opaque pixels.')
        return {'width': image.width, 'height': image.height, 'format': image.format,
                'sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                'transparent_pixels': histogram[0]}


def prepare(registry, definition, source, tier, credit):
    identifier = definition.get('id', '')
    if not re.fullmatch(r'[a-z][a-z0-9_]{0,79}', identifier):
        raise ValueError('Use a bounded model identifier, never a path.')
    if tier not in ('base', 'enhanced', 'greater'):
        raise ValueError('Unknown artwork tier.')
    if not credit.strip():
        raise ValueError('Record the artwork credit and source.')
    metadata = inspect_image(source)
    spec = importlib.util.spec_from_file_location('forge_equipment', ROOT / 'dndtools/dnd/tools/forge_equipment.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    equipment_ids = definition.get('equipment_ids')
    if not isinstance(equipment_ids, list) or not equipment_ids or any(e not in module.EQUIPMENT for e in equipment_ids):
        raise ValueError('Explicit, known equipment IDs are required.')
    destination = definition.get('destination')
    if not isinstance(destination, list) or len(destination) != 4 or any(type(n) is not int for n in destination):
        raise ValueError('Supply destination [x,y,width,height] in the 640px canvas.')
    x, y, w, h = destination
    if min(x, y) < 0 or min(w, h) < 1 or x + w > 640 or y + h > 640:
        raise ValueError('The item must fit within the canvas.')
    mask = definition.get('mask')
    if not isinstance(mask, dict) or any(k not in ('diagonal_min', 'diagonal_fade_start', 'diagonal_fade_width', 'exclude_rect') for k in mask):
        raise ValueError('Supply an explicit supported emission mask.')
    for key, value in mask.items():
        if key == 'exclude_rect':
            if not isinstance(value, list) or len(value) != 4 or any(type(n) is not int or not 0 <= n <= 320 for n in value):
                raise ValueError('Invalid mask rectangle.')
        elif type(value) not in (int, float) or not -640 <= value <= 640 or key == 'diagonal_fade_width' and value <= 0:
            raise ValueError('Invalid emission mask value.')
    labels = definition.get('labels')
    if not isinstance(labels, dict) or any(not isinstance(labels.get(lang), str) or not 1 <= len(labels[lang]) <= 120 for lang in ('en', 'pt-br')):
        raise ValueError('Both English and Portuguese labels are required.')
    result = deepcopy(registry)
    existing = result['models'].get(identifier)
    if not existing and tier != 'base':
        raise ValueError('Register and inspect the base artwork first.')
    filename = f'{identifier}-{tier}-{metadata["sha256"][:12]}.{metadata["format"].lower()}'
    art = {'available': True, 'asset': filename, 'source': [0, 0, metadata['width'], metadata['height']],
           'destination': destination, 'mask': mask, 'sha256': metadata['sha256'], 'credit': credit.strip()}
    if existing is None:
        existing = {'id': identifier, 'labels': labels, 'equipment_ids': equipment_ids,
                    'source': art['source'], 'destination': destination, 'mask': mask,
                    'available': True, 'region': definition.get('region', 'configured_surface'), 'tiers': {}}
        result['models'][identifier] = existing
    elif existing.get('equipment_ids') != equipment_ids:
        raise ValueError('A new tier cannot silently change the equipment identities of a model.')
    existing.setdefault('tiers', {})[tier] = art
    return result, filename, metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--definition', type=Path, required=True)
    parser.add_argument('--tier', choices=('base', 'enhanced', 'greater'), required=True)
    parser.add_argument('--credit', required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    path = ASSETS / 'registry.json'
    original = path.read_bytes()
    registry, filename, metadata = prepare(json.loads(original), json.loads(args.definition.read_text(encoding='utf8')),
                                           args.source, args.tier, args.credit)
    if args.apply:
        target = ASSETS / filename
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != metadata['sha256']:
            raise ValueError('An existing asset has different bytes; nothing was overwritten.')
        if path.read_bytes() != original:
            raise ValueError('Registry changed during inspection; rerun against the current version.')
        if not target.exists():
            shutil.copyfile(args.source, target)
        temporary = path.with_suffix('.json.importing')
        temporary.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
        temporary.replace(path)
    print(json.dumps({'applied': args.apply, 'asset': filename, 'metadata': metadata,
                      'next': 'Review masks in the browser, synchronize the My D&D schema and run visual regression before publishing.'}, indent=2))


if __name__ == '__main__':
    main()
