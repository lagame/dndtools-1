# Central de traduções

Na administração, abra **Central de traduções** na navegação superior ou no
espaço editorial. Apenas o proprietário editorial configurado tem acesso.

A cobertura usa o cadastro e `PublishedTranslation`, distinguindo tradução
atual, ausente, parcial, fonte alterada e ausência de texto-fonte. Nome traduzido
sozinho não comprova tradução completa. Registros de relações sem texto não são
unidades de tradução. A apresentação de um livro conta como um registro; não
representa o conteúdo inteiro do livro. Referências compartilhadas podem aparecer
sob mais de um livro, mas contam uma vez no total global.

Filtre por livro, tipo, situação e nome EN/PT (sem depender dos acentos). Ordene
por nome ou publicação recente. A cobertura fica em cache por até um minuto;
**Atualizar cobertura** força uma nova conferência. As datas e contagens da rotina
são as do último relatório recebido, não uma garantia de conexão ao Windows.

**Retidos para revisão** mostra motivo, próxima tentativa e candidato não
publicado. **Liberados para nova tentativa** é uma lista separada: corrigir o
validador não publica conteúdo. Candidatos cuja fonte mudou não preenchem uma
correção. Uma nova publicação válida resolve a retenção antiga na apresentação.

Na comparação, o original e o português são exibidos como texto escapado, com
marcações de origem para conferir tabelas e links sem executar HTML. A tela
mostra referências do glossário formal e nomes de traduções atuais. O glossário
formal tem preferência sobre pares de nomes publicados, sem modificar arquivos
do glossário nem substituir palavras automaticamente.

**Preparar correção editorial** abre o formulário existente preenchido com a
tradução publicada ou o candidato ainda compatível com a fonte. Continua sendo
necessário enviar a proposta e aprová-la pelo fluxo editorial normal. A tela não
cria um novo estado de revisão humana nem confunde publicação automática com
revisão independente.

## Relatórios da rotina

A migração `0026_translationworkerreport` adiciona somente uma tabela de
relatórios operacionais privados; não altera registros do catálogo. O controlador
Windows sincroniza um resumo por rodada durante a consulta de inventário e ao
encerrar. Inclui candidatos retidos, motivos e datas. Caminhos locais, credenciais
SSH e logs completos do Codex não são enviados. A sincronização usa o transporte
SSH existente, sem endpoint HTTP público para gravação nem execução de comandos
pelo painel.

Depois de publicar o código e aplicar a migração, reinstale o controlador com a
rotina parada. Relatórios anteriores podem ser sincronizados por
`remote(config(), {'operation': 'report', 'progress': progress_snapshot(status,
ledger)})` usando os arquivos privados da própria rotina. Isso não publica
traduções. O painel informa ausência de relatório quando nenhum foi recebido e
alerta quando uma execução marcada como ativa não envia sinal recente.
