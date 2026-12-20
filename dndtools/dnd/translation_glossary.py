"""Read approved terminology without changing the catalog or glossary files."""
import json
from pathlib import Path
import re


def approved_terms():
    folder = Path(__file__).parent / 'data' / 'glossary'
    terms = []
    for filename in ('flat_footed_pt.json', 'phb_feats_pt.json', 'catalog_terms_pt.json'):
        path = folder / filename
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding='utf-8'))
        entries = data.get('entries', [])
        if data.get('en_name'):
            entries = [{'en': data['en_name'], 'pt': data['pt_br']['name']}]
        for row in entries:
            terms.append({'en': row['en'], 'pt': row['pt'], 'source': filename})
    return terms


def relevant_terms(text, published=()):
    result, seen = [], set()
    # Explicit approved terminology takes precedence over catalog name pairs.
    terms = approved_terms() + [dict(en=en, pt=pt, source='Published translation') for en, pt in published]
    for term in terms:
        key = term['en'].casefold()
        if key not in seen and re.search(r'(?<!\w)' + re.escape(term['en']) + r'(?!\w)', text, re.I):
            result.append(term)
            seen.add(key)
    return result[:350]
