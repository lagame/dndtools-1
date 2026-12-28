# Trabalho neste repositório

- O workspace canônico é `C:\Users\Cris\source\repos\dndtools`. Trabalhe
  neste caminho e mantenha a continuidade em `docs/workspace-continuity.md`.
  Não crie clones, worktrees ou cópias de projeto sem pedido explícito.
  Use branches e commits no workspace atual; antes de trocar de branch,
  preserve alterações locais e confira se outra frente está usando o checkout.
  Backups são arquivos de recuperação, não outro ambiente de desenvolvimento.
- Preserve alterações de outras frentes. Antes de trocar branches, integrar ou
  limpar Git, confira status, worktrees, refs e stashes. Um bundle não inclui os
  arquivos de trabalho ainda não commitados; preserve-os separadamente.
- Código de produção deve vir de commit revisado, CI aprovado e integração no
  `master`, pelo workflow oficial `deploy-vps.yml`. Não usar scripts temporários
  de SCP, `docker compose cp` ou alteração direta de contêiner como alternativa.
- Se a verificação de código publicado detectar divergência, preserve e
  reconcilie o conteúdo. Não limpar, esconder em stash ou sobrescrever os
  arquivos apenas para conseguir fazer o deploy. Leia
  `docs/deployment-integrity.md`.
- Em publicação editorial, confira o pacote final exato, suas fontes e os
  registros atuais. Mudanças posteriores invalidam o parecer anterior. Validar
  todo o conteúdo público, não só título ou prefixo; ler
  `docs/item-publication-verification.md` para os itens.
- Limites técnicos não justificam abreviar ou perder conteúdo aprovado. Corrija
  modelo, formulário e migração quando necessário e teste preservação dos dados.
- Diferencie texto, HTML derivado, tradução publicada e pré-requisitos
  estruturados. Mudanças de apresentação devem preservar dados e relações usados
  pelas ferramentas de jogo (`docs/plano-ferramentas.md`).
- Não reative a automação diária de traduções sem pedido explícito do usuário.

## Diretriz permanente de produto

- Leia `docs/diretrizes-produto.md` ao conceber ou ampliar funcionalidades. O D&D
  Tools deve transformar seu catálogo e as relações entre registros em ferramentas
  úteis durante o jogo, para iniciantes, veteranos e mestres, em PT-BR e inglês.
- Assuma iniciativa de produto: pesquise necessidades e regras, antecipe dúvidas,
  automatize dados que o catálogo conhece, proponha e implemente melhorias
  pertinentes. Registre outras oportunidades em roadmap priorizado por benefício.
- Ofereça caminhos de ida e volta: catálogo → ferramenta → alternativas relacionadas,
  orçamento, comparação, livros permitidos, compartilhamento e memória de cálculo.
- Investigue livros locais, SRD, suplementos e erratas. Separe regra verificada,
  estimativa, interpretação e decisão do mestre. Cite fontes/páginas, preserve
  créditos e use Notas dos Especialistas para descobertas relevantes ao leitor.
- Dados ausentes mas disponíveis em fontes são trabalho de estruturação/curadoria,
  não justificativa automática para adiar. Mantenha mecanismos reutilizáveis de
  extração/importação/validação e cobertura por registro. Não declarar uma auditoria
  concluída só porque todos os registros passaram por um script.
- Combinações inválidas não podem exibir aprovação ou preços que sugiram validade.
  Pré-requisitos não confirmados devem ser explícitos. Valide regras, exceções,
  cálculos e fluxos reais em desktop/celular e nos dois idiomas antes de entregar.
- Não encerrar com plano ou protótipo quando restarem etapas executáveis do escopo
  autorizado. Preserve trabalho existente, revisão e o fluxo oficial de publicação.

## Forja Visual

- Leia `docs/forge-visual-integration.md`. Aparência, intensidade e graduação de
  arte não concedem propriedades ou alteram cálculos. Graduação requer arte
  distinta da peça, nunca apenas mudança de opacidade.
- Preserve o layout e todos os temas do site. My D&D guarda configurações privadas
  na conta existente; mídia gratuita é gerada e baixada no navegador, sem upload
  dos quadros. Não substituir persistência real por localStorage.
- Só exiba formatos de exportação e graus de arte implementados e validados.
  Não associe uma arte de espada a qualquer arma nem importe tipos de dano de
  outras edições. Interesse em armazenamento futuro exige revisão antes do envio.
