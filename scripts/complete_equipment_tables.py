"""Manually checked equipment tables from the two supplied English editions.

These are source transcription, not price-generation formulas. Portuguese rows
translate the same primary values; edition differences are logged separately.
"""


def table(headers, rows):
    return '\n\n|'+'|'.join('_. '+h for h in headers)+'|\n'+'\n'.join(
        '|'+'|'.join(map(str,row))+'|' for row in rows)


TABLES = {
 'arcane_warlocks_scepter': (
     ['Extra damage','Charges'], [['+1d6','1'],['+2d6','2'],['+3d6','3'],['+4d6','5']],
     ['Dano adicional','Cargas'], [['+1d6','1'],['+2d6','2'],['+3d6','3'],['+4d6','5']],
     'The rod’s wielder can expend', 'O portador do bastão pode gastar'),
 'divine_last_breath': (
     ['Gem type','Value','Effect'], [
         ['Diamond dust','250 gp','Solid fog (as the spell, except that only living creatures are slowed)'],
         ['Emerald dust','500 gp','Cloudkill (as the spell, except that it hovers near caster; Fort partial DC 17)'],
         ['Sapphire dust','1,000 gp','Acid fog (as the spell, except that only living creatures are slowed)'],
         ['Ruby dust','2,000 gp','Incendiary cloud (as the spell, except that it hovers near caster; Reflex half DC 22)']],
     ['Tipo de gema','Valor','Efeito'], [
         ['Pó de diamante','250 PO','Névoa sólida (como a magia, mas apenas criaturas vivas têm seu deslocamento reduzido)'],
         ['Pó de esmeralda','500 PO','Névoa mortal (como a magia, mas paira junto ao portador; Fortitude CD 17, parcial)'],
         ['Pó de safira','1.000 PO','Névoa ácida (como a magia, mas apenas criaturas vivas têm seu deslocamento reduzido)'],
         ['Pó de rubi','2.000 PO','Nuvem incendiária (como a magia, mas paira junto ao portador; Reflexos CD 22 reduz à metade)']],
     'The bearer of the censer', 'O portador do incensário'),
 'divine_cornucopia': (
     ['d%','Fruit','Effect'], [
         ['01–15','Apple','Eater healed (as the heal spell)'],
         ['16–30','Grape cluster','If split into 12 portions, functions as a heroes’ feast spell for those that consume it'],
         ['31–45','Tangerine','Break enchantment on eater'],
         ['46–60','Strawberry','Spell resistance 24 for 12 minutes'],
         ['61–74','Cherry','Death ward for 12 minutes'],
         ['75–89','Peach','Divine power for 12 rounds'],
         ['90–100','Lemon','Neutralize poison on eater for 2 hours']],
     ['d%','Fruta','Efeito'], [
         ['01–15','Maçã','Cura completa em quem a consumir (como a magia)'],
         ['16–30','Cacho de uvas','Se dividido em 12 porções, funciona como banquete de heróis para quem as consumir'],
         ['31–45','Tangerina','Cancelar encantamento em quem a consumir'],
         ['46–60','Morango','Resistência à magia 24 por 12 minutos'],
         ['61–74','Cereja','Proteção contra a morte por 12 minutos'],
         ['75–89','Pêssego','Poder divino por 12 rodadas'],
         ['90–100','Limão','Neutralizar venenos em quem o consumir por 2 horas']],
     'To use this relic,','Para usar essa relíquia,'),
 'divine_many': (
     ['Round','Weapon qualities'], [
         ['1','+4 anarchic morningstar'],['2','+4 wounding battleaxe'],
         ['3','+4 unholy morningstar'],['4','+1 vorpal longsword'],
         ['5','+4 flaming burst morningstar'],['6','+4 vicious shortspear']],
     ['Rodada','Qualidades da arma'], [
         ['1','Maça-estrela anárquica +4'],['2','Machado de batalha do sangramento +4'],
         ['3','Maça-estrela profana +4'],['4','Espada longa vorpal +1'],
         ['5','Maça-estrela da explosão flamejante +4'],['6','Lança curta dissonante +4']],
     'After the sixth round,','Após a sexta rodada,'),
 'divine_reversal': (
     ['School','Color'], [
         ['Abjuration','Blue'],['Conjuration','Yellow'],['Divination','Indigo'],
         ['Enchantment','Green'],['Evocation','Red'],['Illusion','Violet'],
         ['Necromancy','Black'],['Transmutation','Orange']],
     ['Escola','Cor'], [
         ['Abjuração','Azul'],['Conjuração','Amarelo'],['Adivinhação','Índigo'],
         ['Encantamento','Verde'],['Evocação','Vermelho'],['Ilusão','Violeta'],
         ['Necromancia','Preto'],['Transmutação','Laranja']],
     'To use this relic,','Para usar essa relíquia,'),
}

SCROLL_RISKS = (
 ['d%','Effect'], [
     ['01–10','DC 20 Will save or go insane (as the insanity spell)'],
     ['11–30','DC 20 Will save or the scrolls bestow greater curse upon you'],
     ['31–60','DC 20 Will save to receive a geas/quest to perform for Wee Jas'],
     ['61–90','Take 1d6 negative levels as energy drain (DC 20 Fort save negates after 24 hours)'],
     ['91–100','DC 20 Fortitude save or become a ghost for a year and a day']],
 ['d%','Efeito'], [
     ['01–10','Vontade CD 20 ou enlouquecer (como a magia insanidade)'],
     ['11–30','Vontade CD 20 ou os pergaminhos lançam uma maldição maior sobre o leitor'],
     ['31–60','Vontade CD 20 para receber uma missão/tarefa a serviço de Wee Jas'],
     ['61–90','Sofrer 1d6 níveis negativos, como drenar energia (Fortitude CD 20 os anula após 24 horas)'],
     ['91–100','Fortitude CD 20 ou tornar-se um fantasma por um ano e um dia']])
SCROLL_BENEFITS = (
 ['Time','Benefit'], [
     ['1 hour','Renewal pact for yourself'],['2 hours','Renewal pact for another'],
     ['3 hours','Death pact for yourself'],['4 hours','Death pact for another'],
     ['6 hours','True resurrection (and the scrolls disappear)']],
 ['Tempo','Benefício'], [
     ['1 hora','Pacto da renovação para si'],['2 horas','Pacto da renovação para outra pessoa'],
     ['3 horas','Pacto da morte para si'],['4 horas','Pacto da morte para outra pessoa'],
     ['6 horas','Ressurreição verdadeira (e os pergaminhos desaparecem)']])


def integrate(key, language, text):
    offset=0 if language=='en' else 2
    if key in TABLES:
        data=TABLES[key];marker=data[4 if language=='en' else 5]
        assert text.count(marker)==1,(key,language,marker)
        text=text.replace(marker,table(*data[offset:offset+2])+'\n\n'+marker,1)
    if key=='divine_scrolls':
        marker='While the risks of reading' if language=='en' else 'Embora os riscos de ler'
        assert marker in text
        text=text.replace(marker,table(*SCROLL_RISKS[offset:offset+2])+'\n\n'+marker,1)
        marker='To use this relic,' if language=='en' else 'Para usar essa relíquia,'
        text=text.replace(marker,table(*SCROLL_BENEFITS[offset:offset+2])+'\n\n'+marker,1)
    return text
