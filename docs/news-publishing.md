# Notícias: publicação pelo proprietário e por assistentes

O catálogo guarda as notícias no Django. Só a conta configurada como proprietária pode criá-las, editá-las ou removê-las no painel. Leitores usam a conta existente do phpBB para reagir e comentar; essas permissões não concedem acesso de publicação ao Django.

## Caminho recomendado para qualquer LLM

1. Leia a última notícia e confirme quais entregas realmente chegaram à produção.
2. Prepare um JSON no formato abaixo, com uma chave estável. Use links explícitos para os registros citados.
3. Execute `scripts/publish_news.py` sem `--apply`. Confira a prévia, as URLs e o tamanho da miniatura.
4. Com o conteúdo autorizado pelo proprietário, repita com `--apply --expected-sha256 HASH_DA_PREVIA`.
5. Confira o recibo, abra a URL retornada nos dois idiomas e leia novamente o registro publicado. Não anuncie publicação com base apenas na prévia.

O comando não copia bancos, não pede credenciais do Django e não depende de scripts de sessões anteriores. Produção usa o acesso SSH já autorizado e sua chave local. Não grave senhas, tokens ou chaves no JSON, nos relatórios ou no repositório.

```json
{
  "key": "2026-12-13-novidades-do-catalogo",
  "published": "2026-12-13",
  "enabled": true,
  "en": {
    "title": "More news from the catalog",
    "body": "Explore the \"spell catalog\":/spells/."
  },
  "pt_br": {
    "title": "Mais novidades no catálogo",
    "body": "Confira o \"catálogo de magias\":/pt-br/spells/."
  },
  "image": {
    "path": "imagem.png",
    "alt_en": "Description of the illustration",
    "alt_pt_br": "Descrição da ilustração"
  }
}
```

`image.path` pode ser absoluto ou relativo ao JSON. Omita `image` para preservar a imagem de uma notícia existente. Use `"image": null` para removê-la explicitamente. Para atualizar uma notícia antiga sem chave, acrescente seu `id` confirmado; o comando vincula a chave a esse registro e impede associá-la a outra notícia. Depois disso, a chave basta para novas atualizações.

Títulos têm no máximo 64 caracteres. EN e PT-BR são obrigatórios. Use rótulos de links sem vírgula, `#` ou `&`, pois o renderer legado não os reconhece. Por exemplo, use `"Dragon Magazine 323":/rulebooks/.../`. A prévia rejeita links Textile que apareceriam como texto.

### Prints e fontes no corpo da notícia

Notícias aceitam links externos HTTPS e imagens de evidência hospedadas em
`/media/news-evidence/`, além dos links internos. Essa permissão é exclusiva das
notícias; o sanitizador geral do catálogo permanece inalterado. Imagens externas,
scripts, eventos HTML e endereços de imagem fora dessa pasta são rejeitados.

Capture a página real ou renderize o trecho do PDF, registre a fonte e a data,
confira visualmente e envie o arquivo sem sobrescrever evidências diferentes.
Use texto alternativo no idioma da notícia e torne o print clicável:

```text
!/media/news-evidence/identificador/prova.png(Descrição da evidência)!:/media/news-evidence/identificador/prova.png

"Consultar a fonte":https://exemplo.org/pagina/
```

Depois da publicação, verifique as imagens, os links e os feeds nos dois idiomas.

## Comandos

Na raiz do checkout canônico, depois de reconstruir a imagem do aplicativo com a versão que contém esse comando:

```powershell
py -3 scripts/publish_news.py --file C:\caminho\post.json --target local
py -3 scripts/publish_news.py --file C:\caminho\post.json --target local --apply --expected-sha256 HASH_DA_PREVIA
```

Produção, usando o destino SSH autorizado da sessão ou um alias configurado em `~/.ssh/config`:

```powershell
py -3 scripts/publish_news.py --file C:\caminho\post.json --target vps --ssh-target USUARIO@HOST
py -3 scripts/publish_news.py --file C:\caminho\post.json --target vps --ssh-target USUARIO@HOST --apply --expected-sha256 HASH_DA_PREVIA
```

O script usa `~/.ssh/dndtools_deploy_ed25519` por padrão; `--identity-file` aceita outra chave existente. A verificação da identidade do servidor SSH permanece obrigatória. O acesso precisa operar o Docker e criar, uma única vez, `/var/lib/dndtools/news-ops`, privado e pertencente ao UID 10001. Se esse acesso não estiver configurado, resolva-o com o proprietário; não tente contornar autenticação ou usar credenciais de outro serviço.

O wrapper transmite cópias temporárias do JSON e da imagem; os originais não são alterados. No modo local, a preparação ocorre dentro de um container temporário, com o usuário normal do aplicativo, sem montar diretórios privados do operador. Backups e recibos são copiados com `docker cp` para o operador antes de remover esse container. Se a cópia falhar, o container é preservado para recuperação e o wrapper informa seu nome.

