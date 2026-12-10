# -*- coding: utf-8 -*-
"""
Read-only anomaly audit for Monster Manual v.3.5 on Quest (prod).

Does NOT mutate production. Emits JSON + Markdown reports.

D&D scope: 3.5 only (SRD 3.5 + MM v.3.5 conventions).
Confidence:
  high   — clear conflict with curated SRD row or known contamination fingerprint
  medium — strong type/rule heuristic; review before fixing
  low    — hygiene / possible false positive; investigate

Usage:
  python scripts/audit_mm_statblock_anomalies.py
  python scripts/audit_mm_statblock_anomalies.py --from-dump scripts/_tmp_mm_statblock_dump.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from mm35_srd_reference import (  # noqa: E402
    ANIMAL_INT_ALLOWED,
    FIRE_GIANT_SKILL_FINGERPRINT,
    MINDLESS_TYPES_DEFAULT,
    NO_CON_TYPES_DEFAULT,
    USUALLY_EMPTY_SKILLS_TYPES,
    VERMIN_SRD_35,
)

sys.path.insert(
    0,
    str(
        Path.home()
        / "Downloads/Campanha de Forgotten Realms (Atual)/outputs/lena-dndtools-2026-12-02"
    ),
)

DUMP_PATH = ROOT / "_tmp_mm_statblock_dump.json"
REPORT_JSON = ROOT / "_tmp_mm_statblock_anomalies.json"
REPORT_MD = ROOT / "_tmp_mm_statblock_anomalies.md"

SIZE_NUM_RE = re.compile(
    r"(?i)(?:about|roughly|nearly|over|under)?\s*(\d+)\s*(?:feet|foot|ft\.?|pounds?|lbs?\.?|"
    r"inches?|inch|miles?|yards?|hd\b|hit dice)"
)
NDICE_RE = re.compile(r"(?i)\b(\d+)d\d+")
PAGE_NUM_RE = re.compile(r"(?i)\bpage\s+(\d+)\b")
AC_DUP_RE = re.compile(
    r"(?i)(touch\s+\d+).*\1|(flat-?footed\s+\d+).*\1"
)


def dump_from_prod() -> list[dict]:
    from production_transport import remote  # noqa: WPS433

    script = r"""
import json
from dnd.models import Monster, Rulebook
rb = Rulebook.objects.get(name='Monster Manual v.3.5')
rows = []
qs = (
    Monster.objects.filter(rulebook=rb)
    .select_related('type', 'size', 'rulebook')
    .prefetch_related('skills__skill', 'feats__feat', 'subtypes')
    .order_by('name', 'pk')
)
for m in qs:
    skills = [
        {'name': hs.skill.name, 'ranks': hs.ranks, 'extra': hs.extra or ''}
        for hs in m.skills.all()
    ]
    feats = [
        {'name': hf.feat.name, 'extra': hf.extra or ''}
        for hf in m.feats.all()
    ]
    rows.append({
        'pk': m.pk,
        'name': m.name,
        'slug': m.slug,
        'page': m.page,
        'size': m.size.name if m.size_id else None,
        'type': m.type.name if m.type_id else None,
        'subtypes': [s.name for s in m.subtypes.all()],
        'hit_dice': m.hit_dice,
        'armor_class': m.armor_class,
        'special_attacks': m.special_attacks,
        'special_qualities': m.special_qualities,
        'str': m.str, 'dex': m.dex, 'con': m.con,
        'int': m.int, 'wis': m.wis, 'cha': m.cha,
        'environment': m.environment,
        'organization': m.organization,
        'challenge_rating': m.challenge_rating,
        'treasure': m.treasure,
        'alignment': m.alignment,
        'advancement': m.advancement,
        'level_adjustment': m.level_adjustment,
        'description': m.description or '',
        'combat': m.combat or '',
        'skills': skills,
        'feats': feats,
    })
