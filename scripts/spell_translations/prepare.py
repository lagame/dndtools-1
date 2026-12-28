"""Build local review artifacts; never reserve, approve or publish records."""
import argparse
import collections
import csv
import hashlib
import html
import json
from pathlib import Path
import sys

from .catalog import crosswalk, normalized_title, source_blocks

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'dndtools'))
from spell_workflow.checks import validate_candidate  # noqa: E402
from spell_workflow.policy import PROTECTED_IDS  # noqa: E402
from .publication import fingerprint  # noqa: E402


def dump(path, value):
    with path.open('x', encoding='utf8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def fingerprint_file(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def glossary_comparison(glossary, control):
    formal, manifests = [], []
    for path in (glossary.parent / 'flat_footed_pt.json', glossary.parent / 'phb_feats_pt.json', glossary):
        data = json.loads(path.read_text(encoding='utf8'))
        entries = data.get('entries', [])
        if data.get('en_name'):
            entries = [{'en': data['en_name'], 'pt': data['pt_br']['name']}]
        formal.extend(dict(entry, source=path.name) for entry in entries)
        manifests.append({'file': path.name, 'digest': fingerprint_file(path)})
    by_en = collections.defaultdict(list)
    for entry in formal:
        by_en[normalized_title(entry['en'])].append(entry)
    with control.open(encoding='utf-8-sig', newline='') as stream:
        own = list(csv.DictReader(stream, delimiter='\t'))
    conflicts, overlap = [], 0
    for row in own:
        matches = by_en.get(normalized_title(row['ingles']), [])
        if matches:
            overlap += 1
        pt = row['portugues_proposto'] or row['portugues_atual']
        for match in matches:
            if normalized_title(pt) != normalized_title(match['pt']):
                conflicts.append({'control_id': row['id'], 'en': row['ingles'],
                    'formal_pt': match['pt'], 'own_pt': pt, 'approval': row['aprovacao'],
                    'status': 'needs_context_review', 'resolved': False})
    duplicates = [{'en': entries[0]['en'], 'entries': entries, 'effective': entries[0]}
                  for entries in by_en.values() if len(entries) > 1]
    return {'formal_files_in_precedence_order': manifests, 'duplicates': duplicates,
            'control_file_digest': fingerprint_file(control), 'overlapping_rows': overlap,
            'conflicts': conflicts, 'policy': 'No automatic merge; approved contextual decisions prevail.'}


def field_anchors(entry, original, comparisons):
    result = {}
    for key, value in entry['payload'].items():
        anchor = {'source_file_digest': entry['source_file_digest'],
                  'printed_page': entry['printed_page'], 'pdf_page': entry['pdf_page'],
                  'comparison': 'pending'}
        explicit = comparisons.get(key)
        if explicit is not None:
            expected = dict(anchor, comparison='match', source_digest=fingerprint(original['source'][key]),
                            candidate_digest=fingerprint(value))
            if (any(explicit.get(k) != v for k, v in expected.items())
                    or not explicit.get('reference') or not explicit.get('compared_by')):
                raise ValueError('Field comparison is not bound to this exact source and candidate')
            anchor = dict(explicit)
        result[key] = anchor
    if set(comparisons) - set(result):
        raise ValueError('Comparison evidence has unknown fields')
    return result


def prepare(snapshot, catalog, glossary, control, draft, sources, output, comparisons=None):
    baseline = json.loads(snapshot.read_text(encoding='utf8'))
    packet = json.loads(draft.read_text(encoding='utf8'))
    if packet.get('publication_allowed') is not False:
        raise ValueError('Preparation only accepts non-publishable drafts')
    by_id = {r['id']: r for r in baseline['pilot']}
    comparisons = json.loads(comparisons.read_text(encoding='utf8')) if comparisons else {}
    sections = []
    for entry in packet['entries']:
        original = by_id[entry['id']]
        if (entry['id'] in PROTECTED_IDS or original['book'] != entry['book_id'] or original['state'] != 'missing'
                or original['snapshot']['translation'] is not None
                or not original['eligible']):
            raise ValueError('Identity or scope changed')
        validate_candidate(original['source'], entry['payload'])
        pdf = sources / entry['source_filename']
        entry['source_file_digest'] = fingerprint_file(pdf)
        entry['snapshot'] = original['snapshot']
        entry['source'] = original['source']
        unresolved = ['independent_review', 'pilot_approval']
        if not entry.get('errata_status'):
            unresolved.append('errata_pass')
        fields = field_anchors(entry, original, comparisons.get(str(entry['id']), {}))
        if any(anchor['comparison'] != 'match' for anchor in fields.values()):
            unresolved.append('field_comparison')
        entry['evidence'] = {'unresolved': unresolved, 'review': {'verdict': 'pending'}, 'fields': fields}
        if entry.get('local_id'):
            entry['reused_blocks'] = source_blocks(catalog, entry['local_id'])
        table = ''.join('<tr><th>' + html.escape(key) + '</th><td>' +
            html.escape(original['source'][key]) + '</td><td>' + html.escape(value) + '</td></tr>'
            for key, value in entry['payload'].items())
        notes = ''.join('<li>' + html.escape(note) + '</li>' for note in entry['notes'])
        sections.append(f'<section><h2>#{entry["id"]} — {html.escape(entry["payload"]["name"])}</h2>'
            f'<p>{html.escape(entry["source_filename"])} · página impressa {entry["printed_page"]}'
            f' · página PDF {entry["pdf_page"]}</p><ul>{notes}</ul>'
            '<table><thead><tr><th>Campo</th><th>Original</th><th>Proposta PT-BR</th></tr></thead>'
            f'<tbody>{table}</tbody></table></section>')
    # Complete all input validation before creating any artifact.
    matching = crosswalk(baseline['rows'], catalog)
    comparison = glossary_comparison(glossary, control)
    output.mkdir(parents=True, exist_ok=False)
    dump(output / 'pilot.json', packet)
    dump(output / 'compendium-crosswalk.json', matching)
    dump(output / 'glossary-conflicts.json', comparison)
    with (output / 'inventory.csv').open('x', newline='', encoding='utf-8-sig') as stream:
        writer = csv.writer(stream)
        writer.writerow(['book_id', 'book', 'edition', 'system', 'current', 'pending', 'excluded'])
        for book in baseline['books']:
            writer.writerow([book['id'], book['name'], book['edition'], book['system'],
                book['counts'].get('current', 0),
                sum(n for k, n in book['counts'].items() if k not in ('current', 'empty')),
                book['excluded']])
    document = '''<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<title>Piloto de Magias — revisão</title><style>
body{font:16px/1.55 system-ui;max-width:1200px;margin:auto;padding:28px;color:#17212b;background:#f7f6f2}
section{background:white;padding:24px;margin:24px 0;border:1px solid #ddd;border-radius:8px}
table{border-collapse:collapse;width:100%;table-layout:fixed}th,td{padding:12px;border:1px solid #ddd;vertical-align:top;white-space:pre-wrap;overflow-wrap:anywhere}
th:first-child{width:14%}thead{background:#e6edf1}.status{padding:16px;background:#fff1cd}
@media print{body{padding:0;font-size:11px}section{break-before:page}thead{display:table-header-group}}
</style><h1>Piloto de tradução de Magias</h1>
<p class="status">Rascunho para avaliação. Conferência bibliográfica inicial realizada; revisão independente
e aprovação editorial pendentes. Nenhum registro publicado.</p>
<p>Erratas: o arquivo oficial reunido pela Wizards foi consultado. O documento do Compêndio não altera
Choque Elétrico; não há documento específico de Monster Manual V ou Unearthed Arcana nesse arquivo.
Isso não prova a inexistência de qualquer outra errata. Consulte errata-research.json no diretório superior.</p>
<p>Escopo: três sublotes de uma Magia. As relações, páginas cadastradas e registros atuais não são alterados.
Os nomes propostos e as notas abaixo fazem parte da avaliação.</p>''' + ''.join(sections) + '</html>'
    (output / 'pilot.html').write_text(document, encoding='utf8')
    return {'entries': len(packet['entries']), 'crosswalk_candidates': len(matching['pairs']),
            'glossary_conflicts': len(comparison['conflicts']), 'publication_allowed': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for name in ('snapshot', 'catalog', 'glossary', 'control', 'draft', 'sources', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--comparisons', type=Path)
    print(json.dumps(prepare(**vars(parser.parse_args())), ensure_ascii=False))
