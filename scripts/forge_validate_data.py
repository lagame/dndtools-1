"""Validate Forge coverage and mechanical data contracts (offline, read-only)."""
from __future__ import annotations
import argparse
import hashlib
import json
from decimal import Decimal
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'dndtools/dnd/tools/forge_data'

def validate(document,snapshot):
    errors=[];abilities=document.get('abilities',{})
    expected={str(i['id']) for i in snapshot['items'] if i['type']=='ENH'}
    originals={k for k,a in abilities.items() if k==str(a.get('catalog_id'))}
    if originals!=expected:errors.append('Catalogue coverage differs: missing/extra '+str((expected-originals,originals-expected)))
    if len(expected)!=document.get('catalog_coverage'):errors.append('Coverage count differs')
    for key,a in abilities.items():
        def fail(message):errors.append(key+': '+message)
        if key!=a.get('id'):fail('identity mismatch')
        if a.get('review_status') not in {'verified','dm_review','unverified'}:fail('invalid review state')
        if not a.get('category') or not set(a['category'])<={'weapon','armor','shield'}:fail('invalid categories')
        if type(a.get('bonus_equivalent')) is not int or not 0<=a['bonus_equivalent']<=10:fail('invalid equivalent')
        try:
            cost=Decimal(a['fixed_gp'])
            if not cost.is_finite() or cost<0:fail('invalid cost')
        except Exception:fail('invalid decimal price');cost=Decimal(0)
        if a.get('selectable') and cost==0 and a.get('bonus_equivalent')==0:fail('zero priced selectable property')
        if a.get('selectable') and a.get('price_mode')=='variant':fail('variant parent selectable')
        for field in ['requires_abilities','requires_any_abilities','synergy_replaces','synergy_replaces_any','excludes','included_abilities']:
            for ref in a.get(field,[]):
                if ref not in abilities:fail(field+' references unknown '+ref)
                if ref==key:fail(field+' references itself')
        if not a.get('sources'):fail('missing source')
        for source in a.get('sources',[]):
            if not source.get('page') or not source.get('pdf_sha256'):fail('unbound source')
            if source.get('edition')!='D&D 3.5':fail('version mix')
        if not a.get('creation_requirements',{}).get('text'):fail('missing crafting requirement')
        if a.get('review_status')=='verified' and a.get('manual_conditions'):fail('verified with unresolved manual conditions')
        if a.get('supplemental') and a.get('catalog_id') is not None:fail('invented catalogue identity')
        if not str(a.get('url','')).startswith(('/items/','https://www.d20srd.org/')):fail('unsupported public URL')
    def visit(key,path):
        if key in path:errors.append('Dependency cycle: '+' -> '.join(path+[key]));return
        for ref in abilities.get(key,{}).get('requires_abilities',[]):visit(ref,path+[key])
    for key in abilities:visit(key,[])
    return errors

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path);args=parser.parse_args()
    document=json.loads((DATA/'abilities.json').read_text(encoding='utf8'))
    snapshot=json.loads((DATA/'catalog_snapshot.json').read_text(encoding='utf8'))
    errors=validate(document,snapshot)
    report={'accepted':not errors,'validation_is_independent_editorial_review':False,
        'catalog_count':document['catalog_coverage'],'options':len(document['abilities']),
        'selectable':sum(a['selectable'] for a in document['abilities'].values()),
        'errors':errors,'abilities_sha256':hashlib.sha256((DATA/'abilities.json').read_bytes()).hexdigest()}
    if args.output:args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
    raise SystemExit(bool(errors))

if __name__=='__main__':main()
