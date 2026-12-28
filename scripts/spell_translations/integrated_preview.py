"""Render a local review using the actual expert-note template, without a database."""
import argparse
import copy
import html
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from django.conf import settings
from django.template import Context, Engine

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'dndtools'))
from dnd.utilities import update_html_cache_attributes  # noqa: E402


def render(pilot, notes):
    if not settings.configured:
        settings.configure(USE_I18N=False, USE_TZ=True)
    engine = Engine(dirs=[str(ROOT / 'dndtools/templates')])
    block = engine.get_template('expert_notes/block.html')
    notes = notes['notes']
    css = (ROOT / 'dndtools/static/css/expert-notes.css').read_text(encoding='utf8')
    labels = {'name': 'Nome', 'casting_time': 'Tempo de execução', 'range': 'Alcance',
              'target': 'Alvo', 'effect': 'Efeito', 'duration': 'Duração',
              'saving_throw': 'Teste de resistência', 'spell_resistance': 'Resistência à Magia'}

    def note_html(resource, pk):
        cards = []
        for row in notes:
            if (row['resource'], row['target_pk']) != (resource, pk):
                continue
            card = copy.deepcopy(row['content'])
            for media in card['media']:
                media['url'] = row.get('preview_media', {}).get(media['url'], media['url'])
            cards.append(card)
        markup = block.render(Context({'expert_note_cards': cards,
            'request': SimpleNamespace(LANGUAGE_CODE='pt-br')}, autoescape=True))
        return markup.replace('expert-notes-heading', f'expert-notes-{resource}-{pk}'), bool(cards)

    sections = []
    for entry in pilot['entries']:
        text = SimpleNamespace(description=entry['payload']['description'])
        update_html_cache_attributes(text, 'description', normalize_source=False)
        fields = ''.join('<dt>' + html.escape(labels.get(k, k)) + '</dt><dd>' + html.escape(v) + '</dd>'
                         for k, v in entry['payload'].items() if k not in ('name', 'description'))
        table = ''.join('<tr><th>' + html.escape(k) + '</th><td>' + html.escape(entry['source'][k]) +
                        '</td><td>' + html.escape(v) + '</td></tr>' for k, v in entry['payload'].items())
        aside, has_notes = note_html('Spell', entry['id'])
        layout = 'expert-record-layout' if has_notes else 'plain-record'
        sections.append(f'<section id="spell-{entry["id"]}"><p class="eyebrow">Sublote #{entry["id"]}</p>'
            f'<h2>{html.escape(entry["payload"]["name"])}</h2><p>{html.escape(entry["source_filename"])}'
            f' · página {entry["printed_page"]} · PDF {entry["pdf_page"]}</p>'
            f'<div class="{layout}"><article class="expert-record-content"><dl class="spell-fields">{fields}</dl>'
            f'{text.description_html}</article>{aside}</div>'
            '<details><summary>Comparar original e proposta, campo por campo</summary>'
            f'<table><thead><tr><th>Campo</th><th>Original</th><th>Proposta</th></tr></thead><tbody>{table}</tbody></table></details></section>')
    aside, _ = note_html('Monster', 22)
    sections.append('<section id="example-notes"><p class="eyebrow">Casos documentados — sem alterar o registro</p>'
        '<h2>Assassino Luminoso (ND 3)</h2><div class="expert-record-layout"><article>'
        '<p>Duas notas distintas para o mesmo registro: errata oficial e revisão independente.</p>'
        '<p>O cadastro consultado já conserva o arco curto em 1d6, com crítico ×3, e não apresenta as poções retiradas pela errata.</p>'
        '<p>As notas apresentadas são rascunhos para aprovação. O registro e as três Magias de Assassino Luminoso permanecem preservados.</p>'
        f'</article>{aside}</div></section>')
    return '''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Magias — prévia integrada para aprovação</title><style>
:root{--line:#cbd5de;--paper:#fff;--ink:#182938}*{box-sizing:border-box}body{font:16px/1.6 system-ui;background:#f1f4f6;color:var(--ink);max-width:1280px;margin:auto;padding:24px}
header{border-bottom:4px solid #267a83;padding:0 0 24px}h1{font-size:2rem}h2{margin-top:0}.status{background:#fff1cb;padding:14px;border-radius:8px}
nav{display:flex;gap:12px;flex-wrap:wrap}nav a{background:#fff;padding:7px 12px;border-radius:5px}a{color:#00636d}section{margin:24px 0;background:#fff;padding:24px;border:1px solid var(--line);border-radius:12px}
.eyebrow{font-size:.85rem;text-transform:uppercase;letter-spacing:.06em;color:#516a7b}.spell-fields{display:grid;grid-template-columns:12rem 1fr;gap:4px 12px}.spell-fields dt{font-weight:bold}.spell-fields dd{margin:0}
details{margin-top:22px}summary{cursor:pointer;font-weight:bold}table{border-collapse:collapse;width:100%;table-layout:fixed;margin-top:16px}th,td{border:1px solid var(--line);padding:12px;text-align:left;vertical-align:top;white-space:pre-wrap;overflow-wrap:anywhere}th:first-child{width:17%}
@media(max-width:600px){body{padding:12px}section{padding:16px}.spell-fields{grid-template-columns:1fr}.spell-fields dd{margin-bottom:8px}h1{font-size:1.5rem}table{font-size:.8rem}}
''' + css + '''</style></head><body><header><p class="eyebrow">D&amp;D Tools · Frente de Magias</p><h1>Prévia integrada para aprovação</h1>
<p class="status">Três sublotes de tradução e três propostas de Notas dos Especialistas. Nada publicado. Os nomes e as notas aguardam sua aprovação.</p>
<p>O parecer independente conferiu as traduções originais. Esta versão acrescenta o contexto de Bell Curve Rolls à descrição publicada, renova os snapshots e registra a comparação por campo explicitamente. As novas notas não são uma aprovação em nome do revisor.</p>
<nav><a href="#spell-2007">Prender à Terra</a><a href="#spell-3523">Probabilidades Favoráveis</a><a href="#spell-3535">Choque Elétrico</a><a href="#example-notes">Notas: Assassino Luminoso</a></nav></header>''' + ''.join(sections) + '</body></html>'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--pilot', type=Path, required=True)
    parser.add_argument('--notes', type=Path, required=True)
    args = parser.parse_args()
    print(render(json.loads(args.pilot.read_text(encoding='utf8')), json.loads(args.notes.read_text(encoding='utf8'))))
