# Artes complementares e revisão de equipamentos

O usuário confirmou a geração das imagens faltantes e a conclusão dos cadastros
e traduções, seguindo o padrão do Livro do Jogador e do MIC. As fontes e os
registros existentes devem ser conferidos antes de criar ou traduzir novamente.
As imagens são salvas individualmente; não há nova entrega em ZIP.

## Identidade e exibição

O campo `image` guarda a ilustração complementar. `image_original` e sua
proveniência continuam reservados aos desenhos extraídos de fontes impressas.
`image_provenance` e `image_credit` identificam a origem e o crédito da arte
complementar. Esses campos não alteram os digests de regras, traduções ou notas.

A página mostra o crédito e identifica explicitamente as ilustrações geradas
por IA. Mantém o desenho original disponível quando ambos existem. As duas
figuras usam o mesmo limite de largura/altura e respeitam as dimensões naturais;
não se ampliam pixels para simular detalhe. As artes não alteram regras,
estatísticas, pré-requisitos ou perfis de equipamentos da Forja.

## Publicação

`import_item_complementary_art` valida identidade, estado integral esperado,
SHA-256 do PNG e do prompt registrado, dimensões, crédito e revisão. Dry-run não
grava. Commit exige um recibo novo, bloqueia os registros, recusa substituições
e preserva as imagens originais e todos os outros campos. Falhas revertem o banco
e removem somente os arquivos recém-criados pela operação.

`scripts/publish_item_complementary_art.py` transporta somente os dados e PNGs
para esse comando pelo mesmo processo usado nas artes originais. Exige pacote
exato e backup verificado para gravar. O comando precisa estar no commit revisado,
com CI aprovado, integrado no master e implantado pelo workflow oficial antes
da importação em produção.

## Evidências da rodada

Em `output/curadoria-equipamentos-complementos-20261230/` há o inventário inicial
dos livros de referência, as artes individuais, seus prompts públicos e fontes.
O inventário contém 134 itens PHB, 127 DMG e 931 MIC. Todos têm alguma tradução
publicada; isso não comprova integralidade ou fidelidade às regras da fonte.

Os nove PHB sem arte incluem seis registros novos e três antigos. Oito receberam
ilustrações complementares em nanquim, todas com 1254 × 1254 pixels nativos.
A geração da sai foi bloqueada automaticamente; uma ilustração original
explicitamente identificada foi localizada em Oriental Adventures, p.73/PDF75.
O recorte final é `sai-original-oa-v3.png`; as tentativas anteriores permanecem
como evidência de revisão. Sua fonte real deve aparecer no crédito e as regras
continuam sendo as do PHB3.5.

Os testes locais conferem importação, rollback, preservação dos arquivos existentes,
digests de regras/tradução e exibição dos créditos em inglês e PT-BR. A publicação
e a conferência pública serão registradas com seus recibos finais na continuidade.
