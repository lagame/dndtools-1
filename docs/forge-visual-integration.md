# Forja Visual: integração, arte e limites de publicação

Escopo solicitado por Ronassic em 28/12/2026. Estado: implementação e validação
local em andamento. Este documento não é um recibo de publicação.

## Arquitetura

- A rota continua sendo `/tools/forge/`, com equivalente em PT-BR. O template
  herda o layout do site e suas variáveis de tema; o HTML independente não
  substitui a aplicação.
- `forge.py` calcula as regras. `forge_visual_catalog.py` relaciona propriedades
  de publicações específicas com famílias artísticas. O motor visual não escreve
  bônus, propriedades, preços, duração de regras nem aprovação de combinações.
- O modo guiado e o avançado compartilham o mesmo formulário e estado. Intensidade
  visual e graduação de arte são diferentes: um grau só aparece quando existe
  outra arte efetiva daquela peça, não uma alteração de opacidade.
- Equipamento sem arte correspondente não assume silenciosamente uma espada ou
  armadura de placas. Uma representação ilustrativa deve ser identificada como tal.

## Famílias pesquisadas

Foram examinados os 263 aprimoramentos auditados da Forja. Esta é uma seleção de
associações demonstradas, não uma classificação exaustiva de todas as magias.
Contagens por família se sobrepõem; variantes não viram novos registros do site.

| Família | Referências de catálogo | Direção artística |
| --- | --- | --- |
| Fogo | Flaming 145; Flaming Burst 146 | chama e brasas ascendentes |
| Frio | Frost 147; Icy Burst 150 | cristais e fragmentos de gelo |
| Eletricidade | Shock 158; Shocking Burst 159 | arcos ramificados |
| Ácido | Corrosive 600; Acidic Burst 579 | gotas e trilhas corrosivas |
| Sônico | Thundering 162; Screaming 667; Screaming Burst 668 | ondas e distorção do ar |
| Proteção | Death Ward 27; Soulfire 40; Energy Immunity 56 | limites e barreiras |
| Abjuração | Dispelling 609/610; Spellblade 311 | selos e interrupção de padrões |
| Ocultação | Blurring 21/22; Displacement 29; Blurstrike 591 | névoa e imagem deslocada |
| Força | Force 623; Psychokinetic 660/661, MIC | contornos e campos translúcidos |
| Luz | Daylight 26; Brilliant Energy 141; Illuminating 631 | iluminação localizada |
| Energia negativa/drenagem | Consumptive 599; Profane 656; Soulbreaker 676 | escurecimento e partículas absorvidas |
| Energia positiva | Sacred 665; Sacred Burst 666, MIC | luz irradiada e partículas ascendentes |
| Cura | Healing 248; Greater Healing 272; Vampiric 686 | pulsos de restauração, preservando condições |
| Veneno | Venomous 688 | revestimento e gotas de contato |

Ordem: energias recorrentes; defensivas; força/luz; drenagem; positiva/cura; veneno.
O tratamento artístico não é uma regra de aparência universal. Há referências
com aparência descrita explicitamente, e outras cuja representação é ilustrativa.
A família Sônico não exige áudio. Por pedido posterior do usuário, a prévia
oferece sonorização artística opcional para as 14 famílias, ativada por gesto
explícito e independente das regras. Holy não implica energia positiva. Psychokinetic do XPH
não é tratado como a versão do MIC. Energia negativa não cria um tipo de dano
"necrótico" adicional. Cura vampírica não é reclassificada como energia positiva.

## Persistência e privacidade

O My D&D guarda somente a configuração, associada à conta real do fórum e privada
ao proprietário. Gravação exige revisão e POST com CSRF. Não usar localStorage como
substituto. A configuração reabre a ferramenta, que recalcula pelas regras atuais.
Não guardar resultados financeiros como autoridade nem aceitar mídia na estrutura.

As mídias são geradas sob demanda no navegador. Não há envio de quadros para
serviços externos nem armazenamento de mídia no servidor. O usuário deve guardar
o arquivo baixado; salvar a configuração permite gerar outro posteriormente.

Armazenamento persistente é apenas uma possibilidade futura, eventualmente Pro,
sem preço ou data. O botão de interesse abre uma sugestão editável/revisável;
nenhuma manifestação é publicada automaticamente.

## Formatos e aceite

GIF oferece transparência binária; MP4/H.264 usa fundo opaco identificado. WebP
animado e WebM VP9 alfa só entram quando arquivos reais comprovarem formato,
dimensões, duração e transparência. AVIF animado depende de codificador confiável
no navegador. Não disponibilizar botão com promessa de formato não implementado.

Verificar desktop/celular, temas, teclado, redução de movimento, duas peças por
família, baixa intensidade, composições, cancelamento de exportação, reutilização
de buffers e ausência de envio de quadros. Validar também persistência após nova
sessão e isolamento entre contas. Evidências finais devem registrar os hashes
testados, sem promover testes intermediários a aceite da entrega completa.

## Arte e custo

O pacote fornecido conserva as três artes originais e seus créditos. A primeira
variante gerada é `longsword-enhanced-v1.png`, 1254 × 1254 RGBA, produzida com o
gerador integrado, copiada para o projeto e visualmente conferida. O pedido foi
uma evolução física da espada (guarda, pomo, gravação e gemas), com a mesma
orientação e identidade, sem efeito ou fundo. A origem permanece preservada.

O gerador disponível não oferece seleção de modelo leve. Após a solicitação de
economia de cota, novas gerações foram suspensas aguardando a preferência do
usuário. A infraestrutura e os testes seguem; cobertura de regras não equivale
à cobertura de ilustrações. O inventário de peças e os prompts podem ser preparados
sem invocar geração de imagens.

## Áudio na mídia exportada

MP4 oferece inclusão explícita do som atual, gerado localmente em AAC junto do
vídeo H.264. Exige suporte do navegador a ambos os codificadores; a interface
informa a indisponibilidade e identifica a saída silenciosa. A duração permanece
quatro segundos. PNG/GIF/WebP não carregam som. Ver `forge-visual-media.md` para
os testes de download real e os limites de compatibilidade.
