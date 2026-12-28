"""Prepare image briefs from real Forge equipment; does not call a generator.

Run: python scripts/forge_art_requests.py --output <directory>
The manifest is an art queue, not evidence that those pictures already exist.
"""
import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('forge_equipment', ROOT / 'dndtools/dnd/tools/forge_equipment.py')
equipment_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(equipment_module)
EQUIPMENT = equipment_module.EQUIPMENT


COMMON = (
    'One isolated fantasy RPG inventory item, painterly realistic material detail, '
    'physically readable construction. A genuine transparent RGBA background, '
    'square canvas, entire item visible with at least 8% clear padding. '
    'No character, hand, stand, pedestal, text, background or cast shadow. '
    'No flames, frost, lightning, magical particles or glow: the application adds '
    'those procedurally. Preserve the defining shape of the named equipment; '
    'do not substitute a sword for another weapon. '
)
TIERS = {
    'base': 'Base illustration. Clear practical construction, restrained ornament, readable silhouette.',
    'enhanced': 'Use the approved base image as reference. Make a physically distinct enhanced design: refined fittings, new engraving and crafted details. Preserve equipment identity, pose, dimensions and usable construction. Do not simulate improvement with opacity, color or glow alone.',
    'greater': 'Use the approved base and enhanced images as reference. Make a third, visibly grander physical design: intricate layered craftsmanship and distinctive fittings, while preserving the same equipment type, pose and plausible use. No added blades or spikes that change the weapon identity. No mere recoloring or glow.',
}


def briefs():
    result = []
    for identifier, equipment in EQUIPMENT.items():
        if not equipment.get('craftable', True):
            continue
        for tier, direction in TIERS.items():
            prompt = (f"Equipment: {equipment['name']}. Category: {equipment['kind']}. "
                      f"Original rules identity: {identifier}. " + COMMON + direction)
            if equipment.get('double'):
                prompt += ' Show both independent ends and the complete connecting handle.'
            if equipment.get('ammunition'):
                prompt += ' Show a single projectile, not an inventory pile.'
            if equipment.get('attached_to'):
                prompt += f" This is an attached component for {equipment['attached_to']}; show its recognizable attachment, not a separate sword."
            result.append({'equipment_id': identifier, 'name': equipment['name'],
                           'name_pt': equipment.get('name_pt', equipment['name']),
                           'tier': tier, 'filename': f'{identifier}-{tier}-v1.png',
                           'status': 'brief_only', 'prompt': prompt,
                           'sources': equipment.get('sources', [])})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    records = briefs()
    (args.output / 'art-requests.json').write_text(json.dumps({
        'schema': 'dndtools.forge-art-brief.v1', 'generator_called': False,
        'entries': records}, ensure_ascii=False, indent=2), encoding='utf8')
    lines = ['# Artes da Forja — pedidos de geração', '',
             'Esta lista não comprova que as artes foram produzidas. Gere primeiro uma',
             'peça para aprovar o estilo; depois use sua imagem como referência nos graus',
             'seguintes. Não é necessário executar a fila inteira de uma vez.', '',
             'Entrega: PNG RGBA transparente, 1024 × 1024 ou maior, com margens. Não',
             'incluir efeitos mágicos. Conservar o arquivo de origem e o nome indicado.',
             'A integração confere alfa, identidade, pose e máscara antes de habilitar.', '']
    for record in records:
        lines += [f"## {record['name_pt']} — {record['tier']}", '',
                  f"Arquivo: `{record['filename']}`", '', record['prompt'], '']
    (args.output / 'PROMPTS.md').write_text('\n'.join(lines), encoding='utf8')
    print(f'{len(records)} briefs prepared; no image generation was invoked.')


if __name__ == '__main__':
    main()