Backups e recibos persistem em `%LOCALAPPDATA%\dndtools-backups\news` no Windows ou `~/.local/share/dndtools-backups/news` no Linux, e em `/var/lib/dndtools/news-ops` no VPS, fora da mídia pública e do Git. O diretório local usa modo `0700`; o recibo local aponta para o backup recuperado no host. O operador não precisa ter o mesmo UID do usuário `10001` do aplicativo.

O comando canônico também pode ser chamado diretamente dentro do container:

```text
python manage.py publish_news --file /news-input/post.json
python manage.py publish_news --file /news-input/post.json --apply --expected-sha256 HASH_DA_PREVIA --backup-dir /news-backups
```

Monte o diretório de entrada como somente leitura e o diretório privado de backups como gravável. O hash cobre texto, imagem e estado anterior. Uma alteração concorrente invalida a prévia, exigindo nova leitura. A chave única impede notícias duplicadas; repetir o conteúdo já publicado retorna `unchanged`, sem criar outra imagem.

## Imagens e espaço

- Upload de JPEG, PNG ou WebP estático, até 8 MiB e 20 milhões de pixels.
- O servidor decodifica, corrige orientação, remove metadados e regrava em WebP, com até 960 × 640 pixels e 128 KiB.
- O original não entra no armazenamento de mídia. Na notícia, a miniatura aparece com até 300 px no desktop e 360 px no celular.
- Texto alternativo nos dois idiomas é obrigatório pelo comando. O painel também exige descrição de imagem.
- Trocar ou remover uma imagem limpa a miniatura anterior depois do commit, apenas se nenhuma notícia a referenciar. Isso não remove capas ou ilustrações do catálogo.
- Excluir uma notícia, inclusive em lote no painel, limpa sua miniatura sem referências. Não apague pastas de mídia inteiras.

## Reações e comentários

As reações são Curtir, Amei, Força, Haha, Uau, Triste e Grr. Cada conta ativada tem uma reação por notícia e pode trocá-la ou removê-la. Não há reações anônimas ou contagens gravadas apenas no navegador.

Comentários têm até 2.000 caracteres e intervalo mínimo de 15 segundos. Contas novas têm seus três primeiros comentários revisados; contas já estabelecidas no fórum seguem a publicação direta. Comentários pendentes ou ocultos só aparecem para o próprio autor e o proprietário. O autor pode editar e excluir seus comentários; Ronassic pode aprovar, ocultar ou excluir. Exclusão da conta remove suas reações e comentários.

A leitura pública contém somente comentários aprovados. O backend valida os IDs, a autoria, as permissões e o token CSRF. A interface aplica a resposta confirmada, preserva rascunhos durante reações e falhas de rede e oferece recuperação visível. Notícias desabilitadas ou futuras não aceitam interações.

## RSS e Atom

Os mesmos registros públicos alimentam `/feed/` e `/atom/` em inglês, `/pt-br/feed/` e `/pt-br/atom/` em português. Não há uma segunda publicação: criar ou atualizar uma notícia pelo comando atualiza sua representação nos feeds. Cada feed traz as 20 notícias mais recentes desde 2026; notícias desativadas, futuras e o arquivo histórico anterior ficam de fora.

O cabeçalho HTML oferece descoberta automática dos dois formatos. A seção de notícias e cada postagem têm o controle “Seguir por RSS”, com endereço copiável e links diretos para RSS e Atom. Em leitores de feeds, reações e comentários são acessados pelo link para o site. O XML usa URLs absolutas, IDs estáveis, datas com fuso de São Paulo e a mesma miniatura WebP já armazenada, sem duplicar arquivos. Notícias antigas preservam sua data de publicação; novas gravações registram a hora de atualização para o Atom reconhecer alterações. HTTP ETag permite resposta 304, com cache público de cinco minutos.

Leitores consultam feeds periodicamente; a chegada de uma notícia depende da frequência de atualização do leitor. Para Discord/Telegram é necessário um bot ou serviço que leia o feed; um webhook sozinho não faz essa consulta.

## Verificação e implantação

Execute `manage.py test dnd.test_news dnd.test_news_feeds --keepdb --noinput`, os testes de regressão das notícias e os guardrails de tradução. No laboratório com backup conferido, aplique as migrações Django `0022_news_featured_image` e `0025_news_updated_at`, respeitando o grafo de dependências do checkout, e a migração phpBB `add_news_social` pelo ativador de extensões atualizado. Não use purge na extensão: isso apaga dados existentes.

`forum-lab/tests/smoke_news.py` usa contas temporárias no laboratório, imagem sintética e uma notícia de QA local. Cobre login, reações, comentários, CSRF, XSS, moderação, privacidade, falhas e os cinco temas nos dois idiomas e em celular/desktop. Não execute fixtures ou esses auxiliares em produção. A implantação requer backup verificado dos dois bancos; uma reversão de código deve preservar as novas colunas, tabelas e imagens referenciadas.
