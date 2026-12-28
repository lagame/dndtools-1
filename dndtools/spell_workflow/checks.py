"""Conservative semantic alarms in addition to the existing numeric validator."""
from functools import cache
import importlib.util
from pathlib import Path
import re


@cache
def common_validator():
    path = Path(__file__).resolve().parents[2] / 'scripts/catalog_translations/validation.py'
    if not path.is_file():
        raise ValueError('Shared catalog validator is unavailable; publication refused.')
    spec = importlib.util.spec_from_file_location('_spell_catalog_validation', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.validate


def semantic_alarms(source, payload):
    alarms = []
    for field in source:
        en, pt = source[field].casefold(), payload.get(field, '').casefold()
        if field != 'description':
            continue
        negatives = re.findall(r"\b(?:cannot|can't|does not|doesn't|do not|don't|not affected)\b", en)
        if negatives and not re.search(r'\b(?:n[aã]o|nunca|nem|nenhum\w*)\b', pt):
            alarms.append('description: negative obligation missing')
        damage_types = [('fire', r'fogo'), ('cold', r'frio'),
                ('electricity', r'el[eé]tric\w*|eletricidade'), ('acid', r'[aá]cid\w*'),
                ('sonic', r's[oô]nic\w*')]
        # A shared noun can govern a short coordinated list: "dano normal de
        # fogo ou eletricidade". Keep every intermediate token a known damage
        # type and require an explicit conjunction/comma; an unrelated mention
        # of electricity elsewhere must not satisfy the obligation.
        damage_type = '(?:' + '|'.join(pattern for _, pattern in damage_types) + ')'
        coordinated_prefix = (damage_type + r'\b\s*(?:,\s*|\b(?:e|ou)\s+)'
                              r'(?:(?:de|por)\s+)?')
        for english, portuguese in damage_types:
            if re.search(r'\b' + english + r' damage\b', en) and not re.search(
                    r'\bdano\w*\s+(?:(?:normal|normais|adicional|adicionais|extra)\s+)?'
                    r'(?:(?:é|são)\s+)?(?:(?:de|por)\s+)?(?:' + coordinated_prefix + r')*(?:' + portuguese + r')\b', pt):
                # Explicit adjacent anaphora: "Metade desse dano é perfurante,
                # e o restante é de frio". Do not accept unrelated cold mentions,
                # negated clauses, or a sentence boundary between antecedents.
                physical_or_energy = damage_type + r'|perfurante|cortante|concuss[aã]o'
                remaining_half = (
                    r'\bmetade\s+(?:desse|do)\s+dano\s+é\s+(?:de\s+)?(?:'
                    + physical_or_energy + r')\s*,\s*e\s+'
                    r'(?:o restante|a outra metade)\s+é\s+(?:de\s+)?(?:'
                    + portuguese + r')\b'
                )
                if not re.search(remaining_half, pt):
                    alarms.append('description: damage type mismatch: ' + english)
        if 'ranged touch attack' in en and not re.search(r'ataque\w* de toque [aà] dist[aâ]ncia', pt):
            alarms.append('description: ranged touch attack obligation missing')
        caster_en = re.findall(r'([+-]\d+)\s+(?:to\s+)?caster level', en)
        caster_pt = re.findall(r'([+-]\d+)\s+(?:(?:no|ao)\s+)?n[ií]vel de conjurador', pt)
        if caster_en and sorted(caster_en) != sorted(caster_pt):
            alarms.append('description: caster-level modifier association changed')
        for label, en_pattern, pt_pattern in [
            ('save DC', r'([+-]\d+)\s+save dc', r'([+-]\d+)\s+(?:na\s+)?cd'),
        ]:
            a, b = re.findall(en_pattern, en), re.findall(pt_pattern, pt)
            if a and sorted(a) != sorted(b):
                alarms.append('description: modifier association changed: ' + label)
    return alarms


def validate_candidate(source, payload, limits=None):
    common_validator()(source, payload, limits)
    alarms = semantic_alarms(source, payload)
    if alarms:
        raise ValueError('; '.join(alarms))
