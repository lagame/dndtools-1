"""Read-only crosswalk. A title match is a candidate, never editorial approval."""
import collections
import json
from pathlib import Path
import re
import unicodedata


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8-sig').splitlines() if line.strip()]


def normalized_title(value):
    value = unicodedata.normalize('NFKD', value).casefold()
    return re.sub(r'[^a-z0-9]', '', value)


def crosswalk(site_rows, catalog_dir, book_id=86):
    local = read_jsonl(Path(catalog_dir) / 'spells.jsonl')
    by_name = collections.defaultdict(list)
    for row in local:
        by_name[normalized_title(row['title_en'])].append(row)
    pairs, ambiguous, unmatched = [], [], []
    seen = set()
    for row in site_rows:
        if row.get('book_id', row.get('book')) != book_id:
            continue
        candidates = by_name.get(normalized_title(row['name']), [])
        if not candidates:
            unmatched.append(row['id'])
        elif len(candidates) != 1:
            ambiguous.append({'id': row['id'], 'candidates': [r['spell_id'] for r in candidates]})
        else:
            other = candidates[0]
            seen.add(other['spell_id'])
            pairs.append({'id': row['id'], 'local_id': other['spell_id'], 'name': row['name'],
                'site_page': row.get('page'), 'local_page': other['page_printed_start'],
                'page_match': row.get('page') == other['page_printed_start'],
                'translation_state': row['state'], 'match_status': 'candidate', 'approved': False})
    return {'pairs': pairs, 'ambiguous': ambiguous, 'site_unmatched': unmatched,
            'local_unmatched': [r['spell_id'] for r in local if r['spell_id'] not in seen]}


def source_blocks(catalog_dir, local_id):
    rows = read_jsonl(Path(catalog_dir) / 'spell_text_blocks.jsonl')
    rows = sorted([r for r in rows if r['spell_id'] == local_id], key=lambda r: r['sequence'])
    if not rows or len({r['block_id'] for r in rows}) != len(rows):
        raise ValueError('Missing or duplicate source blocks')
    return rows
