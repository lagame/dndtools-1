"""Reusable rules for dose scaling, capsule delivery and masterwork instruments."""
import json
from build_warrior_adventurer_equipment import OUT
from complete_equipment_source import joined
from build_dmg_catalog_package import canonical_english
from warrior_adventurer_source_review import reviewed


def build():
    refs=json.loads((OUT/'referencias-producao-iniciais.json').read_text(encoding='utf-8'))
    sections=reviewed();entries=[]
    def text(book,lang,start,end):
        rows=json.loads((OUT/f'{book}-{lang}-linhas.json').read_text(encoding='utf-8'))
        return joined(rows[start:end],{'full-round','spell-like','mind-affecting','one-handed','two-handed','half-elf'})
    rules=[
      ('doses','Alchemical doses and creature size','Doses alquímicas e tamanho das criaturas',118,119,
       text('adventurer','en',147,155),text('adventurer','pt',159,168)),
      ('oral','Alchemical capsules and delivery devices','Cápsulas alquímicas e instrumentos de armazenagem',119,121,
       text('adventurer','en',306,328),text('adventurer','pt',330,354)),
      ('weapon_capsules','Alchemical weapon capsules and retainers','Cápsulas alquímicas para armas e porta-cápsulas',121,122,
       text('adventurer','en',421,428)+'\n\n'+sections['adventurer_weapon_retainer','en']['text'],
       text('adventurer','pt',438,444)+'\n\n'+sections['adventurer_weapon_retainer','pt']['text']),
      ('music','Masterwork instruments and bardic music','Instrumentos obras-primas e música de bardo',124,127,
       text('adventurer','en',574,591),text('adventurer','pt',589,605)),
    ]
    for key,name,pt_name,first,last,en,pt in rules:
        en=en.replace('alehcmical','alchemical')
        pt=pt.replace('Fort a-Cápsulas para Arma','Porta-Cápsulas para Arma')
        if key=='oral':
            en+='\n\nAlchemical capsules, including weapon capsules, cannot be used effectively as melee or ranged attacks.'
            pt+='\n\nAs cápsulas alquímicas, incluindo as destinadas a armas, não podem ser usadas com eficácia como ataques corpo a corpo ou à distância.'
        if key=='music':
            before='quando tocado por um personagem com a habilidade música de bardo'
            assert before in pt
            pt=pt.replace(before,'quando uma versão obra-prima for tocada por um personagem com a habilidade música de bardo')
        slug={'doses':'alchemical-doses-and-creature-size','oral':'alchemical-capsules-and-delivery-devices',
              'weapon_capsules':'alchemical-weapon-capsules-and-retainers','music':'masterwork-instruments-and-bardic-music'}[key]
        entries.append(dict(key=key,resource='Rule',expected_slug=slug,
            en=dict(name=name,rulebook=54,page_from=first,page_to=last,section='',subsection='',body=canonical_english(en)),
            pt_br=dict(name=pt_name,body=pt),source_reference=f'Complete Adventurer pp.{first}–{last}; supplied English and Portuguese PDFs.'))
    for key,resource,name,pt_name,slug,reference in [
       ('material','ItemProperty','Special material','Material especial','special-material','Complete Warrior pp.136–137'),
       ('scroll','ItemActivationType','Spell completion','Conclusão de magia','spell-completion','Dungeon Master’s Guide pp.213,238'),
       ('wand','ItemActivationType','Spell trigger','Gatilho de magia','spell-trigger','Dungeon Master’s Guide pp.213,245')]:
        entries.append(dict(key=key,resource=resource,expected_slug=slug,en=dict(name=name),pt_br=dict(name=pt_name),source_reference=reference))
    expected=dict(Rule=[],ItemProperty=sorted(refs['properties'],key=lambda x:x['id']),ItemActivationType=sorted(refs['activations'],key=lambda x:x['id']))
    # Read-only initial inventory contains no rules for either source book.
    assert not refs['rules']
    packet=dict(schema='dndtools.equipment-support.v1',book_scope=[dict(id=b['id'],slug=b['slug']) for b in refs['books']],
        entries=entries,expected_existing=expected,
        review=dict(decision='approved',mode='owner-authorized source curation',evidence='Full EN/PT source paragraphs reviewed. Masterwork requirement restored from English; delivery restrictions retained.'))
    path=OUT/'suportes-revisados.json';path.write_text(json.dumps(packet,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Prepared',len(entries),'source-reviewed support records')


if __name__=='__main__':build()
