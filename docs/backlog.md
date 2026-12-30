# Backlog do D&D Tools

## Ferramentas de jogo

Ideia trazida pela comunidade em 27/12/2026: calculadora de atributos, criação de
pergaminhos e itens mágicos e forja de armas e armaduras. Plano em
[plano-ferramentas.md](plano-ferramentas.md).

## Notas dos Especialistas

Ideia registrada em 22/12/2026 para desenvolvimento futuro, sem data definida.

Quem consulta uma regra, magia, criatura, item ou outro registro do catálogo poderá
ler comentários de especialistas sobre aquele recurso na própria página.

### Exibição

- Mostrar a seção **Notas dos Especialistas** somente quando houver pelo menos
  uma nota publicada para o registro. Sem notas, ocultar também o título e
  liberar o espaço. A mesma regra vale quando a última nota sair de publicação.
- No desktop, usar como referência a página **Arco Longo**. A área indicada fica
  à direita dos dados e da descrição, abaixo das ações de edição e acima de
  **Discutir este registro**. A moldura vermelha da referência apenas indica a posição.
- Em telas estreitas, sugerimos colocar as notas depois da descrição e antes da discussão.

### Conteúdo

Uma nota pode trazer texto, links, imagens ou vídeo. Pode explicar a intenção
dos autores, apresentar uma curiosidade ou documentar uma correção. Identificar
quem assina a nota e citar a fonte quando houver. Distinguir declarações
documentadas dos autores de interpretações dos especialistas.

Para correções, mostrar o que mudou e por quê. Indicar se veio de errata
oficial ou de revisão independente e se já foi aplicada ao cadastro.

### Exemplo para validar a proposta

O **Assassino Luminoso (ND 3)** ilustra duas notas para o mesmo registro.

- **Errata oficial aplicada.** As poções foram retiradas do equipamento conforme
  a errata do Player’s Handbook II, página 2, referente à página 117 do livro.
- **Revisão de Ronassic.** O livro imprime 1d6+1 para o arco curto obra-prima.
  O cadastro manteve 1d6, com crítico ×3. O bônus de obra-prima afeta apenas
  a jogada de ataque. A nota pode apontar para o complemento editorial de
  Ronassic, v1.0, nota 001, e para as [regras de armas](https://www.d20srd.org/srd/equipment/weapons.htm).

## Cobertura de equipamentos por livro — 29/12/2026

1. **Prioridade alta: informar cobertura no seletor de livros.** Na auditoria de
   produção, 25 dos 154 livros tinham algum registro de equipamento; o seletor
   oferecia todos. Benefício: explicar resultados vazios e distinguir livro/edição
   sem cadastro de filtro quebrado. Exibir nomes localizados, edição e quantidade
   aplicável à categoria. Preservar a visibilidade das lacunas do catálogo.
2. **Prioridade seguinte: curadoria dos livros ainda sem equipamentos.** Preparar
   inventário por fonte e página para um lote próprio; quantidade zero no banco
   não prova que a obra não contenha equipamentos. Exemplo confirmado: filtro do
   Player's Handbook 3.0 sem registros, enquanto o PHB 3.5 tem 134.

Evidências locais em `output/qa-filtro-equipamentos-20261229/ampliacao/`.


## Leitura das listas de equipamentos no celular — 30/12/2026

**Prioridade média: reduzir a altura das linhas com nomes repetidos de livro e
edição.** A tabela mantém rolagem interna e os filtros funcionam, mas as fontes
bilíngues extensas tornam a leitura vertical lenta em 390 px. Compactar a apresentação
sem abreviar os dados guardados nem perder acesso à fonte completa, preservando
ordenação, teclado, filtros e os cinco temas. Benefício: comparar e percorrer mais
equipamentos durante o jogo. Evidência: `output/curadoria-equipamentos-proxima-etapa-20261230/filtro-guerreiro-390.png`.
