"""Build creation expressions while retaining unresolved source terminology."""
import json
from pathlib import Path
import re
import unicodedata


def normalized(value):
    return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',value).replace('’',"'").replace('*','').replace('/ ','/')).strip().casefold()


ALIASES={
 'craft arms and armor':'Craft Magic Arms and Armor','create wondrous item':'Craft Wondrous Item',
 'mass inflict light wounds':'Inflict Light Wounds, Mass','mass cure light wounds':'Cure Light Wounds, Mass',
 'lesser geas':'Geas, Lesser','greater dispel magic':'Dispel Magic, Greater',
 'greater magic weapon':'Magic Weapon, Greater','greater magic fang':'Magic Fang, Greater',
 'greater restoration':'Restoration, Greater','greater whirlwind':'Whirlwind, Greater',
 'low-light vision':'Low-Light Vision','familiar pocket':'Familiar Pocket',
}


def group(op, children):
    assert children
    return dict(op=op,children=children) if len(children)>1 else children[0]


def condition(en, pt):return dict(kind='condition',en=en,pt_br=pt)


class Requirements:
    def __init__(self,refs):
        self.refs=refs;self.unresolved=[]

    def reference(self,kind,name,book):
        key=normalized(name);key=normalized(ALIASES.get(key,name))
        rows=[r for r in self.refs['feats' if kind=='feat' else 'spells'] if normalized(r['name'])==key]
        preferred=[r for r in rows if r['rulebook_id']==book] or [r for r in rows if r['rulebook_id']==6]
        if not preferred:
            # A later supplement's similarly named spell is not proof of an older
            # edition's rules. Preserve the source citation without a guessed link.
            self.unresolved.append(dict(kind=kind,name=name,book=book,candidates=rows))
            return dict(kind=kind,original_name=name)
        assert len(preferred)==1,(kind,name,preferred)
        target=preferred[0];leaf=dict(kind=kind,original_name=target['name'])
        if target['page']:
            leaf.update(target_id=target['id'],reference=dict(rulebook_id=target['rulebook_id'],page=target['page']))
        else:self.unresolved.append(dict(kind=kind,name=name,book=book,catalog_id=target['id'],reason='Catalog has no confirmed printed page'))
        return leaf

    def make(self,base,meta,sources,variant=None):
        key=base['key']
        book=base.get('rulebook_id')
        if book is None:book={'arcane':55,'divine':56}[base['book']]
        feats=[];spells=[];extras=[];children=[]
        if base['kind'] in ('potion_form','scroll_form'):
            for name in [('Brew Potion' if base['kind']=='potion_form' else 'Scribe Scroll'),'Craft Wondrous Item']:
                children.append(self.reference('feat',name,book))
            children.append(condition('Chosen spell, caster level and any component costs follow the original potion or scroll rules.',
                                      'A magia escolhida, o nível de conjurador e os custos de componentes seguem as regras originais de poções ou pergaminhos.'))
        elif key=='arcane_book_trapped':
            children.append(condition('Prerequisites and price depend on the selected spell trap; follow the DMG trap construction rules. No universal feat or fixed recipe is specified.',
                                      'Os pré-requisitos e o preço dependem da armadilha mágica escolhida; siga as regras de construção de armadilhas do Livro do Mestre. Não há um talento universal ou uma receita fixa especificados.'))
        elif key=='arcane_starmetal':return None,[],[],None
        else:
            req=' '.join(meta['requirements'].split())
            for token in req.split(', '):
                if key=='divine_incarnation' and token in ('greater incarnation','incarnation','lesser incarnation'):
                    pt={'greater incarnation':'encarnação maior','incarnation':'encarnação','lesser incarnation':'encarnação menor'}[token]
                    children.append(condition("Printed spell prerequisite: '"+token+"'. Its definition is not confirmed in the supplied sources; a DM ruling is required.",
                                              "Pré-requisito de magia impresso: '"+pt+"'. Sua definição não foi confirmada nas fontes fornecidas; é necessária uma decisão do Mestre."))
                    self.unresolved.append(dict(kind='spell',name=token,book=book,reason='Undefined source spell name retained as an explicit bilingual condition'))
                    continue
                if token.startswith(('creator','character must')):
                    if 'worship' in token:
                        pt='O criador deve venerar '+token.split('worship ')[1]+'.'
                    elif 'must be evil' in token:pt='O criador deve ser mau.'
                    elif 'must be lawful' in token:pt='O criador deve ser Leal.'
                    elif 'must be a bard' in token:pt='O criador deve ser um bardo.'
                    elif '10 ranks in Spellcraft' in token:pt='O criador deve possuir 10 graduações em Identificar Magia.'
                    elif '4 ranks in Craft (alchemy)' in token:pt='O criador deve possuir 4 graduações em Ofícios (alquimia).'
                    elif 'three times' in token:
                        bonus=variant['bonus']
                        token=f'The creator must have caster level at least {3*bonus} (three times this variant’s +{bonus} bonus).'
                        pt=f'O criador deve possuir nível de conjurador de pelo menos {3*bonus} (três vezes o bônus de +{bonus} desta variante).'
                    elif 'eldritch blast or cast chaos hammer' in token:
                        children.append(group('any',[condition('The creator can invoke eldritch blast.','O criador é capaz de invocar uma rajada mística.'),self.reference('spell','Chaos Hammer',book)]))
                        continue
                    else:raise ValueError(('Unreviewed creation condition',key,token))
                    children.append(condition(token,pt));extras.append((token,pt));continue
                if token=='limited wish or miracle':
                    children.append(group('any',[self.reference('spell',n,book) for n in ['Limited Wish','Miracle']]))
                    extras.append(('limited wish or miracle','desejo restrito ou milagre'));continue
                if token.startswith('protection from chaos/evil/good/'):
                    children.append(condition(token,'proteção contra o caos/mal/bem/ordem (alternância reproduzida como impressa na fonte)'))
                    extras.append((token,'proteção contra o caos/mal/bem/ordem'));continue
                if token.startswith('Energy Substitution for the appropriate'):
                    children.append(self.reference('feat','Energy Substitution',book))
                    pt=variant['energy_pt'];en=variant['energy_en']
                    children.append(condition('Energy Substitution must be selected for '+en+'.','Substituir Energia deve estar selecionado para '+pt+'.'))
                    continue
                kind='feat' if token.startswith(('Craft ','Create ','Forge ','Scribe ','Sanctify ','Empower ','Spell Focus','Chain Spell','Cooperative Spell','Sculpt Spell','Maximize Spell')) else 'spell'
                children.append(self.reference(kind,token,book))
        def mandatory(node):
            if node.get('op')=='all':
                for child in node['children']:yield from mandatory(child)
            elif 'kind' in node:yield node
        root=group('all',children)
        for leaf in mandatory(root):
            if leaf.get('target_id'):
                if leaf['kind']=='feat':
                    if leaf['original_name'].startswith(('Craft ','Brew ','Scribe ','Forge ','Sanctify ')):
                        feats.append(str(leaf['target_id']))
                elif leaf['kind']=='spell':spells.append(str(leaf['target_id']))
        extra=('; '.join(e[0] for e in extras),'; '.join(e[1] for e in extras)) if extras else None
        return root,feats,spells,extra
