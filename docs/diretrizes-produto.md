# Diretriz permanente de produto — D&D Tools

Decisão de Ronassic, 28/12/2026. Aplica-se à evolução de todo o produto.

## Propósito

Fazer o Tools do D&D Tools corresponder ao nome: uma plataforma de referência
mundial de D&D 3.5, construída pela comunidade, que transforma conteúdo confiável
e relações entre magias, talentos, classes, raças, itens, criaturas, livros e regras
em recursos úteis para jogar, preparar aventuras e tomar decisões.

## Responsabilidade de concepção

Cada funcionalidade deve ser concebida sob as perspectivas de especialista nas
regras, mestre experiente, jogador veterano, iniciante, UX e arquitetura. Investigar:
o objetivo real da pessoa; dificuldades durante o jogo; dados e cálculos que podem
ser preenchidos automaticamente; erros de interpretação evitáveis; outras relações
do catálogo; soluções úteis ainda não solicitadas; limitações das alternativas.

A equipe tem autonomia intelectual e técnica para pesquisar e implementar
oportunidades dentro da funcionalidade em desenvolvimento. Não deve esperar que
Ronassic identifique cada melhoria. Questões reais sem resposta vão para um registro
com investigação, evidências e alternativas; não interrompem o restante executável.

## Conhecimento como funcionalidade

- Da magia, descobrir formatos de itens compatíveis, pré-requisitos e alternativas.
- Do formato desejado, descobrir magias compatíveis e respectivas versões/fontes.
- Do orçamento, descobrir opções alcançáveis e distinguir compra, criação e XP.
- De um equipamento existente, simular melhorias e pagar somente o acréscimo.
- Comparar configurações, filtrar livros permitidos, detectar incompatibilidades,
  sugerir escolhas pertinentes, compartilhar e exportar resultados.
- Reaproveitar o contexto entre atributos, equipamentos, magias, talentos e futuras
  fichas; não exigir novamente informações que o sistema já conhece.

## Regras e confiança

Conferir fontes primárias disponíveis, SRD, erratas oficiais e suplementos
pertinentes. Considerar exceções e interações; manter separadas versões distintas
da mesma regra. Exibir fontes/páginas e memória de cálculo. Distinguir regra
oficial, estimativa de preço, interpretação e decisão do mestre. Não confundir
validação técnica com revisão de conteúdo. Não prometer garantia universal de
legalidade quando faltarem dados da personagem ou uma decisão da campanha.

Uma combinação inválida nunca apresenta valores ou sinalizações que induzam à
aprovação. Informação insuficiente deve produzir uma explicação específica e um
caminho para resolver a lacuna. Notas dos Especialistas servem às descobertas,
correções e contextualização úteis ao leitor; manutenção interna fica nos relatórios.
Créditos e fontes da comunidade devem ser preservados.

## Experiência e arquitetura

Ensinar durante o uso: caminho inicial simples, exemplos e ajuda contextual;
opções avançadas progressivas para veteranos; evidência consultável pelo mestre.
PT-BR e inglês completos, teclado, desktop e celular. Atualização dinâmica com
motor de regras único e testável; não duplicar fórmulas independentes no JavaScript.

Construir componentes reutilizáveis de seleção de fontes, validação, cálculo,
comparação e exportação. Uma descoberta no catálogo deve iniciar uma operação;
um resultado deve permitir explorar alternativas relacionadas.

## Critério de entrega

Não encerrar o escopo com documentação, plano, protótipo ou funcionalidade parcial
quando restarem etapas executáveis. Fontes existentes sem estrutura exigem trabalho
de curadoria. Manter cobertura explícita dos dados e regras, testes de exceções,
capturas e fluxos reais em ambas as línguas e tamanhos de tela. Limitações reais
devem ser descritas com precisão, sem mascarar pendências.

Preservar alterações de outras frentes, backups e histórico Git. Implantar somente
por commit integrado, CI e workflow oficial. O roadmap organiza o que ultrapassa
o escopo atual por benefício concreto, não por facilidade de implementação.
