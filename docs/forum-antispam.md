# Proteção contra spam do fórum e das notícias

A participação normal não exige aprovação adicional. O cadastro continua
exigindo ativação por e-mail e validação do domínio de e-mail. O desafio nativo
Perguntas e respostas usa perguntas curtas em português e inglês, sem imagens
ou serviço externo. Um campo invisível, fora da navegação por teclado, recusa
cadastros automatizados que preenchem todos os campos indiscriminadamente.

## Proteção automática durante o início da participação

Até completar 48 horas de conta **e** três contribuições aprovadas, o membro:

- Pode incluir até três links por mensagem no fórum e nas notícias.
- Pode publicar até 20 mensagens por hora, somando esses dois espaços.
- Não pode repetir um texto longo idêntico, com 80 ou mais caracteres,
  enviado pela mesma conta na última hora, inclusive em outra notícia.
- Continua sujeito ao intervalo nativo entre envios, de pelo menos 15 segundos.

Respostas curtas como “Obrigado!” não são tratadas como duplicatas. Edições não
consomem uma nova publicação, mas não podem inserir excesso de links ou repetir
outro texto longo. Reenvios do mesmo comentário com a mesma chave continuam
idempotentes. Mensagens recusadas não são gravadas; o formulário preserva o
rascunho e explica como corrigir ou quando aguardar. O proprietário mantém a
possibilidade de citar várias fontes. Reações não entram na contagem de mensagens.

O histórico combina posts do fórum e comentários das notícias por usuário, sem
banir automaticamente endereços IP compartilhados. O chat mantém sua proteção
nativa de autenticação e intervalo entre mensagens; estas regras adicionais de
conteúdo não se aplicam ao chat ou às mensagens privadas.

## Uso no painel

Para administrar as perguntas: **Geral → Medidas de combate a spambots →
Perguntas e respostas → Configurar**. Mantenha perguntas nos dois idiomas e
teste o cadastro após alterá-las. Não use perguntas que exijam conhecimento de
regras de RPG: o objetivo é permitir que qualquer pessoa participe.

O limite de postagens que exigem revisão continua sob seu controle em
**Geral → Configuração de registro → Limite de mensagem para novos membros**.
A instalação desta proteção não altera essa opção nem recoloca usuários no
grupo de recém-registrados. Use os controles existentes de moderação para
ocultar ou remover spam e banir contas que abusem da comunidade.

As camadas reduzem automação comum e o volume de abuso inicial. Perguntas
públicas não são resistentes a bots adaptados ou com IA, e contas estabelecidas
ou operadas manualmente ainda exigem acompanhamento da comunidade. Não há
classificação de texto por IA, lista de palavras proibidas ou consulta externa
dos endereços de e-mail/IP dos participantes.

## Instalação e validação operacional

Publique os fontes da extensão, confira host/container e faça um backup SQLite
privado consistente antes de configurar o CAPTCHA. O helper é exclusivo de CLI
e mostra uma prévia por padrão:

```sh
docker cp forum-lab/configure-antispam.php dndtools-forum-1:/tmp/configure-antispam.php
docker exec -u www-data dndtools-forum-1 php /tmp/configure-antispam.php
docker exec -u www-data dndtools-forum-1 php /tmp/configure-antispam.php --apply
```

O helper usa o instalador nativo do plugin Q&A quando necessário e adiciona
somente as perguntas ausentes. Não apaga perguntas existentes, não altera SMTP,
ativação de contas, senhas ou aprovação de postagens. Não há migração Django
ou migração própria da extensão; as tabelas nativas do plugin podem ser criadas.

Testes locais (não executar os fixtures contra produção):

```sh
docker cp forum-lab/tests/test_antispam.php dndtools-forum_lab-1:/tmp/test-antispam.php
docker exec -e DND_FORUM_LAB=1 -u www-data dndtools-forum_lab-1 php /tmp/test-antispam.php
python forum-lab/tests/smoke_antispam.py
```

O teste de navegador exige o capturador de e-mail local e cria/remove somente
contas e notícias temporárias. Abrange os cinco temas, ambos os idiomas,
celular/desktop, cadastro válido, armadilha, postagens e comentários recusados,
rascunhos preservados e publicações legítimas.

Para rollback, restaure os fontes anteriores e somente os valores de configuração
alterados, mantendo o CAPTCHA anterior disponível. Não restaure o banco inteiro
sobre novas postagens, não apague contas e não use purge da extensão.
