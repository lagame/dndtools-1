# -*- coding: utf-8 -*-
"""
Curated D&D 3.5 SRD expectations for Monster Manual vermin/animals edge cases.

Scope: Monster Manual v.3.5 / SRD 3.5 only.
Purpose: anomaly detection — never treat these as auto-fix instructions.

Notes from SRD types:
- Animal: Int 1 or 2; usually has skills; treasure None; LA typically —
- Vermin: usually Mindless (Int —); skill points only if Int score exists;
  many entries still list racial skill bonuses (Bee/Wasp/Ant/Mantis/Spiders)
- Ooze: Mindless; Skills typically —
- Construct: most mindless; Con —; Skills/Feats typically —
- Undead: Con —

Skills lists use the printed total bonuses as shown on the SRD block
(Quest stores those totals in MonsterHasSkill.ranks).
"""

from __future__ import annotations

# Official book paths (MM v.3.5 only).
PDF_EN_PREMIUM = (
    r"C:\Users\Cris\Downloads\Campanha de Forgotten Realms (Atual)\Inglês"
    r"\DnD 3.5e - Monster Manual I (Premium Edition).pdf"
)
PDF_PT_DIGITAL = r"C:\Users\Cris\Desktop\DnD 3.5e - Livro Dos Monstros [Digital].pdf"

# Fingerprint of the known bad PDF OCR fill (Fire Giant skill pair).
# Legitimate owners of this *exact* two-skill set are listed separately.
FIRE_GIANT_SKILL_FINGERPRINT = frozenset({("Climb", 9), ("Jump", 9)})
LEGIT_CLIMB9_JUMP9_ONLY = frozenset(
    {
        # Full skill lists are longer; exact {Climb+9, Jump+9} alone is not legit MM.
    }
)

# Explicit SRD 3.5 expectations for MM vermin that are easy to get wrong.
# skills=None means "no curated row yet — do not invent".
# skills=[] means SRD lists Skills: —
# feats=[] means Feats: —
# la=None means Level Adjustment: —
VERMIN_SRD_35 = {
    "Giant Fire Beetle": {
        "skills": [],
        "feats": [],
        "la": None,
        "int": None,  # —
        "organization_must_not": [],
        "source": "https://www.d20srd.org/srd/monsters/giantFireBeetle.htm",
    },
    "Giant Bombardier Beetle": {
        "skills": [],
        "feats": [],
        "la": None,
        "int": None,
        "source": "https://www.d20srd.org/srd/monsters/giantBombardierBeetle.htm",
    },
    "Giant Stag Beetle": {
        "skills": [],
        "feats": [],
        "la": None,
        "int": None,
        "organization_contains": "mass",  # 3.5 wording (not 3.0 swarm)
        "organization_must_not_contain": "swarm",
        "source": "https://www.d20srd.org/srd/monsters/giantStagBeetle.htm",
    },
    "Giant Bee": {
        # Mindless vermin CAN still list racial skill bonuses on the block.
        "skills": [("Spot", 5), ("Survival", 1)],
        "feats": [],
        "la": None,
        "int": None,
        "source": "https://www.d20srd.org/srd/monsters/giantBee.htm",
    },
    "Giant Wasp": {
        "skills": [("Spot", 9), ("Survival", 1)],
        "feats": [],
        "la": None,
        "int": None,
        # 3.5 uses "swarm (2-5)" here — do NOT flag swarm as 3.0 leftover.
        "source": "https://www.d20srd.org/srd/monsters/giantWasp.htm",
    },
    "Giant Praying Mantis": {
        # SRD: Hide -1*, Spot +6. Quest MonsterHasSkill.ranks is PositiveSmallIntegerField
        # and cannot store -1 — compare carefully (name set / display), do not force -1 into DB.
        "skills": [("Hide", -1), ("Spot", 6)],
        "feats": [],
        "la": None,
        "int": None,
        "notes": "Hide -1 may need extra text or signed field; ranks column is unsigned today.",
        "source": "https://www.d20srd.org/srd/monsters/giantPrayingMantis.htm",
    },
    "Giant Ant, Worker": {
        "skills": [("Climb", 8)],
        "feats": [("Track", True)],  # bonus feat; Quest may store without B flag
        "la": None,
        "int": None,
        "source": "https://www.d20srd.org/srd/monsters/giantAnt.htm",
    },
    "Giant Ant, Soldier": {
        "skills": [("Climb", 10)],
        "feats": [("Track", True)],
        "la": None,
        "int": None,
        "source": "https://www.d20srd.org/srd/monsters/giantAnt.htm",
    },
    "Giant Ant, Queen": {
        "skills": [],
        "feats": [("Track", True)],
        "la": None,
        "int": None,
        "source": "https://www.d20srd.org/srd/monsters/giantAnt.htm",
    },
}

# Types that are Mindless by default in SRD 3.5 (Int —).
# Exception: individual entries may grant Int (rare for vermin/ooze).
MINDLESS_TYPES_DEFAULT = frozenset({"Vermin", "Ooze"})

# Types that usually have Con — in the stat block.
NO_CON_TYPES_DEFAULT = frozenset({"Undead", "Construct"})

# Types that usually have no skill points when mindless / Int —.
# Still allow curated exceptions via VERMIN_SRD_35 and racial-bonus vermin.
USUALLY_EMPTY_SKILLS_TYPES = frozenset({"Ooze", "Construct"})

# Animals in 3.5: Int must be 1 or 2; almost always have skills; LA usually —.
ANIMAL_INT_ALLOWED = frozenset({1, 2})
