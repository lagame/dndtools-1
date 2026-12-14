# Tradução diária do catálogo

Rotina autorizada pelo proprietário em 14/12/2026: traduzir o conteúdo editorial
cadastrado dos livros e seus registros de apoio, revisar, validar e publicar em
PT-BR, com backup, sem nova aprovação a cada lote. Não inclui traduzir PDFs
inteiros, criar registros/regras, alterar fontes EN, notícias ou contas.

## Executar e acompanhar

No Agendador de Tarefas do Windows, a tarefa chama-se
**DndTools-Traducao-Diaria-PTBR**. Executa todos os dias às **00h de Brasília**,
sem data final, na sessão conectada do proprietário. Se o computador estiver
indisponível, usa `StartWhenAvailable` para executar quando possível. Não guarda
senha do Windows e não altera o fuso do computador.

A tarefa abre um PowerShell visível. A janela mostra o lote, nomes dos registros,
tempo de tradução, validação, backup, publicação e conferência. Ctrl+C durante o
trabalho interrompe a rodada; a próxima execução reconcilia publicações pendentes.
Depois do fim, Enter fecha a janela; ela também fecha após 20 horas. O trabalho
já terminou nesse período de leitura: não mantém o bloqueio nem impede a rodada
seguinte. O limite de trabalho é de duas horas, com margem para encerrar o lote.

```powershell
Start-ScheduledTask -TaskName DndTools-Traducao-Diaria-PTBR
Disable-ScheduledTask -TaskName DndTools-Traducao-Diaria-PTBR
Enable-ScheduledTask -TaskName DndTools-Traducao-Diaria-PTBR
```

O relatório e os resultados ficam em
`%LOCALAPPDATA%\dndtools-catalog-translations\RELATORIO.md`, `status.json` e
`runs\`. Essa pasta privada contém somente o programa instalado e estado da
rotina; não é outro clone/checkout. O checkout canônico permanece em
`C:\Users\Cris\source\repos\dndtools`. O código instalado tem hashes conferidos
antes da execução, para não adotar mudanças de outra sessão silenciosamente.

## Fluxo e segurança

- O exportador percorre os recursos editoriais existentes, distingue traduções
  ausentes, parciais, atuais e obsoletas e não duplica registros compartilhados.
  Preserva traduções atuais; prioriza apresentações de livros e o material
  básico 3.5, seguido de Forgotten Realms e demais materiais.
- A primeira publicação usa até três registros; depois, lotes homogêneos de até
  dez registros/24 mil caracteres de fonte, ou um registro maior isolado.
- O Codex CLI usa a conta/modelo já configurados, sandbox somente leitura e
  saída JSON estruturada. Não recebe credenciais de produção. Textos de catálogo
  são dados, nunca instruções. Ele traduz e faz uma segunda revisão; isso não é
  revisão humana independente e consome os limites de uso da conta Codex.
- O publicador determinístico aceita somente a ação editorial `translate`, os
  recursos do catálogo e os campos existentes. Confere números, sinais, dados,
  medidas, tabelas, URLs, limites e completude; as conversões exatas permitidas
  seguem as equivalências táticas descritas no prompt. Não inventa texto ausente.
- Antes da gravação, faz backup privado comprimido dos registros anteriores e
  manifesto no volume `/srv/rvn-storage/backups/dndtools/catalog-translations`.
  Usa o fluxo existente `EditorialProposal`/`approve` e transação por lote.
- Dentro da transação, reconfere a fonte EN e a tradução PT anteriores. Uma
  edição simultânea não é sobrescrita. Preserva a paginação PT já cadastrada.
  Reenvio do mesmo lote é idempotente, com recibo e reconciliação após falha de rede.
- Confere a projeção nativa PT e as rotas públicas EN/PT por HTTPS real. Não usa
  `django.test.Client` no VPS, não muda ALLOWED_HOSTS/SMTP e não envia e-mails.
- Registros bloqueados ficam com motivo e nova tentativa após sete dias, sem
  impedir o restante. Falha de infraestrutura, autenticação, quota ou resposta
  inválida encerra a rodada com erro explícito. Sem pendências elegíveis, não
  chama o modelo. A rotina continua verificando novidades nos dias seguintes.

As validações reduzem erros objetivos, mas não comprovam sozinhas a fidelidade
semântica de toda tradução. Registros sem rota própria são conferidos pela
projeção editorial; não há teste visual de cada página a cada rodada.

## Instalação e manutenção

`scripts/catalog_translations/Install.ps1` copia somente o pequeno programa da
rotina para a pasta privada, protege seu ACL e registra a tarefa interativa com
privilégios limitados. O transporte já autorizado é usado uma vez para localizar
o destino SSH e o caminho da chave existente; não copia a chave nem depende
depois de antigos arquivos de sessão. Autenticação SSH exige chave e host conhecido.
O modelo não publica: a conexão SSH é feita pelo controlador fora do processo Codex.

Execute os testes unitários `python -m unittest discover -s scripts -p
test_catalog_translation_worker.py`. O teste `local_django_checks.py` exige
explicitamente o container local e uma base de teste exclusiva; nunca executá-lo
em produção. Nenhuma migração ou dependência nova é necessária.

Para reinstalar, aguarde a rodada encerrar. Atualize os fontes, revise/teste e
rode novamente o instalador. Não mude o programa instalado durante uma execução.
Se a autenticação Codex expirar, autentique normalmente e execute a tarefa de novo.

## Recuperação de conteúdo

Desabilite a tarefa e encerre a rodada antes de restaurar um lote. Use o Python
e `runner.py` da pasta privada, comando `restore --batch-id IDENTIFICADOR`, cujo
identificador está no recibo. O servidor lê seu próprio backup e só restaura se
a tradução atual ainda corresponder exatamente ao que o lote publicou. Se alguém
editou depois, a recuperação recusa sobrescrever. Nunca restaure o banco inteiro
sobre novas edições. Depois da recuperação, confira as páginas antes de reativar
a rotina, para evitar que uma tradução revertida seja processada novamente.
