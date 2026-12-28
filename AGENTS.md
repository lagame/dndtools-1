# Trabalho neste repositório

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
