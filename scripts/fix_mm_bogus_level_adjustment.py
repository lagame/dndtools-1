# -*- coding: utf-8 -*-
"""
Fase 2: null bogus Level Adjustment on MM v.3.5 Animals (and residual Vermin).

Premium EN / SRD 3.5: Animals and typical Vermin have LA —.
Quest stored prose size numbers via parse_la bleed.

Default dry-run. Pass --apply to mutate prod.
"""
from __future__ import annotations

import argparse
import json
import re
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

OUT = ROOT / "_tmp_fix_mm_bogus_la.json"
SIZE_NUM_RE = re.compile(
    r"(?i)(?:about|roughly|nearly|over|under)?\s*(\d+)\s*"
    r"(?:feet|foot|ft\.?|pounds?|lbs?\.?|inches?|inch|miles?|yards?)"
)
NDICE_RE = re.compile(r"(?i)\b(\d+)d\d+")

# MM animals with real LA are not expected; keep explicit allowlist empty.
KEEP_LA_NAMES: set[str] = set()


def prose_numbers(description: str, combat: str, hit_dice: str) -> set[int]:
    text = f"{description}\n{combat}"
    nums: set[int] = set()
    for rx in (SIZE_NUM_RE, NDICE_RE):
        for m in rx.finditer(text):
            nums.add(int(m.group(1)))
    m = re.match(r"(\d+)d", hit_dice or "")
    if m:
        nums.add(int(m.group(1)))
    return nums


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    apply = bool(args.apply)

    from production_transport import remote

    script = f"""
import json, re
from django.db import transaction
from dnd.models import Monster, Rulebook

APPLY = {repr(apply)}
KEEP = set({json.dumps(sorted(KEEP_LA_NAMES))})
SIZE_NUM_RE = re.compile(
    r"(?i)(?:about|roughly|nearly|over|under)?\\s*(\\d+)\\s*"
    r"(?:feet|foot|ft\\.?|pounds?|lbs?\\.?|inches?|inch|miles?|yards?)"
)
NDICE_RE = re.compile(r"(?i)\\b(\\d+)d\\d+")

def prose_numbers(description, combat, hit_dice):
    text = f"{{description}}\\n{{combat}}"
    nums = set()
    for rx in (SIZE_NUM_RE, NDICE_RE):
        for m in rx.finditer(text or ''):
            nums.add(int(m.group(1)))
    m = re.match(r"(\\d+)d", hit_dice or "")
    if m:
        nums.add(int(m.group(1)))
    return nums

rb = Rulebook.objects.get(name='Monster Manual v.3.5')
qs = (
    Monster.objects.filter(rulebook=rb, level_adjustment__isnull=False)
    .select_related('type')
    .order_by('name', 'pk')
)
candidates = []
skipped = []
for m in qs:
    tname = m.type.name if m.type_id else ''
    la = m.level_adjustment
    nums = prose_numbers(m.description or '', m.combat or '', m.hit_dice or '')
    matches_prose = abs(la) in nums or la in nums
    if m.name in KEEP:
        skipped.append({{'pk': m.pk, 'name': m.name, 'la': la, 'reason': 'allowlist'}})
        continue
    # Animals: Premium EN samples all LA —; clear any LA.
    # Vermin: clear if matches prose OR any residual LA (MM vermin are LA —).
    # Fase 2 scope: Animal + Vermin only (Premium EN LA —). Do not touch
    # Giants/Outsiders/etc. even if LA coincides with a prose number.
    if tname == 'Animal':
        reason = 'animal_mm35_la_emdash'
    elif tname == 'Vermin':
        reason = 'vermin_mm35_la_emdash'
    else:
        skipped.append({{
            'pk': m.pk, 'name': m.name, 'type': tname, 'la': la,
            'reason': 'out_of_scope_type',
            'matches_prose': matches_prose,
            'prose_nums_sample': sorted(nums)[:12],
        }})
        continue
    candidates.append({{
        'pk': m.pk,
        'name': m.name,
        'type': tname,
        'before_la': la,
        'matches_prose': matches_prose,
        'reason': reason,
    }})

with transaction.atomic():
    updated = 0
    if APPLY:
        for c in candidates:
            Monster.objects.filter(pk=c['pk']).update(level_adjustment=None)
            updated += 1
            c['after_la'] = None
    else:
        for c in candidates:
            c['after_la'] = None
        transaction.set_rollback(True)

print('RESULT=' + json.dumps({{
    'apply': APPLY,
    'candidate_count': len(candidates),
    'updated': updated if APPLY else 0,
    'skipped_count': len(skipped),
    'candidates': candidates,
    'skipped': skipped,
}}, ensure_ascii=False))
"""

    out = remote(
        "cd /opt/dndtools && docker compose exec -T app python manage.py shell",
        script=script,
        timeout=240,
    )
    raw = out.split("RESULT=", 1)[-1].strip()
    data = json.loads(raw)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "apply": data["apply"],
                "candidate_count": data["candidate_count"],
                "updated": data["updated"],
                "skipped_count": data["skipped_count"],
                "by_type": {},
                "skipped_sample": data["skipped"][:15],
                "candidates_sample": data["candidates"][:15],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    from collections import Counter

    print("by_type", Counter(c["type"] for c in data["candidates"]))
    print("skipped_reasons", Counter(s["reason"] for s in data["skipped"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
