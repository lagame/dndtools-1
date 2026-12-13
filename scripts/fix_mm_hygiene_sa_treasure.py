# -*- coding: utf-8 -*-
"""
Fase 4 hygiene (MM v.3.5):
- special_attacks / special_qualities lone '-' → ''
- treasure blank on Animal/Vermin → 'None' (except Giant Bee honey text if already set)

Default dry-run. Pass --apply to mutate prod.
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
OUT = ROOT / "_tmp_fix_mm_hygiene.json"
HYPHEN = {"-", "–", "—"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    apply = bool(args.apply)

    from production_transport import remote

    script = f"""
import json
from django.db import transaction
from dnd.models import Monster, Rulebook

APPLY = {repr(apply)}
HYPHEN = set(['-', '\\u2013', '\\u2014'])
rb = Rulebook.objects.get(name='Monster Manual v.3.5')
rows = []
with transaction.atomic():
    for m in Monster.objects.filter(rulebook=rb).select_related('type').order_by('pk'):
        changes = {{}}
        sa = (m.special_attacks or '').strip()
        sq = (m.special_qualities or '').strip()
        if sa in HYPHEN:
            changes['special_attacks'] = {{'before': m.special_attacks, 'after': ''}}
            if APPLY:
                m.special_attacks = ''
        if sq in HYPHEN:
            changes['special_qualities'] = {{'before': m.special_qualities, 'after': ''}}
            if APPLY:
                m.special_qualities = ''
        tname = m.type.name if m.type_id else ''
        treasure = m.treasure
        if tname in ('Animal', 'Vermin') and not (treasure or '').strip():
            # Giant Bee: Premium/SRD has honey treasure — leave blank only if we cannot
            # confidently set the full string without PT/EN localization work.
            if m.name == 'Giant Bee':
                changes['treasure'] = {{
                    'before': treasure,
                    'after': 'No coins; 1/4 goods (honey only); no items',
                    'note': 'srd_bee_honey',
                }}
                if APPLY:
                    m.treasure = 'No coins; 1/4 goods (honey only); no items'
            else:
                changes['treasure'] = {{'before': treasure, 'after': 'None'}}
                if APPLY:
                    m.treasure = 'None'
        if changes:
            if APPLY:
                fields = []
                if 'special_attacks' in changes:
                    fields.append('special_attacks')
                if 'special_qualities' in changes:
                    fields.append('special_qualities')
                if 'treasure' in changes:
                    fields.append('treasure')
                m.save(update_fields=fields)
            rows.append({{'pk': m.pk, 'name': m.name, 'type': tname, 'changes': changes}})
    if not APPLY:
        transaction.set_rollback(True)
print('RESULT=' + json.dumps({{'apply': APPLY, 'n': len(rows), 'rows': rows}}, ensure_ascii=False))
"""
    out = remote(
        "cd /opt/dndtools && docker compose exec -T app python manage.py shell",
        script=script,
        timeout=240,
    )
    raw = out.split("RESULT=", 1)[-1].strip()
    data = json.loads(raw)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"apply": data["apply"], "n": data["n"]}, indent=2))
    # summarize keys
    from collections import Counter

    keys = Counter()
    for r in data["rows"]:
        keys.update(r["changes"].keys())
    print("change_keys", dict(keys))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
