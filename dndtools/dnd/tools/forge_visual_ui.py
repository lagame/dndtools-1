"""Presentation-only visual state. Never passed to the forge rules engine."""
import json
import math
from pathlib import Path
from django.utils.translation import gettext as _

EFFECTS = ('fire', 'ice', 'lightning', 'acid', 'sonic', 'protection',
           'abjuration', 'concealment', 'force', 'light', 'negative',
           'positive', 'healing', 'poison')


def visual_context(params, chosen=None):
    registry = json.loads((Path(__file__).resolve().parents[2] / 'static/images/forge-visual/registry.json').read_text(encoding='utf-8'))
    models = {key: row for key, row in registry['models'].items() if row.get('available', True)}
    warnings = []
    equipment = (chosen or {}).get('key') or params.get('equipment')
    matched = [key for key, row in models.items() if equipment in row.get('equipment_ids', [])]
    follow_equipment = params.get('visual_follow_equipment', 'no' if 'visual_model' in params else 'yes') == 'yes'
    default_model = matched[0] if len(matched) == 1 else next(iter(models))
    model = params.get('visual_model', default_model)
    if follow_equipment and len(matched) == 1:
        model = matched[0]
    if model not in models:
        warnings.append(_('The illustration was not recognized. Choose one of the available artworks.'))
        model = default_model
    effects = params.getlist('visual_effects')
    legacy = params.get('visual_effect', '')
    if effects and legacy:
        warnings.append(_('Conflicting visual effects were removed. Select up to three effects again.'))
        effects = []
    elif not effects and legacy and legacy != 'none':
        effects = [legacy]
    if len(effects) > 3 or len(set(effects)) != len(effects) or any(e not in EFFECTS for e in effects):
        warnings.append(_('The visual combination was not recognized. Select up to three effects again.'))
        effects = []
    try:
        intensity = float(params.get('visual_intensity', 100))
        if not math.isfinite(intensity) or not 0 <= intensity <= 150:
            raise ValueError
        if intensity.is_integer():
            intensity = int(intensity)
    except (ValueError, TypeError):
        intensity = 100
        warnings.append(_('Visual intensity must be between 0 and 150.'))
    if params.get('visual_duration', '4') != '4':
        warnings.append(_('Animations use the supported four-second duration.'))
    art_tier = params.get('visual_art_tier', 'base')
    if art_tier not in ('base', 'enhanced', 'greater'):
        warnings.append(_('The artwork tier was not recognized. The base illustration is shown.'))
        art_tier = 'base'
    if not models[model].get('tiers', {'base': {'available': True}}).get(art_tier, {}).get('available', True) or art_tier not in models[model].get('tiers', {'base': {}}):
        warnings.append(_('This artwork tier is not available for the selected illustration. The base artwork is shown.'))
        art_tier = 'base'
    mode = params.get('mode', 'guided')
    if mode not in ('guided', 'advanced'):
        mode = 'guided'
    step = params.get('step', '1')
    if step not in ('1', '2', '3'):
        step = '1'
    saved_id = params.get('saved_id', '')
    if len(saved_id) > 10 or not saved_id.isascii() or not saved_id.isdigit() or not 0 < int(saved_id) <= 2147483647:
        saved_id = ''
    saved_revision = params.get('saved_revision', '')
    if len(saved_revision) > 10 or not saved_revision.isascii() or not saved_revision.isdigit() or not 0 < int(saved_revision) <= 2147483647:
        saved_revision = ''
    state = {'model': model, 'effects': effects, 'intensity': intensity, 'duration': 4, 'art_tier': art_tier}
    if params.get('visual_effect_intensities'):
        try:
            levels = json.loads(params['visual_effect_intensities'])
            if (not isinstance(levels, dict) or not levels or len(levels) > 3 or
                any(key not in effects or isinstance(value, bool) or
                    not isinstance(value, (int, float)) or not math.isfinite(value) or
                    not 0 <= value <= 150 for key, value in levels.items())):
                raise ValueError
            state['effect_intensities'] = levels
        except (ValueError, TypeError, OverflowError):
            warnings.append(_('Visual intensity must be between 0 and 150.'))
    if 'visual_follow_equipment' in params:
        state['follow_equipment'] = follow_equipment
    return {'state': state, 'effect_intensities_json': json.dumps(state['effect_intensities']) if 'effect_intensities' in state else '', 'follow_equipment': follow_equipment,
            'has_artwork': not follow_equipment or model in matched,
            'mode': mode, 'step': int(step), 'saved_id': saved_id, 'saved_revision': saved_revision, 'warnings': warnings,
            'model_explicit': 'visual_model' in params,
            'models': [(key, _(row.get('label', key))) for key, row in models.items()],
            'registry_version': registry.get('version')}
