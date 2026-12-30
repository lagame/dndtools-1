"""Explicit source corrections; every replacement has before/after evidence."""
import json
import re

from build_warrior_adventurer_equipment import OUT

CUTS = {
 ('warrior_thinaun','en'): 'This section covers a wide range',
 ('warrior_thinaun','pt'): 'Essa seção discute uma grande variedade',
 ('warrior_warmace','en'): 'Many so-called exotic weapons',
 ('warrior_blowgun','pt'): 'Muitas armas consideradas exóticas',
 ('adventurer_broadblade','en'): 'In addition to basic gear',
 ('adventurer_quickblade','pt'): 'Além do equipamento básico',
 ('adventurer_suregrip','en'): 'The life of an adventurer',
 ('adventurer_candle','pt'): 'A vida de um aventureiro',
 ('adventurer_tooth','en'): 'Six of the most popular types',
 ('adventurer_retainer','pt'): 'Os seis tipos de cápsulas',
 ('adventurer_swiftstride','en'): 'Just as a capsule retainer',
 ('adventurer_ironman','pt'): 'Da mesma forma que um porta-cápsulas',
 ('adventurer_quicksilver','en'): 'Some equipment is particularly',
 ('adventurer_quicksilver','pt'): 'Alguns equipamentos são especialmente',
 ('adventurer_saddle','en'): 'This section presents a variety',
 ('adventurer_balance','pt'): 'Essa seção apresenta uma grande variedade',
 ('adventurer_panpipes','en'): 'The magic items described in this section',
 ('adventurer_horn','pt'): 'Os itens mágicos descritos nessa seção',
 ('adventurer_filcher','pt'): 'As tabelas abaixo incluem pergaminhos',
}

# These are visible extraction splits and spelling corrections, not new rules.
TYPO = {
 'Ar mas':'Armas','Ar maduras':'Armaduras','Arma duras':'Armaduras',
 'Ma gicas':'Mágicas','Má gicas':'Mágicas','Mara vilhosos':'Maravilhosos',
 'transmu- tação':'transmutação','Criar hem Maravilhoso':'Criar Item Maravilhoso',
 'Criar Irem Maravilhoso':'Criar Item Maravilhoso','restes':'testes',
 'reste de':'teste de','Von –5':'Vont –5','es tio':'estão','lura ra':'lutara',
 'porra-cápsula':'porta-cápsula','porra-cápsulas':'porta-cápsulas',
 'triplo vazão':'triplo vazio','For exemplo':'Por exemplo',
 'vela do fogo':'vela do foco','unguento da água':'unguento da águia',
 '7.90 XP':'780 XP','NC 9”':'NC 9º','250 PQ':'250 PO','45 000 PO':'45.000 PO',
 '3 500 PO':'3.500 PO','instrumentos de conda':'instrumentos de corda',
 'circula mágico':'círculo mágico','10 t nível':'10 + nível',
 'mama capa ou túnica':'manto, capa ou túnica',
 'arre messadas':'arremessadas','conjura dor':'conjurador','Ar ma':'Arma',
 'usuá rio':'usuário','ma nobra':'manobra','ma\n\nnobra':'manobra',
 're curso':'recurso','es magamento':'esmagamento','seme lhante':'semelhante',
 'comple mentam':'complementam','zum bido':'zumbido','dif e':'dife',
 'dife rentes':'diferentes','em punhada':'empunhada','desar me':'desarme',
 'ha bilidade':'habilidade','impul sionam':'impulsionam','pro jétil':'projétil',
 'rece berá':'receberá','encanta mento':'encantamento','mo derada':'moderada',
 're sistência':'resistência','bastan te':'bastante','nenhu ma':'nenhuma',
 'ad jacente':'adjacente','mano bra':'manobra','comprimen to':'comprimento',
 'dis ponibilidade':'disponibilidade','co muns':'comuns','modifica dor':'modificador',
 'inocu lados':'inoculados','U as':'Uas','usuá rios':'usuários',
 'facil mente':'facilmente','devi do':'devido','aprimora mentos':'aprimoramentos',
 'perso nagem':'personagem','con cussão':'concussão','Transmutação (mo derada)':'Transmutação (moderada)',
}