print('DUMP=' + json.dumps(rows, ensure_ascii=False))
"""
    out = remote(
        "cd /opt/dndtools && docker compose exec -T app python manage.py shell",
        script=script,
        timeout=300,
    )
    raw = out.split("DUMP=", 1)[-1].strip()
    rows = json.loads(raw)
    DUMP_PATH.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return rows


def skill_set(monster: dict) -> frozenset[tuple[str, int]]:
    return frozenset((s["name"], int(s["ranks"])) for s in monster.get("skills") or [])


def skill_names(monster: dict) -> set[str]:
    return {s["name"] for s in monster.get("skills") or []}


def prose_numbers(monster: dict) -> set[int]:
    text = f"{monster.get('description') or ''}\n{monster.get('combat') or ''}"
    nums: set[int] = set()
    for rx in (SIZE_NUM_RE, NDICE_RE, PAGE_NUM_RE):
        for m in rx.finditer(text):
            try:
                nums.add(int(m.group(1)))
            except ValueError:
                pass
    # bare "N feet" / "N-foot" already covered; also grab leading HD count
    hd = monster.get("hit_dice") or ""
    m = re.match(r"(\d+)d", hd)
    if m:
        nums.add(int(m.group(1)))
    return nums


def add_finding(
    findings: list[dict],
    *,
    monster: dict,
    code: str,
    confidence: str,
    summary: str,
    detail: dict | None = None,
) -> None:
    findings.append(
        {
            "pk": monster["pk"],
            "name": monster["name"],
            "type": monster.get("type"),
            "page": monster.get("page"),
            "code": code,
            "confidence": confidence,
            "summary": summary,
            "detail": detail or {},
        }
    )


def analyze_monster(monster: dict, findings: list[dict]) -> None:
    name = monster["name"]
    mtype = monster.get("type") or ""
    skills = monster.get("skills") or []
    feats = monster.get("feats") or []
    la = monster.get("level_adjustment")
    intel = monster.get("int")
    con = monster.get("con")
    curated = VERMIN_SRD_35.get(name)

    # --- 1) Curated SRD 3.5 row (highest priority when present) ---
    if curated is not None:
        expected_skills = curated.get("skills")
        if expected_skills is not None:
            got = {(s["name"], int(s["ranks"])) for s in skills}
            exp = {(n, int(r)) for n, r in expected_skills}
            # ranks may be stored absolute; allow name-set compare if totals differ slightly
            if got != exp:
                got_names = {n for n, _ in got}
                exp_names = {n for n, _ in exp}
                extra_fg = FIRE_GIANT_SKILL_FINGERPRINT.issubset(got)
                only_extra_fg = (
                    exp
                    and extra_fg
                    and (got - FIRE_GIANT_SKILL_FINGERPRINT) == exp
                ) or (
                    exp
                    and extra_fg
                    and exp_names.issubset(got_names)
                    and (got_names - exp_names) <= {"Climb", "Jump"}
                )
                # Special case: empty expected but got Fire Giant fingerprint
                if not exp and got == FIRE_GIANT_SKILL_FINGERPRINT:
                    add_finding(
                        findings,
                        monster=monster,
                        code="skills_ocr_fire_giant_fingerprint",
                        confidence="high",
                        summary="Skills are exactly Climb +9 / Jump +9; SRD 3.5 expects — (PDF OCR bleed from Fire Giant).",
                        detail={"got": sorted(got), "expected": [], "srd": curated.get("source")},
                    )
                elif not exp and got:
                    add_finding(
                        findings,
                        monster=monster,
                        code="skills_should_be_emdash",
                        confidence="high",
                        summary=f"SRD 3.5 Skills: — but Quest has {len(got)} skill(s).",
                        detail={"got": sorted(got), "srd": curated.get("source")},
                    )
                elif exp and not got:
                    add_finding(
                        findings,
                        monster=monster,
                        code="skills_missing_vs_srd",
                        confidence="high",
                        summary="SRD 3.5 lists skills but Quest has none.",
                        detail={"expected": sorted(exp), "srd": curated.get("source")},
                    )
                elif extra_fg and exp and (got_names - {"Climb", "Jump"}) <= exp_names:
                    # Core skills look like SRD ± missing; Climb/Jump are OCR extras (section 2).
                    missing_names = exp_names - got_names
                    if missing_names:
                        # Hide -1 cannot be stored in PositiveSmallIntegerField ranks.
                        conf = (
                            "medium"
                            if missing_names <= {"Hide"}
                            else "high"
                        )
                        add_finding(
                            findings,
                            monster=monster,
                            code="skills_missing_names_vs_srd",
                            confidence=conf,
                            summary=f"Missing SRD skill name(s): {sorted(missing_names)}.",
                            detail={
                                "missing": sorted(missing_names),
                                "note": "MonsterHasSkill.ranks is unsigned; Hide -1 needs special handling.",
                                "srd": curated.get("source"),
                            },
                        )
                elif exp and got and got_names != exp_names:
                    missing = exp_names - got_names
                    extra = got_names - exp_names
                    # Known schema limit: Hide -1 cannot live in unsigned ranks.
                    if missing == {"Hide"} and not extra:
                        add_finding(
                            findings,
                            monster=monster,
                            code="skills_missing_names_vs_srd",
                            confidence="medium",
                            summary="Missing SRD skill Hide (-1); unsigned ranks cannot store negatives.",
                            detail={
                                "got": sorted(got),
                                "expected": sorted(exp),
                                "srd": curated.get("source"),
                            },
                        )
                    else:
                        add_finding(
                            findings,
                            monster=monster,
                            code="skills_mismatch_vs_srd",
                            confidence="high",
                            summary="Skill names disagree with curated SRD 3.5 row.",
                            detail={"got": sorted(got), "expected": sorted(exp), "srd": curated.get("source")},
                        )
                elif exp and got and got != exp:
                    add_finding(
                        findings,
                        monster=monster,
                        code="skills_totals_mismatch_vs_srd",
                        confidence="medium",
                        summary="Same skill names as SRD but different totals (check ranks vs printed bonus).",
                        detail={"got": sorted(got), "expected": sorted(exp), "srd": curated.get("source")},
                    )

        if curated.get("feats") == [] and feats:
            add_finding(
                findings,
                monster=monster,
                code="feats_should_be_emdash",
                confidence="high",
                summary="SRD 3.5 Feats: — but Quest has feats.",
                detail={"got": [f["name"] for f in feats], "srd": curated.get("source")},
            )

        if curated.get("la") is None and la is not None:
            add_finding(
                findings,
                monster=monster,
                code="la_should_be_emdash",
                confidence="high",
                summary=f"SRD 3.5 Level Adjustment: — but Quest has {la:+d}.",
                detail={"la": la, "srd": curated.get("source")},
            )

        org = monster.get("organization") or ""
        must = curated.get("organization_contains")
        if must and must.lower() not in org.lower():
            add_finding(
                findings,
                monster=monster,
                code="organization_missing_expected_token",
                confidence="high",
                summary=f"Organization should contain '{must}' (3.5 wording).",
                detail={"organization": org, "srd": curated.get("source")},
            )
        forbid = curated.get("organization_must_not_contain")
        if forbid and forbid.lower() in org.lower():
            add_finding(
                findings,
                monster=monster,
                code="organization_forbidden_token",
                confidence="high",
                summary=f"Organization contains '{forbid}' (likely 3.0 leftover for this entry).",
                detail={"organization": org, "srd": curated.get("source")},
            )

    # --- 2) Fire Giant OCR fingerprint (exact or as extra pair) ---
    got_set = skill_set(monster)
    has_climb9_jump9 = FIRE_GIANT_SKILL_FINGERPRINT.issubset(got_set)
    if name != "Fire Giant" and has_climb9_jump9:
        if got_set == FIRE_GIANT_SKILL_FINGERPRINT:
            if curated is None:
                add_finding(
                    findings,
                    monster=monster,
                    code="skills_ocr_fire_giant_fingerprint",
                    confidence="high",
                    summary="Exact Climb +9 / Jump +9 only — known bad PDF fill fingerprint (Fire Giant).",
                    detail={"skills": sorted(got_set)},
                )
        else:
            # Bee/Wasp/Mantis: legitimate skills kept, Climb/Jump appended by OCR fill.
            conf = "high" if (curated is not None or mtype == "Vermin") else "medium"
            add_finding(
                findings,
                monster=monster,
                code="skills_extra_climb9_jump9",
                confidence=conf,
                summary=(
                    "Has Climb +9 and Jump +9 in addition to other skills — "
                    "likely leftover from Fire Giant PDF OCR fill."
                ),
                detail={
                    "skills": sorted(got_set),
                    "extra": sorted(FIRE_GIANT_SKILL_FINGERPRINT),
                    "expected_without_extra": sorted(got_set - FIRE_GIANT_SKILL_FINGERPRINT),
                },
            )

    # --- 3) Mindless Int encoding ---
    # Quest schema: int is NOT nullable; mindless SRD "—" is often stored as 0.
    if mtype in MINDLESS_TYPES_DEFAULT and intel == 0:
        add_finding(
            findings,
            monster=monster,
            code="int_zero_mindless_type",
            confidence="medium",
            summary=(
                f"Type {mtype} is Mindless in SRD 3.5 (Int —). Quest stores int=0 "
                "(field is non-nullable). Display should show —, not 0."
            ),
            detail={"int": intel, "schema_note": "Monster.int has no null=True"},
        )
    elif mtype in MINDLESS_TYPES_DEFAULT and intel not in (0, None) and intel >= 1:
        # Rare but legal if entry grants Int; flag low for review.
        add_finding(
            findings,
            monster=monster,
            code="int_positive_on_usually_mindless_type",
            confidence="low",
            summary=f"Type {mtype} is usually Mindless, but int={intel}. Confirm entry exception.",
            detail={"int": intel},
        )

    # --- 4) Animal Int 1–2 ---
    if mtype == "Animal":
        if intel not in ANIMAL_INT_ALLOWED:
            add_finding(
                findings,
                monster=monster,
                code="animal_int_out_of_range",
                confidence="high",
                summary=f"Animal type must have Int 1 or 2 in 3.5; Quest has {intel}.",
                detail={"int": intel},
            )
        if not skills:
            add_finding(
                findings,
                monster=monster,
                code="animal_missing_skills",
                confidence="medium",
                summary="Animals almost always have skills in MM 3.5; Quest has none.",
                detail={},
            )
        if la is not None:
            add_finding(
                findings,
                monster=monster,
                code="animal_has_level_adjustment",
                confidence="medium",
                summary=f"Animals usually have LA —; Quest has {la:+d}. Verify (templates aside).",
                detail={"la": la},
            )

    # --- 5) Con — expectations ---
    if mtype in NO_CON_TYPES_DEFAULT and con is not None:
        add_finding(
            findings,
            monster=monster,
            code="con_present_on_no_con_type",
            confidence="medium",
            summary=f"Type {mtype} normally has Con — in 3.5; Quest has Con={con}.",
            detail={"con": con},
        )
    if mtype not in NO_CON_TYPES_DEFAULT and con is None and mtype not in {"", None}:
        # Some edge cases exist; keep low.
        add_finding(
            findings,
            monster=monster,
            code="con_null_unexpected_type",
            confidence="low",
            summary=f"Con is NULL on type {mtype} (usually only Undead/Construct).",
            detail={},
        )

    # --- 6) Usually empty skills by type (without curated exception) ---
    if (
        curated is None
        and mtype in USUALLY_EMPTY_SKILLS_TYPES
        and skills
        and intel in (0, None)
    ):
        add_finding(
            findings,
            monster=monster,
            code="skills_on_usually_mindless_construct_ooze",
            confidence="medium",
            summary=f"Type {mtype} with Int —/0 usually has Skills: —; Quest has {len(skills)}.",
            detail={"skills": [(s["name"], s["ranks"]) for s in skills]},
        )

    # --- 7) LA equals prose number (classic parse_la bleed) ---
    if la is not None and abs(la) <= 20:
        nums = prose_numbers(monster)
        if abs(la) in nums or la in nums:
            # Reduce confidence if LA equals CR (can be legitimate coincidence)
            conf = "medium"
            reasons = [f"LA {la:+d} appears as a number in description/combat/HD"]
            if la == monster.get("challenge_rating"):
                conf = "low"
                reasons.append("also equals CR — possible coincidence; review manually")
            if curated and curated.get("la") is None:
                conf = "high"
                reasons.append("curated SRD expects LA —")
            add_finding(
                findings,
                monster=monster,
                code="la_matches_prose_number",
                confidence=conf,
                summary="; ".join(reasons) + ".",
                detail={"la": la, "matching_numbers": sorted(n for n in nums if n == abs(la) or n == la)},
            )

    # --- 8) Hygiene ---
    sa = (monster.get("special_attacks") or "").strip()
    if sa in {"-", "–", "—"}:
        add_finding(
            findings,
            monster=monster,
            code="special_attacks_hyphen_placeholder",
            confidence="low",
            summary="special_attacks is a lone hyphen; prefer empty string so the line can hide.",
            detail={"special_attacks": sa},
        )
    sq = (monster.get("special_qualities") or "").strip()
    if sq in {"-", "–", "—"}:
        add_finding(
            findings,
            monster=monster,
            code="special_qualities_hyphen_placeholder",
            confidence="low",
            summary="special_qualities is a lone hyphen; prefer empty string.",
            detail={"special_qualities": sq},
        )

    ac = monster.get("armor_class") or ""
    if AC_DUP_RE.search(ac) or (
        ac.lower().count("touch") >= 2 and ac.lower().count("flat") >= 2
    ):
        add_finding(
            findings,
            monster=monster,
            code="armor_class_duplicated_touch_ff",
            confidence="medium",
            summary="armor_class string appears to duplicate touch/flat-footed clauses.",
            detail={"armor_class": ac},
        )

    if not (monster.get("treasure") or "").strip() and mtype in {"Animal", "Vermin"}:
        add_finding(
            findings,
            monster=monster,
            code="treasure_blank_animal_vermin",
            confidence="low",
            summary="Treasure blank; MM/SRD usually lists None (or honey exception for Giant Bee).",
            detail={},
        )


def analyze(rows: list[dict]) -> dict:
    findings: list[dict] = []
    for monster in rows:
        analyze_monster(monster, findings)

    by_code = Counter(f["code"] for f in findings)
    by_conf = Counter(f["confidence"] for f in findings)
    by_monster = defaultdict(list)
    for f in findings:
        by_monster[f["name"]].append(f["code"])

    # Cluster: monsters sharing exact Climb+9/Jump+9
    climb_jump = [
        m["name"]
        for m in rows
        if skill_set(m) == FIRE_GIANT_SKILL_FINGERPRINT and m["name"] != "Fire Giant"
    ]

    return {
        "scope": "Monster Manual v.3.5 only",
        "monster_count": len(rows),
        "finding_count": len(findings),
        "by_confidence": dict(by_conf),
        "by_code": dict(by_code.most_common()),
        "climb_jump_fingerprint_names": climb_jump,
        "findings": sorted(
            findings,
            key=lambda f: (
                {"high": 0, "medium": 1, "low": 2}.get(f["confidence"], 9),
                f["code"],
                f["name"],
            ),
        ),
    }


def to_markdown(report: dict) -> str:
    lines = [
        "# Auditoria MM v.3.5 — anomalias de stat block",
        "",
        f"- Escopo: **{report['scope']}**",
        f"- Monstros: **{report['monster_count']}**",
        f"- Achados: **{report['finding_count']}**",
        f"- Por confiança: `{report['by_confidence']}`",
        "",
        "## Fingerprint Climb +9 / Jump +9 (contaminação PDF)",
        "",
    ]
    names = report.get("climb_jump_fingerprint_names") or []
    if names:
        lines.append(", ".join(f"`{n}`" for n in names))
    else:
        lines.append("_nenhum_")
    lines += ["", "## Contagem por código", ""]
    for code, n in (report.get("by_code") or {}).items():
        lines.append(f"- `{code}`: {n}")

    lines += ["", "## Achados (high → low)", ""]
    current = None
    for f in report["findings"]:
        if f["confidence"] != current:
            current = f["confidence"]
            lines += ["", f"### Confiança: {current}", ""]
        lines.append(
            f"- **{f['name']}** (#{f['pk']}, {f.get('type')}, p.{f.get('page')}): "
            f"`{f['code']}` — {f['summary']}"
        )
    lines.append("")
    lines.append(
        "_Relatório somente leitura. Corrigir só após revisão humana; "
        "vermins como Giant Bee/Wasp têm perícias legítimas no SRD 3.5._"
    )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--from-dump",
        type=Path,
        help="Reuse an existing dump JSON instead of hitting prod",
    )
    parser.add_argument(
        "--dump-only",
        action="store_true",
        help="Only dump from prod; skip analysis",
    )
    args = parser.parse_args()

    if args.from_dump:
        rows = json.loads(args.from_dump.read_text(encoding="utf-8"))
    else:
        print("Dumping MM v.3.5 from prod…")
        rows = dump_from_prod()
        print(f"Wrote {DUMP_PATH} ({len(rows)} monsters)")

    if args.dump_only:
        return 0

    report = analyze(rows)
    REPORT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REPORT_MD.write_text(to_markdown(report), encoding="utf-8")
    print(f"Findings: {report['finding_count']} → {REPORT_JSON.name}, {REPORT_MD.name}")
    print("by_confidence:", report["by_confidence"])
    print("climb_jump_fingerprint:", report["climb_jump_fingerprint_names"])
    high = [f for f in report["findings"] if f["confidence"] == "high"]
    print(f"high sample ({min(12, len(high))}):")
    for f in high[:12]:
        print(f"  - {f['name']}: {f['code']} — {f['summary']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
