# Equipamento, ilustração e português — 28/12/2026

Relato: escolher adaga ou espada bastarda mantinha a espada longa; havia avisos
e nomes de temas em inglês. A correção foi feita no workspace canônico.

## Comportamento corrigido

- O modo automático acompanha o equipamento. Trocar o equipamento retoma esse
  modo mesmo depois de escolher uma ilustração manualmente.
- As três artes existentes atendem à espada longa, ao escudo pesado de aço e ao
  peitoral como representações artísticas; não certificam dimensões ou regras.
- Sem arte correspondente, a imagem anterior fica oculta, há explicação no
  idioma escolhido e a exportação de mídia fica desabilitada. Cálculo e
  salvamento continuam disponíveis. Não representar outras armas por espada.
- A escolha explícita de ilustração independente continua disponível, com aviso.
- `visual.follow_equipment` é um booleano opcional na definição privada. Novas
  definições conservam o modo automático ao reabrir. As antigas conservam sua
  ilustração explícita. Não houve migração nem reescrita dos registros.

Traduções: avisos, graus de arte, temas, talento de criação, fórmulas e
**Luz e iluminação**, distinta da categoria **Leve**. Títulos bibliográficos
das edições consultadas podem permanecer no idioma original.

## Proporções: referência e pendência

Os dois rascunhos gerados na conversa partiram de descrições genéricas:
**não foram baseados em livro e não foram integrados**. O pedido posterior de
ajuste da adaga foi recusado pelo serviço de imagens. Não houve substituição de
fornecedor nem edição alternativa para contornar a recusa.

Depois da observação do usuário, foi examinada a página impressa **120** do
**Player's Handbook v.3.5, Premium Edition** (página **121 do PDF local**), que
mostra adaga, espada curta, espada longa e espada bastarda lado a lado. É uma
referência visual comparativa, sem cotas oficiais em centímetros. Não tratar
todas essas armas como tendo o mesmo tamanho na prévia.

**Adaga e espada bastarda ainda precisam de artes com proporções conferidas.**
O aviso de ausência corrige a apresentação enganosa, mas não conclui essas artes.
Também não atribuir as três ilustrações existentes à prancha do livro.

Evidência privada: `_artefatos-agentes/forge-visual-equipment/source-review.json`
registra o caminho, SHA-256, página e não integração dos rascunhos. A referência
extraída permanece nessa pasta local, fora dos arquivos públicos.

## Validação local

- 73 testes Django de apresentação, estado visual e associações: aprovados.
- 62 asserções PHP e dois testes de contrato com 144 viagens PHP → Django:
  aprovados, preservando definições antigas.
- Navegador EN/PT-BR, 390/1440 px: efeitos alteram os pixels, seleção acompanha
  equipamento, itens sem arte não recebem espada e os cálculos continuam ativos.
- Regressão visual em quatro temas; salvamento e reabertura reais no My D&D
  preservam `visual_follow_equipment=yes`, revisão e conteúdo privado.
- O laboratório phpBB precisou de `php bin/phpbbcli.php cache:purge` para usar o
  novo campo do template. Executado somente no contêiner local.

Logs e capturas: `_artefatos-agentes/forge-visual-equipment/`. O CI recebeu
`scripts/browser_forge_equipment.py`; CI remoto e produção não foram executados.