FIXES = {
 ('warrior_anti_impact','pt'): [('NC 14º','NC 4º','EN p.133 gives caster level 4.'),('constrição e os desmoronamentos','constrição e as quedas','EN specifically includes falling damage, not just collapses.')],
 ('warrior_axeblock','pt'): [
  ('RD 5/concussão e perfurante','RD 5/concussão ou perfurante','EN uses OR for either bypass damage type.'),
  ('RD 5/cortante e perfurante','RD 5/cortante ou perfurante','EN uses OR for either bypass damage type.')],
 ('warrior_hammerblock','pt'): [('5/perfurante e cortante','5/perfurante ou cortante','EN allows either listed damage type to bypass the reduction.')],
 ('warrior_spearblock','pt'): [('5/concussão e cortante','5/concussão ou cortante','EN allows either listed damage type to bypass the reduction.')],
 ('warrior_oglien','pt'): [('Transmutação (moderada)','Transmutação e abjuração (moderada)','EN p.135 includes both schools.')],
 ('warrior_exit_wound','pt'): [
  ('Quando a munição ou arma perfurante atinge um objeto, ela é destruída.','Quando a munição ou arma perfurante atinge um objeto, ela para.','EN p.134 says it stops, not that it is destroyed.'),
  ('(mas não as armas corporais arremessadas, como espadas e machados)','', 'EN says any ranged weapon; the PT exclusion of thrown melee weapons is absent from the original.')],
 ('warrior_knockback','pt'): [('Somente as armas de disparo podem adquirir essa habilidade','Somente as armas de ataque à distância podem adquirir essa habilidade','EN permits ranged weapons; it does not add the PT projectile-only restriction.')],
 ('warrior_explosive','pt'): [('mas o usuário será afetado pelo dano adicional','embora o usuário possa ser afetado pelo dano adicional','EN says the wielder may be affected, not always. The blast is centered on the target, so actual distance matters.')],
 ('warrior_sacred','pt'): [('mesmo para algumas armas duplas','inclusive para armas duplas desses tipos','EN allows double weapons among the specified dagger, sword and axe families.')],
 ('warrior_silver','pt'): [('ficará assustada','ficará encolhida de medo','EN cower is the cowering condition, not frightened.'),
  ('plano abissal do Pandemônio','plano do Pandemônio','Pandemonium is a plane separate from the Abyss.'),
  ('emana das lâminas desembainhadas dessas armas quando são expostas ao vento','emana de uma arma de lâmina desse material sempre que ela é desembainhada onde haja pelo menos uma brisa leve','EN trigger is unsheathing in at least a light breeze, not merely later exposure of an already unsheathed weapon.')],
 ('warrior_susalian','pt'): [('enquanto a armadura estiver em boas condições','enquanto estiver vestindo a armadura','EN requires the armor to be worn; it adds no good-condition restriction.')],
 ('warrior_thinaun','pt'): [
  ('ou outra criatura seja eliminada por um golpe da arma','ou outra criatura morra enquanto estiver em contato com a arma','EN trapping/replacement depends on contact at death, not necessarily a killing blow.'),
  ('o conjurador empunhe o item em suas mãos','o conjurador tenha a arma em sua posse','EN requires possession, not wielding in hand.')],
 ('adventurer_barbed_dagger','pt'): [
  ('recebe +2 de bônus nas jogadas de dano realizadas torcendo essa arma na ferida','recebe +2 de bônus nas jogadas de dano de qualquer ataque furtivo bem-sucedido com essa arma, conforme ela se torce na ferida','EN p.115 restricts this damage bonus to successful sneak attacks.')],
 ('adventurer_broadblade','en'): [('+2 dodge bonus to AC','+1 dodge bonus to AC','Official Complete Adventurer errata 2005-08-02, p.117.')],
 ('adventurer_broadblade','pt'): [('+1 de bônus na CA','+1 de bônus de esquiva na CA','PT incorporates the erratum amount but omits the EN dodge bonus type.')],
 ('adventurer_tooth','pt'): [('inoculação por contato ou ferimento','inoculação por contato ou ingestão','EN p.120 specifies contact or ingested poison; it cannot deliver poison with a bite.')],
 ('adventurer_ironman','pt'): [('se já estiver com menos de 0 PV','se já estiver com 0 PV ou menos','EN p.121 includes exactly 0 hit points.')],
 ('adventurer_suregrip','pt'): [('+1 de bônus nos testes de Escalar','+1 de bônus alquímico nos testes de Escalar','Restore EN alchemical bonus type.')],
 ('adventurer_panpipes','pt'): [('recebe 11 de bônus','recebe +1 de bônus','EN p.127 gives +1, not eleven.')],
 ('adventurer_beastskin','pt'): [('impondo as mesmas penalidades de falha de magia arcana','aplicando a penalidade de armadura apropriada','EN p.127 specifies armor check penalty, not arcane spell failure.')],
 ('adventurer_deadly','pt'): [('Preço 12 de bônus','Preço +2 de bônus','EN p.127 gives +2 bonus, not twelve.')],
 ('adventurer_bowstaff','pt'): [('Preço 5.975 PO + 400 XP','Preço 10.975 PO; Custo 5.975 PO + 400 XP','EN p.129 distinguishes market price 10,975 gp from creation cost.')],
 ('adventurer_leopard','en'): [('Cost19,305','Cost 19,305','Separate the creation-cost label from its amount.')],
 ('adventurer_guerrilla','en'): [('Cost 16,302 gp','Cost 16,301 gp','Derived from 32,000 gp magic base /2 + 301 gp masterwork shortspear. Printed cost is one gp higher; not a listed official erratum.')],
 ('adventurer_guerrilla','pt'): [('Custo 16.302 PO','Custo 16.301 PO','Custo calculado: base mágica 32.000 PO /2 + lança curta obra-prima 301 PO. A fonte imprime uma PO a mais; não é errata oficial listada.')],
 ('adventurer_filcher','pt'): [('pesando não mais de 0,5 kg','pesando não mais de 1 onça (aproximadamente 28 g)','EN p.130 gives one ounce, not half a kilogram.')],
 ('adventurer_muse','pt'): [('um músico com pelo menos 10 graduações','um músico com pelo menos 15 graduações','EN p.134 requires 15 ranks to use the additional powers. Creation separately requires 10 ranks.')],
 ('adventurer_lies','pt'): [('Abjuração e transmutação (tênue)','Abjuração e ilusão (tênue)','EN p.134 names abjuration and illusion.')],
 ('adventurer_monocle','pt'): [('+5 de bônus nos testes de Avaliação','+5 de bônus de competência nos testes de Avaliação','EN p.134 specifies a competence bonus.')],
 ('adventurer_rulership','pt'): [('nos testes de Sentir Motivação e Observar para ver através de disfarces','em todos os testes de Sentir Motivação e nos testes de Observar para enxergar disfarces','EN restricts only the Spot bonus to seeing through disguises; Sense Motive is unrestricted.')],
 ('adventurer_shawl','pt'): [('encantamento (feitiço)','encantamento (feitiço/charm)','EN charm subschool, not all enchantment spells.')],
 ('warrior_dawn','en'): [('Moderate evocation, CL','Moderate evocation; CL','Separate the source aura and caster level punctuation.')],
 ('warrior_dawn','pt'): [('vulnerabilidade à luz','sensibilidade à luz','EN explicitly says light sensitivity.')],
 ('warrior_tortoise','pt'): [('encantada como arma ou como armadura','encantada como arma ou como escudo','EN distinguishes weapon and shield enhancements, paid for separately.')],
 ('warrior_buckler_axe','pt'): [('encantado como arma ou como armadura','encantado como arma ou como escudo','EN distinguishes weapon and shield enhancements, paid for separately.')],
}


