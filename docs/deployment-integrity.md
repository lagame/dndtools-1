# Integridade do código publicado

Em 28/12/2026, o PR #75 recuperou código que estava no checkout da VPS e no
contêiner, mas não no Git: Notas dos Especialistas, fluxo de magias, métricas,
migrações e interface. Isso não foi perda causada pelo Git: a versão publicada
não tinha sido incorporada ao histórico usado para os próximos deploys.

O projeto também conservava scripts temporários de SCP e `docker compose cp`,
capazes de modificar a instalação fora do workflow oficial. A existência desses
scripts demonstra uma rota de publicação sem controle; não identifica, sozinha,
qual execução introduziu cada arquivo recuperado pelo PR #75.

## Regra operacional

1. Alterações de código entram em commit e PR, passam pelo CI e são integradas
   ao `master` antes de publicação. Não usar cópia direta para VPS/contêiner como
   alternativa ao deploy oficial.
2. Checkout compartilhado com trabalho pendente não é limpo nem resetado para
   facilitar deploy. Usar uma branch de correção preservada; arquivos ainda não
   commitados precisam de cópia própria, além do bundle Git.
3. Um stash é armazenamento temporário, não prova de integração. Não basta
   guardar alterações em stash para considerar o código da produção preservado.
4. Divergências bloqueiam o deploy. Preservar arquivos e reconciliá-los com o
   Git antes de tentar novamente; não remover arquivos para satisfazer a trava.
5. Retirar branches integradas somente após conferir ancestralidade, uso em
   worktrees e backup. Stashes com conteúdo distinto permanecem até revisão.

## Trava automática

`scripts/update_vps.sh` mantém a checagem de checkout limpo e a exigência de
avanço a partir do SHA instalado. Agora executa `check_deployed_source.py` antes
de trocar o commit e depois da implantação.

O verificador compara o snapshot Git com o checkout e com os arquivos da
aplicação no contêiner. Arquivo novo sem commit, arquivo ausente ou conteúdo
modificado bloqueiam a operação. A versão do verificador vem do próprio commit
selecionado para publicação, em um arquivo temporário exclusivo, removido ao fim.
Seu resultado informa SHA, contagem e caminhos divergentes, sem conteúdo de
configurações privadas.

Escopo: `dndtools/` e o módulo de validação copiado pelo Dockerfile. Ignora apenas
configuração privada, bancos locais, bytecode e traduções compiladas; normaliza
CRLF/LF em formatos textuais. Não é uma auditoria do sistema operacional, das
dependências instaladas ou da integridade semântica dos dados do catálogo.
Mudanças no que o Dockerfile copia exigem rever o escopo do verificador.

O backup MySQL continua sendo testado por restauração antes da atualização.
Uma falha na checagem posterior exige investigação e correção versionada; não
executar downgrade automático de migrações ou restauração destrutiva do banco.

Ver também [publicação de itens](item-publication-verification.md).
