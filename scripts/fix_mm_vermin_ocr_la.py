# -*- coding: utf-8 -*-
"""
Fase 1: remove Fire Giant OCR skill pair from MM vermins; null bogus LA.

Default: dry-run. Pass --apply to mutate prod via production_transport.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(
    0,
    str(
        Path.home()
        / "Downloads/Campanha de Forgotten Realms (Atual)/outputs/lena-dndtools-2026-12-02"
    ),
)

# pk from prod dump / auditor
TARGETS = {
    497: {
        "name": "Giant Stag Beetle",
        "clear_climb_jump": True,
        "null_la": True,
        "keep_skills": [],
    },
    496: {
        "name": "Giant Fire Beetle",
        "clear_climb_jump": True,
        "null_la": True,
        "keep_skills": [],
    },
    494: {
        "name": "Giant Bee",
        "clear_climb_jump": True,
        "null_la": True,
        "keep_skills": ["Spot", "Survival"],
    },
    498: {
        "name": "Giant Wasp",
        "clear_climb_jump": True,
        "null_la": False,
        "keep_skills": ["Spot", "Survival"],
    },
    520: {
        "name": "Giant Praying Mantis",
        "clear_climb_jump": True,
        "null_la": False,
        "keep_skills": ["Spot"],  # Hide -1 deferred (unsigned ranks)
    },
    495: {
        "name": "Giant Bombardier Beetle",
        "clear_climb_jump": True,  # no-op if already clean
        "null_la": False,
        "keep_skills": [],
    },
}

OUT = ROOT / "_tmp_fix_mm_vermin_ocr_la.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    apply = bool(args.apply)

    from production_transport import remote

    payload = json.dumps({"targets": TARGETS, "apply": apply})
    script = r"""
import json
from django.db import transaction
from dnd.models import Monster, MonsterHasSkill, Rulebook

cfg = json.loads('''%s''')
apply = cfg['apply']
targets = {int(k): v for k, v in cfg['targets'].items()}
rb = Rulebook.objects.get(name='Monster Manual v.3.5')
rows = []
with transaction.atomic():
    for pk, spec in sorted(targets.items()):
        m = Monster.objects.filter(pk=pk, rulebook=rb).select_related('type').first()
        if not m:
            rows.append({'pk': pk, 'error': 'missing'})
            continue
        if m.name != spec['name']:
            rows.append({'pk': pk, 'error': 'name_mismatch', 'got': m.name, 'expected': spec['name']})
            continue
        before_skills = [
            {'name': hs.skill.name, 'ranks': hs.ranks, 'id': hs.id}
            for hs in m.skills.select_related('skill').all()
        ]
        before_la = m.level_adjustment
        deleted = []
        for hs in list(m.skills.select_related('skill').all()):
            if hs.skill.name in ('Climb', 'Jump') and hs.ranks == 9:
                deleted.append({'name': hs.skill.name, 'ranks': hs.ranks, 'id': hs.id})
                if apply:
                    hs.delete()
        la_changed = False
        if spec.get('null_la') and before_la is not None:
            la_changed = True
            if apply:
                m.level_adjustment = None
                m.save(update_fields=['level_adjustment'])
        after_skills = [
            {'name': hs.skill.name, 'ranks': hs.ranks}
            for hs in m.skills.select_related('skill').all()
        ] if apply else [
            s for s in before_skills
            if not (s['name'] in ('Climb', 'Jump') and s['ranks'] == 9)
        ]
        rows.append({
            'pk': pk,
            'name': m.name,
            'apply': apply,
            'before_la': before_la,
            'after_la': None if (spec.get('null_la') and before_la is not None) else before_la,
            'la_changed': la_changed,
            'before_skills': before_skills,
            'deleted_skills': deleted,
            'after_skills': after_skills,
        })
    if not apply:
        transaction.set_rollback(True)
print('RESULT=' + json.dumps({'apply': apply, 'rows': rows}, ensure_ascii=False))
""" % payload.replace("\\", "\\\\").replace("'", "\\'")

    # safer: write payload to remote via embedding as JSON in triple quotes differently
    # Rebuild without fragile quoting
    script = f"""
import json
from django.db import transaction
from dnd.models import Monster, MonsterHasSkill, Rulebook

cfg = json.loads({json.dumps(payload)})
apply = cfg['apply']
targets = {{int(k): v for k, v in cfg['targets'].items()}}
rb = Rulebook.objects.get(name='Monster Manual v.3.5')
rows = []
with transaction.atomic():
    for pk, spec in sorted(targets.items()):
        m = Monster.objects.filter(pk=pk, rulebook=rb).select_related('type').first()
        if not m:
            rows.append({{'pk': pk, 'error': 'missing'}})
            continue
        if m.name != spec['name']:
            rows.append({{'pk': pk, 'error': 'name_mismatch', 'got': m.name, 'expected': spec['name']}})
            continue
        before_skills = [
            {{'name': hs.skill.name, 'ranks': hs.ranks, 'id': hs.id}}
            for hs in m.skills.select_related('skill').all()
        ]
        before_la = m.level_adjustment
        deleted = []
        for hs in list(m.skills.select_related('skill').all()):
            if hs.skill.name in ('Climb', 'Jump') and hs.ranks == 9:
                deleted.append({{'name': hs.skill.name, 'ranks': hs.ranks, 'id': hs.id}})
                if apply:
                    hs.delete()
        la_changed = False
        if spec.get('null_la') and before_la is not None:
            la_changed = True
            if apply:
                m.level_adjustment = None
                m.save(update_fields=['level_adjustment'])
        if apply:
            after_skills = [
                {{'name': hs.skill.name, 'ranks': hs.ranks}}
                for hs in m.skills.select_related('skill').all()
            ]
            after_la = m.level_adjustment
        else:
            after_skills = [
                s for s in before_skills
                if not (s['name'] in ('Climb', 'Jump') and s['ranks'] == 9)
            ]
            after_la = None if (spec.get('null_la') and before_la is not None) else before_la
        rows.append({{
            'pk': pk,
            'name': m.name,
            'apply': apply,
            'before_la': before_la,
            'after_la': after_la,
            'la_changed': la_changed,
            'before_skills': before_skills,
            'deleted_skills': deleted,
            'after_skills': after_skills,
        }})
    if not apply:
        transaction.set_rollback(True)
print('RESULT=' + json.dumps({{'apply': apply, 'rows': rows}}, ensure_ascii=False))
"""

    out = remote(
        "cd /opt/dndtools && docker compose exec -T app python manage.py shell",
        script=script,
        timeout=180,
    )
    raw = out.split("RESULT=", 1)[-1].strip()
    data = json.loads(raw)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