def reviewed():
    result={}
    for row in json.loads((OUT/'secoes-extraidas.json').read_text(encoding='utf-8')):
        key=(row['key'],row['language']);text=row['text'];changes=[]
        marker=CUTS.get(key)
        if marker:
            assert marker in text,key
            text=text[:text.index(marker)].strip()
        if row['language']=='pt':
            for before,after in TYPO.items():
                if before in text:
                    text=text.replace(before,after)
                    changes.append(dict(before=before,after=after,reason='Portuguese extraction/spelling, checked against the source context.',editorial_only=True))
        for before,after,reason in FIXES.get(key,[]):
            pattern=r'\s+'.join(map(re.escape,before.split()))
            assert re.search(pattern,text),(key,before)
            text=re.sub(pattern,lambda _:after,text)
            changes.append(dict(before=before,after=after,reason=reason))
        # Keep compact paragraphs around illustrations; never remove source text.
        text=re.sub(r'(?<![.!?:;])\n\n(?=[a-záàâãéêíóôõúç])',' ',text)
        result[key]=dict(row,text=text.strip(),corrections=changes)
    (OUT/'secoes-revisadas.json').write_text(json.dumps(list(result.values()),ensure_ascii=False,indent=2),encoding='utf-8')
    return result


if __name__=='__main__':
    values=reviewed()
    print('Reviewed',len(values),'sections;',sum(len(r['corrections']) for r in values.values()),'explicit adjustments')
