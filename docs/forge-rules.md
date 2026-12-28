# Forja: motor e equipamentos

Implementação consolidada no workspace canônico `dndtools` em 28/12/2026.
O histórico da implementação original em `dndtools-tools` foi preservado em
commits locais. Nenhuma publicação em produção faz parte dessa consolidação;
veja `workspace-continuity.md`.

## Arquivos e contrato

- `dndtools/dnd/tools/forge.py`: motor puro, sem ORM, rede ou persistência.
- `forge_equipment.py`: tabelas estruturadas de equipamentos, materiais e identidades.
- `dndtools/dnd/test_forge_rules.py`: exemplos publicados e regressões adversariais.
- `forge_data/`: aprimoramentos auditados por outro agente; contrato próprio em
  `forge-data-contract.md` e cobertura em `forge-data-audit.md`.
- A interface em `forge_views.py` foi desenvolvida por outro agente. A revisão
  independente deste autor está em `_artefatos-agentes/forja-a/ui-independent-review.json`.

`calculate_forge(config, abilities=None)` devolve `valid`, `errors`, `warnings`,
`prices`, `statistics`, `components`, `requirements`, `sources` e `formulas`.
Valores monetários são strings decimais, sem arredondamento oculto em po.
Qualquer erro deixa `prices=None`; estatísticas parciais não aprovam uma construção.
O retorno não expõe referências mutáveis aos dados compartilhados.

Seleções: `equipment_id`, `size`, `material`, `masterwork`, `enhancement`,
`abilities`, `quantity`, `composite_strength`, `nonhumanoid`, `craft_template`.
`secondary` separa as extremidades de armas duplas. `shield_weapon` e
`armor_spikes` representam armas acopladas, com seleções próprias. `existing`
contém o estado anterior para melhoria, sem trocar a base física.
`strength_mod`, `dex_mod`, `base_attack_bonus` e `attack_mode` são opcionais.
O modo de ataque pode ser `melee` ou `ranged`; o padrão segue a empunhadura da base.

`compatible_abilities` usa as mesmas restrições objetivas do cálculo e distingue
incompatível de conferência manual. `component='secondary'` seleciona a cabeça
secundária no filtro. `compatible_materials` reutiliza as condições do motor.
`catalog_configuration` resolve identidades demonstradas, sem busca aproximada.

## Cobertura dos dados de equipamento

São 109 bases e componentes: 86 armas/munições/componentes, 13 armaduras,
8 escudos e 2 acessórios. A tabela básica do PHB está completa, inclusive
quantidades de munição e extremidades duplas. Os números incluem variantes
físicas necessárias ao cálculo; não representam 109 registros distintos do site.

Há sete opções de material: comum, adamante, ferro frio, madeira negra, couro
de dragão, mitral e prata alquímica. Githcraft é uma tradição separada, com
requisitos e afinidade específica; Thistledown Padded e Mithral Heavy Shield
são construções específicas, sem duplicar a obra-prima já incluída.

O inventário público contém 89 MUN. Há 72 configurações diretas, Mitral314
como seleção de material que ainda exige equipamento, e 16 entradas sem
conversão automática. Destas, seis são de fontes3.0; quatro são ataques naturais
ou arma psíquica; Mace2115 não distingue maça leve/pesada; cinco são equipamentos
que não pertencem à Forja. Nenhum registro do catálogo foi alterado.

As nove bases suplementares demonstradas no catálogo e nas fontes3.5 são
Drow Scorpion Chain, Foot Spike, Grasping Pole, Ice Axe, Khopesh, Lasso, Maul,
Pincer Staff e Scourge. A exceção de dano Grande2d6 do Pincer Staff é preservada.
O preço do Dart segue PHB116 (5pp), não o1po inconsistente do cadastro.

Os seis registros3.0 são Alchemist's Arrow93, Chakram2084, Claw Bracer2086,
Double Scimitar2129, Tiger Claw2141 e Whip Dagger2148. Pesquisa adicional local
localizou Valenar Double Scimitar em ECS119–120 e Whip Dagger no Dragon
Compendium126. São fontes/versões distintas, registradas como possíveis caminhos
de ampliação; não foram usadas para trocar silenciosamente as identidades3.0.
As capturas e pesquisas estão em `legacy-reprint-search*.json`, `ecs-pdf*.png`
e `dragon-compendium-pdf*.png` no diretório de evidências do motor.

## Regras e decisões conferidas

- Revisão independente de coordenação: o mínimo normal do criador inclui o
  requisito de NC/NM 5 do talento de criação. Para bônus +1 não apresentar apenas
  3×1 como mínimo completo. O NC nominal da propriedade permanece separado.

- Bônus real mínimo+1 para propriedades; real máximo+5 e equivalente máximo+10.
  Preços acima do limite não épico de200.000po da parcela mágica são recusados.
  Propriedades de preço fixo somam seu valor; não recebem multiplicador genérico1,5.
- Armas usam equivalente²×2.000po; armaduras/escudos equivalente²×1.000po.
  Cada extremidade dupla tem encantamento próprio. Obra-prima dupla custa600po.
- Munição usa a quantidade solicitada, com preço mágico de referência por50 e
  obra-prima6po/unidade. O resultado não soma bônus do lançador e da munição.
- Base mundana é comprada integralmente. Criação mágica usa metade da parcela
  mágica em po, XP=parcela/25 arredondado para baixo e dias=parcela/1.000
  arredondados para cima, mínimo1 por componente mágico. Tempo de fabricar a
  base mundana via Ofícios não é confundido com esse prazo.
- Melhoria conserva base, material, obra-prima e propriedades anteriores,
  cobrando diferença mágica. Uma propriedade explicitamente incluída na nova
  pode ser substituída: Flamejante→Explosão Flamejante. Não autoriza trocas
  arbitrárias ou remoção de propriedades de outra cabeça.
- Sinergias MIC somam custos dos requisitos, mas substituem os efeitos que o
  texto manda substituir; não duplicam bônus ou dados de dano.
- Ferro frio usa a orientação separada da FAQ30/06/2008, pp.62–63:2000po
  integrais por operação de encantamento, sem XP/dias nessa taxa. A exceção
  Magebane limita-se à propriedade acrescentada; não elimina taxa de melhorar
  o bônus real simultaneamente. A FAQ é identificada como FAQ, não como errata.
- Mitral inclui obra-prima; redução de peso, falha arcana, penalidade e categoria
  de movimento são separadas de proficiência. O escudo específico DMG221 pesa
  5lb; o cálculo genérico de um escudo pesado de aço com mitral pesa7,5lb.
- Escudo ofensivo tem encantamento separado da defesa. Não recebe bônus de
  ataque pela obra-prima defensiva. Cravos de armadura constituem outra arma.
- Arcos compostos cobram a graduação de Força e limitam seu bônus de dano;
  Força insuficiente impõe-2. Ataques arremessados usam Destreza no ataque e
  Força simples no dano; lança em duas mãos usa1,5Força apenas em corpo a corpo.
- Throwing concede modo arremessável sem converter a arma em lançador de
  projéteis; Distance pode então dobrar o incremento para20pés. A compatibilidade
  de arcos/bestas e das propriedades projectile-only permanece distinta.
- CL nominal de uma propriedade mágica não é promovido a requisito do criador.
  Requisitos explícitos são preservados. A exigência de manifestador XPH161
  permanece separada, inclusive quando uma propriedade MIC pede ML explícito.
  FKs de magias/talentos são inventário; alternativas/conjunções do texto
  fonte não são convertidas em uma lista obrigatória enganosa.
- Efeitos incondicionais conferidos ajustam estatísticas: Keen/Impact, Speed,
  Collision, Distance/Throwing, Nimbleness, Twilight, resistências e Quickness.
  Energia/dados condicionais permanecem separados do dano físico, com condição
  e comportamento em crítico. A ferramenta não simula todas as ações da ficha.

## Fontes e inspeção

PHB Premium:114,116–117,123–124,126; DMG Premium:214–217,221–223,283–286.
Foram consultadas tabelas locais d20srd e reabertas páginas correspondentes dos
PDFs. Suplementos: Complete Warrior153–154; Races of the Wild164–165,168;
Races of Eberron170–172; Book of Exalted Deeds34–35; Frostburn75–76;
Sandstorm96–97; Underdark64–65; DMGII274–276. Caminhos e hashes estão em
`_artefatos-agentes/forja-a/supplement-sources.json`; imagens com prefixo
`wild-printed` corrigem o offset do primeiro render exploratório.

Nomes portugueses publicados são reutilizados com ID de origem. Nomes de
apresentação sem registro correspondente não pretendem ser uma tradução
oficial integral dos livros. A FAQ usada está identificada no objeto de fonte:
https://www.d20pfsrd.com/wp-content/uploads/sites/12/2017/01/Main35FAQv06302008.pdf

## Limites explícitos

Armas fora dos tamanhos Pequeno/Médio/Grande mostram dano, mas não recebem
preço/peso extrapolado sem regra de fonte. Armaduras usam a tabela completa
humanoide/não humanoide do PHB123. Cabeças com materiais de peso reduzido
misturados não recebem uma divisão de peso inventada. A aprovação de requisitos
pessoais do criador/usuário não é inferida de uma configuração estrutural válida.

Penalidades de combater com duas armas, Força da mão inábil, proficiências,
alvos vulneráveis e contexto de combate não são automaticamente presumidos.
A arma pode exibir sua condição especial sem transformá-la num bônus universal.
Nenhuma proposta de armas3.0, preço épico ou construção sem base verificada
recebe preço apresentado como válido.

## Validação local

71 testes do motor passaram. Foram reexecutados os24 testes de interface de B
com quatro probes independentes, sem ORM. Os testes do dataset incluem
integração própria mantida por C; seu recibo não é substituído por esta autoria.
Os testes do motor cobrem exemplos publicados, custos, melhorias, falsos
positivos, propriedades incompatíveis, tamanhos, isolamento de dados, modos de
ataque, componentes separados e os efeitos estruturados mais recentes.

A conferência visual de navegador e a compilação das mensagens PT pertencem
à frente de interface/coordenação. Este relatório não as declara concluídas,
nem confunde teste local com CI, merge ou implantação.
