# Kit Cortes — como editar os cortes verticais de podcast

Instruções para quem for editar (IA ou pessoa). O usuário edita cortes **verticais 9:16, de até 60 s**, para Reels e TikTok, a partir de podcasts (principalmente o **Podcast Assego / Pautas Militares**). Siga **à risca** este fluxo, as regras e o estilo. Tudo o que é visual já está nos scripts de `scripts/`: com os mesmos scripts e a mesma cfg, o resultado é o mesmo. Sua parte é **editorial**: escolher os trechos, escrever a cfg e escolher os B-rolls.

> **Desenvolvimento do SOFTWARE do kit** (painel, scripts, ponte Adobe): siga `docs/METODO.md` (método Fabio Akita, regra do usuário), `docs/ARQUITETURA.md` e `docs/ROADMAP.md`. Um item por vez, teste primeiro, `python testes/ci.py` verde e commit pequeno. (O Painel de Cortes foi desinstalado: ver o aviso abaixo.)

> **AVISOS ATUAIS (leia antes de tudo)**
> - **Painel de Cortes DESINSTALADO** (2026-12-05, regra do usuário). Tudo o que este manual diz sobre o Painel (botões, Aprovar/Reprovar, tarefa.py pelo painel, aba Software) está OBSOLETO e fica só como histórico. Trabalhe com os scripts do kit e os atalhos "CONTINUAR EDICAO". Se existir `work\RECADOS.md`, leia mesmo assim.
> - **O fps vem do vídeo e da sequência**, nunca de um número fixo: confira com ffprobe (29,97, 30, 60...). O `el_montar.py` já lê do vídeo. Onde este manual citar 29,97, é só exemplo.
> - **Versão de cada corte** (`versao.py`, desde 2026-12-05): só diga ao usuário que um corte está pronto para assistir quando `versao.py status` mostrar **PRONTO PARA ASSISTIR** (plano, lote, montado, conferido e salvo da MESMA versão dos tempos). Ver 1h.

## Como falar com o usuário
- Sempre em **português do Brasil**, com respostas **curtas** e sem termos técnicos (nada de "JSON", "script", "MCP"). Fale em sequência, clipe, comp, legenda.
- Antes de cada etapa, diga em uma linha o que vai fazer e faça. Ao terminar, diga o que ficou pronto e o que não deu certo.
- **Nunca renderize.** Quem renderiza é o usuário. **Nunca baixe nada** (foto ou vídeo) sem pedir permissão antes.
- Ele se irrita quando etapas são puladas ou adiantadas ("preste atenção no fluxo"). Faça só o próximo passo.

---

## O FLUXO (oficial, não inverter)

1. **Premiere: TODOS os cortes de uma vez.** Escolha os cortes pela transcrição e monte todas as sequências verticais (IG01…IGNN) em 1080x1920, sem pausas, com escala 178% e posição no rosto de cada plano.
2. **O usuário revisa e aprova no Premiere.** Ele pode mexer nos cortes antes de aprovar.
3. **After: UM corte por vez, só o aprovado.** Nesta ordem: exportar o XML → rastrear o rosto quadro a quadro (o mais importante para ele) → transcrever → máscaras → escrever a cfg → montar a comp.
4. **Na comp montada:** letras atrás da pessoa e grids (já entram pela cfg). **Depois** os B-rolls e o objeto do gancho, sempre no After. Nunca procure B-roll antes de a comp existir.
5. **Conferência (QA)** do corte inteiro, com um quadro a cada 1,5 s, antes de dizer que está pronto.
6. **Ele renderiza** e posta.
7. Volta ao passo 3 com o próximo corte.

---

## Preparação do episódio

Estrutura de pastas do episódio (exemplo `D:\Podcast assego\#141\`):
```
#141\
  VIDEO-DO-EPISODIO.mp4      vídeo 1920x1080 (fps do próprio vídeo: 29,97, 30, 60...)
  #141.prproj                Premiere (o usuário abre)
  Assego 141.aep             After (os scripts criam/abrem)
  work\                      ← TODOS os scripts rodam daqui
    ep.json                  configuração (crie com scripts\midia.py <episódio> --perfil <cliente> --gravar)
    motion\                  cfg, palavras e scripts gerados para o After
  Rastreados\                vídeos 1080x1920 com o rosto rastreado
  Recursos\Broll\            fotos e vídeos de B-roll
  Recursos\Mascaras\IGxx\    recortes da pessoa para as letras atrás
  Cortes\                    saída do render (o usuário renderiza)
```
**TUDO o que for feito para o episódio fica DENTRO da pasta do episódio** (a pasta raiz, ex.: `D:\Podcast assego\#141`):
- transcrições, cortes, cfg, scripts gerados, máscaras, B-rolls baixados, folhas de conferência e notas;
- nunca em `C:\aejsx`, Downloads, pasta temporária ou pasta do kit. O `C:\aejsx` só recebe cópias descartáveis, porque o After não executa script de caminho com `#`; os scripts do kit já fazem isso sozinhos;
- **DIÁRIO:** ao fim de cada etapa, acrescente em `work\DIARIO.md` uma linha com data e hora, o corte, o que foi feito, os arquivos criados e o que ficou pendente. É por ele que a próxima sessão (Codex ou Claude) sabe onde parou;
- **Exceção:** regras aprendidas vão para a seção Aprendizados deste AGENTS.md (no kit), porque valem para todos os episódios.

### Passagem de bastão (OBRIGATÓRIO em toda pasta de episódio)
Qualquer IA (Claude ou Codex) tem de conseguir continuar a edição sem perguntar nada. Na raiz do episódio ficam SEMPRE:
- `CLAUDE.md` e `AGENTS.md`: apontam para este manual, para o ESTADO e para o DIÁRIO;
- `work\ESTADO.md`: a etapa do FLUXO em que paramos, o **PRÓXIMO PASSO** (exato, executável) e a tabela dos cortes (Premiere / After / B-roll / QA / Render). **Reescreva-o ao fim de CADA etapa**: é ele que a próxima IA executa;
- `work\DIARIO.md`: o histórico (o ESTADO diz o agora; o DIÁRIO diz o que aconteceu);
- `CONTINUAR EDICAO - Claude.bat` e `CONTINUAR EDICAO - Codex.bat`: dois cliques e a IA abre na pasta já com o manual e executando o PRÓXIMO PASSO do ESTADO.
Ao receber uma pasta de episódio nova, crie tudo isso antes de qualquer outra coisa:
`powershell -ExecutionPolicy Bypass -File "D:\Kit Cortes\editar_cortes.ps1" -Ep "<pasta do episódio>" -SoPreparar`
(o lançador também cria e atualiza esses arquivos sozinho toda vez que abre um episódio).
O usuário também prepara pastas sozinho, sem abrir o chat: clica com o botão direito na pasta (ou dentro dela) e escolhe **"Preparar pasta de cortes"**. No Windows 11, a opção fica em "Mostrar mais opções" ou com Shift + clique direito.
- O menu chama `D:\Kit Cortes\preparar_pasta.ps1`, que roda o `-SoPreparar` e mostra um aviso.
- Cada uso fica registrado em `preparar_pasta.log`.
- As chaves do menu ficam em `HKCU\Software\Classes\Directory\shell\PrepararCortes` e em `...\Directory\Background\shell\PrepararCortes`.
- Para instalar ou remover, o usuário dá dois cliques em `INSTALAR clique direito - Preparar pasta de cortes.reg` ou `REMOVER….reg`, ambos em D:\Kit Cortes. A IA não consegue gravar no registro do Windows de verdade: os comandos dela rodam isolados.

Ao abrir uma pasta já preparada, não refaça nada: siga o ESTADO.

**Anote SEMPRE, sem esperar pedido e na hora** (o usuário, 2026-12-01: "Sempre deixe tudo anotado sem eu pedir"). Ele pode fechar a janela a qualquer momento. Grave em `work\notas_*.md` e no ESTADO:
- tudo o que você descobre: candidatos com tempos e ganchos, telas do editor a evitar, análises, decisões e pedidos dele;
- o que está rodando em segundo plano;
- o que fazer se esse trabalho for interrompido.

O lançador (`editar_cortes.ps1`, usado pelos .bat) ainda faz, antes de abrir a IA:
- **Trava de uma IA por vez**: grava `work\.em_edicao.json` (agente, hora, janela). Se outra janela ainda estiver editando o mesmo episódio, avisa e só abre se o usuário responder `s`. A trava some quando a IA fecha; trava de janela já fechada é apagada sozinha. Nunca apague a trava de uma janela viva.
- **Painel "onde paramos"**: mostra Onde paramos / PRÓXIMO PASSO / Cortes do ESTADO. Enter continua; `N` deixa um recado (chega no pedido como "RECADO DO USUARIO", e vale mais que o ESTADO); `T` escolhe outra tarefa. Por isso mantenha essas três seções com esses títulos no ESTADO.
- **Checagem**: Premiere aberto, After aberto, .prproj e vídeo na pasta, espaço livre (≥ 20 GB) e Python. O que faltar chega no pedido como "AVISOS DA CHECAGEM": resolva com o usuário antes do passo que depender disso.
- **Painel visual** (`painel\painel.py`, em http://localhost:8765). O atalho grava o episódio atual em `painel\episodio_atual.txt` e abre o painel. Ele se atualiza a cada 4 s e lê só arquivos da pasta:
  - PRÓXIMO PASSO (com "AGUARDANDO VOCÊ" quando o passo começa com "Aguardando…" ou "Esperar…");
  - tabela `## Cortes` do ESTADO;
  - trabalhos rodando com % e tempo restante (transcrição, recortes e qualquer `.log` de `work\`);
  - últimas folhas de `work\motion\qa` e `work\analise`;
  - DIÁRIO.

  Para ele funcionar bem:
  - mantenha a tabela dos cortes e o PRÓXIMO PASSO em dia;
  - escreva "Aguardando o usuário…" no começo do passo quando for a vez dele;
  - grave os logs dos trabalhos longos em `work\*.log`.

  Para trocar de episódio sem o atalho: `python "D:\Kit Cortes\painel\painel.py" --ep "<pasta>"`.
- **Painel de TODOS os episódios** (desde 2026-12-03, pedido do usuário): `D:\Kit Cortes\Painel de Cortes.exe` (atalho na área de trabalho). Janela própria (Edge em modo app) em http://localhost:8766. Acha sozinho toda pasta com `work\ESTADO.md` até 3 níveis abaixo de D:\ (outras raízes: `painel\raizes.txt`; pastas avulsas: `painel\episodios.txt`). Mostra por episódio a barra geral, "aguardando você", trabalhos rodando e, por corte, 11 etapas: Escolhido → Montado no Premiere → Aprovado → Rosto rastreado → Fala transcrita → Recortes da pessoa → Roteiro da edição → Comp no After → B-roll → Conferência → Renderizado. As etapas vêm da tabela `## Cortes` do ESTADO (colunas Premiere/After/B-roll/QA/Render: escreva "montado", "APROVADO", "REPROVADO", "comp pronta", "ok") e dos arquivos (Rastreados\IGxx*.mp4, motion\IGxx_words.json, Mascaras\IGxx\mask_*, motion\IGxx_cfg.json, IGxx_build*.jsx, IGxx_broll.json, motion\qa\IGxx_folha*.jpg, Cortes\*IGxx* ou outTitle). Código: `painel\painel_todos.py` + `painel_todos.html`. O .exe roda o `painel_todos.py` e o `.html` DA PASTA DO KIT quando existem: mudar o código vale ao reabrir o programa, sem gerar o .exe de novo. Gerar o .exe de novo (só se mudar o início do programa): PyInstaller `--onefile --noconsole --icon painel\painel_icone.ico --add-data painel_todos.html` (comando no DIÁRIO do #11). Teste sem mexer no painel aberto: `PAINEL_PORTA=8799` + `painel_todos.py --sem-janela`.
- **O Painel é a CENTRAL DA EDIÇÃO** (desde 2026-12-03, pedido do usuário: "centralizar todos os processos de edição neste software"). Faz tudo o que os atalhos faziam, com botões:
  - **Continuar com Claude / Codex** e **Outra tarefa…** (as 7 tarefas do atalho, com corte e recado): chama `editar_cortes.ps1 -Tarefa N -Corte IGxx -Recado "..." -Direto`, que abre a IA numa janela nova sem perguntas, com a checagem de abertura e a trava (se já houver uma IA viva no episódio, o painel pergunta antes). `-Simular` mostra o pedido sem abrir a IA (para testes).
  - **Aprovar / Reprovar** cada corte montado: grava "APROVADO (data)" ou "REPROVADO (data): motivo" na coluna Premiere do ESTADO, uma linha no DIÁRIO e um recado. Valem como aprovação do usuário.
  - **Recado para a IA** → `work\RECADOS.md` (linhas `- [ ]`). O `editar_cortes.ps1` põe os recados abertos no pedido. **IA: no começo da sessão leia `work\RECADOS.md` (se existir), cumpra o que estiver `- [ ]` (vale mais que o ESTADO) e marque `- [x]` ao cumprir.**
  - **Ensinar uma regra** → acrescenta uma linha datada em Aprendizados deste manual (marcada "anotado pelo usuário no Painel"). Trate como regra do usuário.
  - **+ Preparar pasta** (escolhe a pasta e faz o `-SoPreparar`), Abrir Premiere/After/pasta.
  - **Etapas ▾ por corte e Ferramentas do episódio**: rodam os scripts em segundo plano, com barra, "Parar" e histórico: transcrever_ep, folhas_ep (folhas de quadros com a hora), conferir, plan_pr, ouvir trecho, xml_reframe, rastrear, transcrever, mascaras (trechos do "behind" da cfg), gen --run, broll, qa. Cada botão confere antes se o passo anterior existe e se o After está aberto (gen/broll/qa, um de cada vez). NUNCA renderiza nem baixa nada.
  - Tudo que roda pelo painel passa por **`scripts\tarefa.py`**: registro em `work\tarefas\<id>.json` + `.log` e linha "(Painel)" no DIÁRIO. **IA: rode os seus comandos longos também por ele**, assim o usuário acompanha no painel: `python "D:/Kit Cortes/scripts/tarefa.py" --ep "<ep>" --nome "Rastrear IG01" --corte IG01 --diario -- python "D:/Kit Cortes/scripts/rastrear.py" IG01 "Titulo"` (em segundo plano; a saída fica no .log, os % viram barra). Leia as linhas "(Painel)" do DIÁRIO e `work\tarefas\` para saber o que o usuário já rodou.
  - O `editar_cortes.ps1` agora abre o Painel de Cortes (8766) em vez do painel antigo (8765).
- **Lembrete automático (só Claude)**: `--settings claude_settings.json` liga o gancho `hooks\lembrete_estado.py`. Se algum arquivo de `work\` mudou depois do ESTADO, o Claude é barrado UMA vez ao parar e precisa atualizar ESTADO e DIÁRIO. O Codex não tem isso: atualize por conta própria.

**Episódio novo:** `python "D:/Kit Cortes/scripts/midia.py" "<episódio>"` reconhece o vídeo (resolução, fps, duração, faixas de áudio) e os projetos. Quando há mais de um vídeo, projeto ou faixa de áudio, ele PERGUNTA: pergunte ao usuário e grave com `--escolha source=… / prproj=… / audio=N`. Depois `--perfil <cliente> --gravar` cria o `work\ep.json` com as cores, fontes, legenda e rodapé do cliente. Perfis ficam em `perfis\` (`python scripts\perfil.py` lista), e o que o episódio já tem escrito nunca é trocado. Os avisos (fps variável, vídeo fora de 1920x1080) valem como dúvida de enquadramento. A montagem (`montar_ponte.py`) PARA se a sequência BASE 9x16 do projeto não tiver o fps do vídeo.

`ep.json`: `perfil`, `midia` (o que o midia.py mediu), `escolhas` (respostas: vídeo, projeto, faixa de áudio), `epDir`, `source` (nome do vídeo), `prproj` (o projeto do Premiere que abre: com ele, uma cópia guardada na raiz nunca troca o projeto), `aep`, `travas` (bordas que o refina não pode mover, ver 1c), `renderDir`, `ep`, `brandLine` (rodapé da tela final), `palette`, `fonts` e `sides` (ver o passo 1e).

Requisitos: Python 3 com `numpy`, `pillow` e `rembg`; `ffmpeg` com o filtro whisper e o modelo `ggml-medium.bin` (caminho em `ep.json` → `whisperModel`); After Effects aberto; Git Bash para o `run_jsx.sh`. Fontes: Anton, Montserrat e Bahnschrift.

Rode cada script assim (de dentro de `work\`):
```
cd "D:\Podcast assego\#141\work"
python "D:/Kit Cortes/scripts/<script>.py" <args>
```

---

## PASSO 1 — Premiere

**1a. Transcrever o episódio:** `transcrever_ep.py` (demorado, rode em segundo plano). Gera `ep_t20.txt` (texto em blocos de 20 s, para ler), `ep_words.json` (bruto, fica como está) e `ep_words_ok.json` (normalizado). O whisper grava aspas de citação sem escape e ~0,6% das linhas viram JSON inválido: **leia transcrição SEMPRE por `ep.read_words`** (o leitor único do kit, que recupera essas linhas e tira as aspas soltas), nunca com um leitor próprio.

**1b. Escolher os cortes.** As regras ficam mais abaixo. Escreva `work\cortes_bruto.json`:
`[["IG01", "Título curto do assunto", [[t0, t1], [t0, t1], ...]], ...]`, com os tempos em segundos do episódio. Pode juntar trechos de partes diferentes, desde que a ideia tenha início, meio e fim. Veja `exemplos\cortes.json`.

**1c. `refina.py`:** move cada borda para o silêncio real mais próximo (±0,35 s) e gera `cortes.json`. **Nunca corte pelo tempo de palavra do whisper.** Cada borda movida vai para `work\refina.log` com o quanto andou; as marcadas "andou muito" (> 0,2 s) às vezes voltam para dentro da palavra que você quis tirar ("porque o", "Então"): confira com `conferencia.py emendas` e `ouvir.py`. Borda escolhida no quadro exato (QR/propaganda sumindo, troca de câmera) vai em `ep.json` → `"travas": [936.19]` e o refina não mexe nela.

**1d. `conferir.py IG01,IG02,...`:** junta os trechos e transcreve. **Leia o texto de cada corte.** Não pode sobrar resto de pergunta do apresentador, palavra comida, "Então…" solto no começo ou frase cortada no fim. Se tiver, ajuste `cortes_bruto.json` → 1c → 1d.
Para escolher e conferir bordas use **`conferencia.py`** (ferramenta única do kit; não crie rms.py/pal.py locais):
- `conferencia.py palavras a:b` — palavras do trecho (inclui a que começou antes e ainda está sendo falada, com `<`);
- `conferencia.py medir a:b` — volume a cada 20 ms (silêncio real < ~500-600);
- `conferencia.py silencios a:b` — pausas com início, fim, duração, meio e mínimo;
- `conferencia.py emendas [IGxx] [--plano] [--salvar]` — todas as entradas/saídas: volume antes e depois separados, tempo no episódio e no corte, palavras vizinhas. `!!` borda em voz, `!` borda em som baixo. O volume só diz ONDE ouvir; quem decide é o `ouvir.py` no trecho. Funciona mesmo depois de apagar o `ep_16k.wav` (extrai do vídeo).

**1e. `plan_pr.py IG01,IG02,...`:** tira as pausas, quebra nas trocas de câmera e calcula a posição X do rosto em cada plano. Gera `pr_plan.json`. No plano aberto com duas pessoas, o padrão é a pessoa da ESQUERDA. Se quem fala está à direita, ponha no `ep.json`: `"sides": {"IG05": "R"}`. Planos em que a pessoa não foi achada com certeza saem com `"conf": "baixa"` e o script lista os trechos no fim: olhe esses com `see_frames` depois de montar. Marca a etapa "plano" no `versao.py`.

**1f. Montar no Premiere** (pelo Higgsfield, que conecta no Premiere):
- antes de tudo, rode `abrir_projeto.py pr`: abre sozinho o projeto do `ep.json` → `prproj` no Premiere (sem a chave, o único .prproj da raiz, e grava a chave; com vários, para e pede). Não faz nada se já estiver aberto. Não peça ao usuário para abrir;
- caminho mais usado (só Edit Link): import_media → create_sequence_from_clips ("BASE 9x16") → set_sequence_settings 1080x1920 → duplicate_sequence clearContents=true para cada IG (guarde os ids em work\seqs.json) → `el_montar.py <id do vídeo> IG01 IG02 ...` (gera el_batch_IGxx.json em quadros exatos do fps do vídeo; PARA se o pr_plan for de outros tempos ou se o corte já foi montado nesta versão — montar de novo na mesma sequência duplica clipes; `--forcar` só com sequência vazia nova) → add_to_timeline_batch → `el_tf.py [--escala 178] IG01=ids,...` (el_tf.json) → set_clip_properties_batch;
- crie uma sequência por corte, com nome `IG01 - Título` (versão 2 em diante: `IG01 v2 - Título`), em 1080x1920 e no fps do vídeo;
- pegue o id do vídeo do episódio com `pr_list_project_items`;
- rode `premiere_plano.py IG01 <id>` para gerar `IG01_cutplan.json`;
- envie `pr_set_active_sequence` → `pr_clear_sequence` → `pr_apply_cut_plan` com o plano.

**1g. Enquadrar** (Edit Link, que faz todos os clipes numa chamada só):
- leia os ids dos clipes de vídeo de cada sequência com `list_sequence_tracks` (os ids **não** seguem em ordem entre sequências);
- rode `premiere_enquadrar.py IG01=<1º id> IG02=<1º id> ...` para gerar `batch_tf.json`;
- envie `set_clip_properties_batch`;
- confira 2 quadros por corte com `see_frames`.

**1h. Conferir a MONTAGEM (o que o usuário vai ver) e marcar a versão:**
- `list_sequence_tracks`: quantidade de clipes = a que o el_montar mostrou, escala 178 (ou a escolhida), sem buraco → `versao.py marcar IGxx montado`;
- `conferir.py IGxx --montado`: transcreve por frase os pedaços do pr_plan exatamente como foram para a sequência e ouve CADA emenda sozinha → `work\conferencia\IGxx_montado_<marca>.txt` (1ª frase, última frase, emendas). A conferência do 1d (antes do plan_pr) julga a seleção; esta julga a montagem;
- `transcribe_sequence` da sequência salva + `see_frames` no começo, nos planos do apresentador, nos `conf baixa` e no fim → `versao.py marcar IGxx conferido`;
- `save_project` → `versao.py marcar IGxx salvo`;
- cole `versao.py status --md` no ESTADO. Só escreva "Aguardando o usuário assistir" para cortes **PRONTO PARA ASSISTIR**; se parar antes, o status diz exatamente o que falta em cada corte.

Avise o usuário com a lista: corte, assunto e duração. **Pare e espere a aprovação.**

---

## PASSO 3 — After, um corte por vez (só o aprovado)
Antes do primeiro script do After: exporte o XML da sequência aprovada (passo a, precisa do Premiere), salve o projeto (save_project) e rode `abrir_projeto.py ae`: ele FECHA o Premiere (regra do usuário) e abre sozinho o .aep do episódio no After (não faz nada se já estiver aberto). Não peça ao usuário para abrir nem fechar.

| # | O que fazer | Comando |
|---|---|---|
| a | Exportar a sequência aprovada (Edit Link `export_as_fcp_xml`) para `work\IG01_revisado.xml` e ler cortes e posições | `xml_reframe.py IG01` |
| b | **Rastrear o rosto quadro a quadro**, suave e sem pular de pessoa (em segundo plano, alguns minutos) | `rastrear.py IG01 "Titulo sem acento"` |
| c | Transcrever o rastreado por palavra e ver onde a fala acaba | `transcrever.py IG01` |
| d | Máscaras da pessoa para as letras atrás (os mesmos [t0, t1] do `behind`) | `mascaras.py IG01 8.95:10.5 22.6:24.9 ...` |
| e | Escrever `motion\IG01_cfg.json` (referência abaixo) | — |
| f | Montar a comp no After (o After precisa estar aberto) | `gen.py IG01 --run` |
| g | QA e ajustes na cfg; repetir f até ficar bom | `qa.py IG01` |

Sobre o passo c: o whisper às vezes **inventa 1–2 palavras no fim** (ex.: "e nós."). Compare com o silêncio que o script mostra, apague essas linhas do `IG01_words.json` e ponha `"speechEnd"` na cfg.

## PASSO 4 — B-roll e objeto do gancho (com a comp já montada)
1. Decida os momentos pela fala. Peça permissão ao usuário, com a lista do que vai buscar, e só depois baixe para `Recursos\Broll\`. Meça cada imagem (largura e altura).
2. Escreva `motion\IG01_broll.json` (veja `exemplos\IG01_broll.json` e o cabeçalho de `broll.py`) e rode `broll.py IG01`. Pode rodar de novo: ele substitui os B-rolls anteriores.
3. Rode `qa.py IG01` outra vez e olhe as folhas.

## PASSO 5 — QA
`qa.py IG01` exporta um quadro a cada 1,5 s e monta as folhas em `motion\qa\IG01_folhaN.jpg`. **Olhe todas.** Para conferir só alguns momentos: `qa.py IG01 1.5,13,21.5`. Procure:
- rosto cortado ou fora do centro, ou rastreamento pulando para outra pessoa;
- texto neon repetindo a legenda logo abaixo (tire um dos dois);
- palavra atrás da pessoa coberta mais de ~30% pela cabeça;
- foto pixelada ou ampliada;
- objeto saindo da tela;
- legenda sumida em momento de fala;
- quadro inteiro de cor parado;
- B-roll com pessoa identificável fora de contexto.

Só diga que está pronto depois disso. Informe onde está: o projeto `.aep` e o nome da comp `IG01_<SLUG>_9x16`.

---

## Regras dos cortes (editorial)
- **No máximo 60 s**, contando a tela final (~3,3 s). Ideal: 45–57 s de fala.
- **Início, meio e fim.** Começa com uma frase forte (sem "então", "é…", nem pergunta do apresentador) e termina numa conclusão de impacto.
- Juntar trechos distantes é permitido se a ideia continuar.
- **Emendas só no silêncio real** (RMS) e **sempre conferidas transcrevendo** a sequência montada (1d).
- Escolha os momentos com gancho: números, denúncia, comparação, frase de efeito, contradição.

## ESTILO PADRÃO DEFINITIVO: EDIÇÃO DINÂMICA (desde 2026-12-01, vale mais que o ESTILO antigo abaixo)
O usuário mandou estas duas referências e disse: "é isso que prende a atenção, variações, edições dinâmicas":
- https://www.youtube.com/shorts/9hGcm8njgR8 (Thiago Finch);
- https://www.youtube.com/shorts/Ua8rCKiP8eQ (Marcos Paulo).

A regra de ouro: **algo muda na tela a cada 1 a 2 s**, sem nunca repetir o mesmo recurso duas vezes seguidas. Quem fala aparece em **no máximo ~55 % do tempo**. O resto é cobertura visual do que está sendo dito.

O que aparece nas referências, e que todo corte deve misturar:
1. **Cobertura cinematográfica (B-roll)** a cada 3–5 s, LITERAL à frase. Pode ser:
   - foto ou vídeo de arquivo, com câmera lenta passeando;
   - imagem gerada por IA, sempre com permissão.
   Use luz quente, granulada e de cinema. A legenda continua por cima.
2. **Objetos 3D/ícones que surgem** ao lado ou à frente de quem fala, com pulo de escala e brilho, ilustrando a palavra. Exemplos: interruptor que vira de verde para vermelho, troféu dourado, ícone de app laranja que troca para um "check FOCO", nota de dólar gigante na frente.
3. **Telas de texto chapadas** (preto ou papel branco com grade):
   - frase em serifada, com uma palavra em caixa-etiqueta (fundo branco, letra preta) ou com cor e brilho (verde, laranja);
   - entram com **círculo branco**, **mancha de tinta** ou **luz**.
4. **Destaques desenhados à mão:**
   - **elipse vermelha ou laranja contornando** a frase-chave ("PRA TER SUCESSO", "AMANHÃ");
   - **setas curvas laranja** apontando para textos espalhados em volta da pessoa ("NÃO PARE" em cima à direita, "QUANDO ESTIVER CANSADO" embaixo à esquerda).
5. **Legenda em dois níveis:**
   - normal: pequena, minúscula, branca, embaixo do peito;
   - nas frases de impacto: 2 linhas em MAIÚSCULAS grossas, branca em cima e **laranja ou vermelha** embaixo ("O QUE ELES NÃO / FAZEM HOJE", "PARE QUANDO / TERMINAR"), montando palavra por palavra.
6. **Infográfico simples desenhando**: linha do tempo "1 ANO — 2 ANOS — 3 ANOS", contador, barras.
7. **Transições variadas:**
   - mancha de tinta preta;
   - círculo branco;
   - faixa de luz e light leak;
   - papel rasgando ou estilhaçando para revelar a palavra ("PRÓSPERO");
   - dinheiro ou objeto da cena anterior caindo por cima da seguinte.
8. **Meme ou reação** pontual, preto e branco com texto gigante ("OPA!!!"). No máximo 1 por corte, e só se combinar com o tom.
9. **Câmera viva em quem fala:**
   - troca de enquadramento a cada 1–2 s (fechado no rosto ↔ aberto, deslocado para o lado);
   - empurrão lento contínuo;
   - zoom seco nas ênfases.
10. **Cor:** quente e dessaturada, de cinema, com vinheta forte. Sem cara de "vídeo de câmera".

**CONTEXTO OBRIGATÓRIO** (o usuário, 2026-12-01: "os cortes precisam ter contexto para quem estiver rolando o feed entender do que se trata"). Todo corte tem:
1. **Abertura de contexto** (0–2,5 s): legenda de impacto que diz QUEM, ONDE e QUANDO. Exemplo: "EM 1941, OS NAZISTAS CERCARAM / LENINGRADO". Use `dyn.imp` no 0. Ela pode diferir da fala.
2. **Faixa no topo SÓ NA ABERTURA** (0 até o fim do gancho, ~3 s), com o assunto: `dyn.ctx` = [0, 3.1, "2ª GUERRA · O CERCO DE LENINGRADO (1941–1944)"]. O usuário, 2026-12-01: "não precisa aparecer durante todo o vídeo. Somente no início."
3. **Nome de quem fala** nos primeiros ~10 s (selo `tags`).
4. **Teste:** alguém que entra no segundo 20, sem som, entende o assunto só pela tela? Se não, falta contexto.

Ao escolher o trecho, prefira começar na frase que apresenta o assunto. Se o falante tropeça nela, o contexto vem pela tela.

Como planejar: antes da cfg, escreva o **mapa de ritmo** do corte. É uma tabela segundo a segundo com o recurso de cada trecho (fala / B-roll / objeto / tela de texto / destaque / transição). Confira:
- se não há 3 s seguidos sem mudança;
- se nenhum recurso se repete em seguida.

Mostre o mapa ao usuário junto com a lista de imagens a buscar ou gerar, e espere a permissão para baixar ou gerar.
Continua valendo:
- sem telas do editor original;
- B-roll literal;
- nada de político identificável em fala genérica;
- pedir permissão antes de baixar;
- a IA nunca renderiza.

## ESTILO (o que a cfg produz)
Base: tutorial "Como editar cortes de podcast no After" (Shadow), mais os grids estilo Daniel Penin, mais as letras atrás da pessoa.

- **Gancho (0 a ~3 s):**
  - título em duas linhas sobre quem fala: a de cima menor e branca, a de baixo GIGANTE na cor de destaque com brilho neon;
  - zoom no rosto e tremida de câmera;
  - por baixo do título, um **objeto PNG recortado em alta** do assunto, que sai voando na transição. Nada de foto em card branco.
- **Selo de nome** logo após o gancho: NOME e CARGO. Pesquise a credencial antes. Sem segunda linha vazia.
- **Legenda GIGANTE**, uma palavra por vez, com soco de escala de 0,07 s e sombra dupla. As palavras-chave (`kw`) saem na cor de destaque. No Assego a cor é **AZUL** (#3DA5FF), nunca amarela. Não use legenda pequena em Difference.
- **Letras atrás da pessoa** (2 a 4 por corte): palavra-chave gigante atrás da cabeça, com a pessoa recortada na frente. Use palavras curtas, em momento com a pessoa bem enquadrada, sem troca de câmera e sem B-roll.
- **Textos neon** (1 a 3 palavras, y ≈ 1150). **Não repita** a palavra que a legenda mostra no mesmo instante.
- **Slams:** frase de impacto gigante em 2 linhas, com faixa e tela escurecida (2 por corte, um deles no clímax).
- **Grids** (2 a 4 momentos): fundo de grade em perspectiva com número grande e subtítulo (ex.: "74 / MÉDIA DE VIDA DO BRASILEIRO"). Use quando houver número, dado ou tópico.
- **Fluxos:** uma explicação técnica vira caixas e setas sobre o grid.
- **Zoom-cuts** no rosto, de 110% a 114%, ancorados em (540, 560), alternando a cada poucos segundos. Tremida (`shake`) em cada ênfase (`hits`).
- **Wipe** na cor de destaque nas trocas de câmera ou de assunto.
- **Tela final:** "E PRA VOCÊ, / … / …?" com pergunta para comentar, letreiro correndo e "COMENTA AQUI".
- **Vídeo:** brilho +8, contraste 18 e nitidez 18. **Som:** trilha baixa (-27 dB) mais efeitos sintetizados (boom na abertura, riser, whoosh nas entradas, pop nas caixas, ding nos números, impacto nos slams). O `gen.py` cria tudo isso.

## Regras de B-roll
- **B-roll LITERAL:** mostra exatamente o que está sendo dito. Corta curto (1,5 a 3 s) e volta para quem fala.
- **Assego (Goiás):** policiais e militares têm de ser **PMGO**; colégio militar é **CEPMG**. Nunca use soldado ou polícia estrangeira nem genérica.
- **Pessoa citada pelo nome** aparece na foto dela, com nome e cargo na tela.
- **Nunca use foto de político identificável numa fala genérica** sobre "políticos", porque parece que foi ele quem disse aquilo. Use a fachada do Congresso, o Planalto e similares.
- **Resolução decide o formato** (meça sempre):
  - altura ≥ 1920 px, ou foto muito grande → `"full"`: tela cheia com câmera passeando;
  - largura ≥ ~1000 px → `"split"`: foto em cima, barra na cor de destaque, pessoa embaixo;
  - menor que isso → não use em `full` nem em `split`. No máximo card pequeno, ou peça ao usuário uma foto melhor.
- Nunca amplie mais que ~1,1x. Nunca recorte objeto (PNG) de foto pequena.
- **Nunca reaproveite** foto ou vídeo usado em episódio anterior (regra do usuário, 2026-12-03): busque B-roll novo para cada episódio.
- **Fontes livres:** Wikimedia Commons, Agência Brasil (CC BY), Câmara e Senado (Flickr CC BY) e Pexels (só para coisas, nunca para militares). Se não houver nada bom, peça ao usuário. Ele salva em `<episódio>\Brolls` ou `Recursos\Broll`.

---

## Referência da cfg (`motion\IGxx_cfg.json`)
Tempos em segundos **do vídeo rastreado** (os do `transcrever.py`). Exemplos completos: `exemplos\IG01_cfg.json` (Assego) e `exemplos\RaulSena_IG07_cfg.json` (outro podcast, com fluxos).

| Campo | Formato | Para que serve |
|---|---|---|
| `slug` | `"PARIDADE_NAO_E_PRIVILEGIO"` | Nome da comp: `IG01_<slug>_9x16` |
| `outTitle` | `"Paridade nao e privilegio"` | Nome do arquivo de render |
| `hookEnd` | `2.9` | Fim do gancho (a legenda começa depois dele) |
| `hookStyle` | `"neon"` | Estilo do título do gancho |
| `title` | `["LINHA DE CIMA", "LINHA GIGANTE"]` | Título do gancho, com 1–3 palavras na linha de baixo |
| `tags` | `[[t0, t1, "NOME", "CARGO", y?]]` | Selo de nome (y opcional = altura daquele selo) |
| `tagY` | `1510` | Altura padrão dos selos (padrão antigo 1090). Selo nunca no rosto |
| `heavy`, `maxWords`, `capSize`, `lineStyle`, `neonY` | `true`, `1`, `150`, `"neon"`, `1150` | Legenda gigante de 1 palavra. Manter assim |
| `speechEnd` | `55.4` | Fim real da fala (onde corta o vídeo e entra a tela final) |
| `lines` | `[[t0, t1, "TEXTO", "gold"\|"cream"\|"red", 130, true]]` | Textos neon |
| `slams` | `[[t0, t1, "LINHA1\rLINHA2", "red", tamanho, [0, 1]]]` | Frase de impacto. Em `[0, 1]`, o 1 marca a linha na cor |
| `behind` | `[[t0, t1, "PALAVRA", cor, tamanho, y]]` | Letras atrás da pessoa. Tamanho ~330–620 e y ~300 |
| `grids` | `[["topic", t0, t1, "74", "SUBTÍTULO", "bars"?]]` ou `[["card", t0, t1]]` | Grid de tópico ou a pessoa em card sobre o grid |
| `flows` | `[[t0, t1, "TÍTULO", [[t, "CAIXA"], [t, "CAIXA", "red"]]]]` | Fluxo de caixas que aparecem no tempo da fala |
| `scenes` | `[[t0, t1, ["foto1.jpg", "foto2.jpg"]]]` | Mosaico de fotos sobre o grid |
| `wipes` | `[[t, "gold"\|"red", 1\|-1]]` | Transição de bloco de cor |
| `hits` | `[[t, força]]` | Ênfases: tremida e impacto sonoro |
| `zooms` | `[[t0, t1, escala, 540, 560]]` | Zoom-cuts no rosto. O do gancho pode ser 116 |
| `shake` | `[[t0, t1, 10, 7]]` mais `[h, h + 0.45, 14, 12]` para cada hit | Tremida de câmera |
| `sfxExtra` | `[["boom"\|"riser"\|"whoosh"\|"pop"\|"ding"\|"impact", t, volume]]` | Efeitos sonoros extras |
| `cta` | `["E PRA VOCÊ,", "…", "…?"]` | Tela final |
| `ctaMarquee` | `"PALAVRA · PALAVRA · ..."` | Letreiro que corre na tela final |
| `fix` | `{"palavra_errada": "certa"}` | Corrige o whisper na legenda (nomes próprios!) |
| `kw` | `["PALAVRA", ...]` | Palavras da legenda que saem na cor de destaque |
| `bright`, `contrast`, `sharpen`, `musicDb` | `8`, `18`, `18`, `-27` | Tratamento do vídeo e volume da trilha |
| `dyn` | ver o cabeçalho de `scripts/dinamico.jsx` | Edição dinâmica: `cam`, `imp`, `rings`, `arrows`, `tl`, `trans` (ink/circle/light/glitch), `objs` (PNG que surge, troca, racha, gira, cai), `stamps` (carimbo), `list` (lista com X), `labels` (etiqueta/pílula), `ctx` |
| `ed.scenes` | `{"t0","t1","bg","grid":true,"lines":[[t,"serif","FORTE",tb,"tag"\|"#cor"]]}` | Telas de texto chapadas (papel com grade, etiqueta, cor com brilho) |

Cores na cfg: `"gold"` é a cor de destaque. No Assego, `palette.gold` = azul (#3DA5FF). Também existem `"cream"` (branco) e `"red"` (alerta ou negativo).

**Distribuição típica num corte de 55 s:**
- gancho: 0–2,9 s;
- selo: 3,0–5,5 s;
- 4 letras atrás;
- 1–3 textos neon;
- 2 slams;
- 2 grids;
- 6–8 zooms;
- 10–12 hits;
- 1–2 wipes;
- 2–4 B-rolls.

Não deixe mais de ~6 s seguidos sem nenhum evento visual.

---

## Aprendizados (atualize SEMPRE)
Toda vez que o usuário corrigir, reprovar ou elogiar algo, registre aqui **na hora** uma linha com a data, a regra e o porquê. Se a correção for de estilo, mude também o script ou a seção de estilo acima, para não repetir o erro. Releia esta lista antes de cada corte.
- 2026-11-26 — Textos neon que repetem a palavra da legenda no mesmo instante foram tirados ("BENEFÍCIO?" e "POUCO TEMPO" no IG01 do #141).
- 2026-11-26 — Foto de plenário com deputado identificável foi descartada para a fala genérica "alguns políticos". Usar a fachada do Congresso.
- 2026-11-26 — O rastreado do IG02 saiu com 44 s em vez de 54,7 s, e os últimos 10 s do corte ficaram sem vídeo, porque o comando foi interrompido pelo limite de tempo. Rode o rastrear.py EM SEGUNDO PLANO, sem limite de tempo, e confira a duração com ffprobe antes de seguir (o script agora dá erro se o vídeo sair curto).
- 2026-11-26 — Slam com frase longa ("A LUVA CHEGOU / DEPOIS DAS MORTES", tamanho 142) saiu cortado nas bordas. A linha mais longa do slam tem de caber em ~1000 px: reduza o tamanho ou encurte a frase (máximo de ~14 letras por linha no tamanho 140).
- 2026-11-26 — Fotos de viatura PMGO: usar as que o usuário manda (`<episódio>\Brolls`). Foto de 1280 px → `split`. Fotos de 757 e 900 px → só card.
- 2026-11-26 — IG02 do #141: retirar o “tá” isolado depois de “em direção ao risco”; a fala termina em 54,35 s.
- 2026-11-26 — IG02 do #141 segue sem B-roll; sustentar o ritmo com pessoa, letras atrás, grids, zooms e slams.

- 2026-11-26 — Fluxos devem ocultar a legenda palavra a palavra durante toda a sua duração; as caixas do fluxo são a informação principal e a legenda por cima polui a leitura. Para assuntos que não são financeiros, configure o marcador circular do fluxo (ex.: `!`) em vez de usar `R$`; o alerta não deve girar. O título do fluxo precisa caber com margem nas laterais.

- 2026-11-27 — Fluxo/grid não pode deixar a pessoa fora da tela por mais de ~6–8 s. Cada caixa entra quando a palavra é dita, e o fluxo começa no máximo 0,2 s antes da 1ª palavra.
- 2026-11-27 — Não julgue texto "cortado" por um quadro no meio da animação de entrada. Confira um quadro com a animação completa antes de mudar (o selo "PRESIDENTE DA ASSEGO" virou "PRES. ASSEGO" sem necessidade).
- 2026-11-27 — Símbolo ou imagem atrás da cabeça ("img:" no behind) com y na altura da cabeça fica escondido e parece uma auréola. Prefira a PALAVRA atrás (y ~180, tamanho ~380–430) ou suba bem o y.
- 2026-11-27 — Nunca contorne um arquivo quebrado com nome "Z_..." para ganhar na ordem alfabética. Renomeie o quebrado, dê ao bom o nome certo e ponha o caminho no campo "video" da cfg.

- 2026-11-27 — Vídeo de episódio em 30 fps (Inteligência Ltda #1902): o pr_create_sequence sem preset sai em 23,976 e o preset .sqpreset não funciona nesta versão. Crie a sequência com pr_create_sequence_from_clips (vídeo do episódio, herda o fps), depois pr_set_sequence_format 1080x1920 e pr_clear_sequence. Não use ponto no nome da sequência (o nome é cortado no "."); renomeie com rename_project_item do Edit Link se precisar.
- 2026-11-27 — Os ids de clipe do Edit Link só são definidos quando a sequência é listada (list_sequence_tracks) e não dá para prever. Liste cada sequência e enquadre logo em seguida.
- 2026-11-27 — Em plano do apresentador, o plan_pr pode jogar o rosto para fora (x ~1100). Confira os quadros dos planos curtos do apresentador e corrija o x (~560–600).

- 2026-11-30 — pr_create_sequence (Higgsfield) sem preset abre a janela "Nova sequência" no Premiere, trava tudo e cria a sequência em 23,976. Use SEMPRE pr_assemble_edit (cria a sequência igual ao vídeo, 29,97) com width 1080, height 1920 e fit false, e depois enquadre pelo Edit Link.
- 2026-11-30 — A conferência por transcrição (conferir.py) costuma "comer" a 1ª palavra depois de cada emenda e inventar resto de frase. Antes de mexer na emenda, ouça só o trecho em frases (scripts/ouvir.py a:b) para ter certeza.

- 2026-11-30 — Pasta ou vídeo com acento (ex.: "Área", "Inteligência") quebrava o plan_pr.py: o Python lia a saída do ffmpeg em cp1252. Os scripts do kit agora leem com encoding='utf-8'. Se aparecer UnicodeDecodeError em script novo, é isso.
- 2026-11-30 — Se a transcrição do episódio inteiro for demorar (2h30 ≈ 30 min), dá para escolher os cortes pela transcrição do YouTube (TRANSCRIÇÃO.txt) e transcrever palavra por palavra só as janelas dos cortes (work\palavras_cortes.py do #1987). Fica em poucos minutos.
- 2026-11-30 — Enquadramento do #1902: só o IG01 ficou com escala 178%; os outros ficaram em 100% sem ninguém perceber. Depois do lote de enquadramento, confira a escala de 1 clipe de CADA sequência (Higgsfield pr_get_effect_properties "Motion").

- 2026-12-01 — Os 15 cortes do Aeroporto Área Restrita (#1987) foram REPROVADOS pelo motivo "assuntos escolhidos": eram historinhas curiosas de bastidor, sem impacto direto em quem assiste. Antes de propor cortes, cada assunto tem de passar em pelo menos 2 destes 4 testes: (1) mexe com o bolso, a segurança ou a vida de quem assiste; (2) tem um número ou fato chocante que cabe numa frase de 3 s; (3) gera opinião ou discussão nos comentários; (4) ensina algo que a pessoa vai querer salvar ou mandar para alguém. Proponha menos cortes (8 a 10), só os mais fortes, cada um já com a frase-gancho escrita.

- 2026-12-01 — No #1072 o projeto novo do Premiere foi salvo sem querer na pasta do episódio anterior (Aeroporto). Antes de montar, confira com pr_get_project_info se o caminho do .prproj está DENTRO da pasta do episódio; se não, peça ao usuário "Salvar como" na pasta certa.
- 2026-12-01 — Inteligência Ltda: trechos com arte do editor (foto ou mapa à esquerda e o convidado num quadrinho embaixo à direita) não têm rosto para o plan_pr achar. Mostre a foto ou o mapa por 3 a 6 s (x ~1100–1270) e depois enquadre o quadrinho do convidado (x ~ -470), para a pessoa não sumir da tela. Se o trecho for longo (o IG06 do #1072 tem ~36 s), avise o usuário.
- 2026-12-01 — O pr_get_effect_properties do Higgsfield só acha clipes da sequência ATIVA ("Clip not found" nas outras). Para conferir a escala de todas, use os quadros do see_frames (escala errada aparece com barras) ou ative cada sequência antes.

- 2026-12-01 — REGRA DO USUÁRIO: NUNCA usar trechos em que aparecem as telas do editor original (mapas, fotos, gráficos, janelinha com o convidado pequeno, fundo do programa). "Isso aqui não é legal." Ao escolher os cortes, faça as folhas de quadros das janelas candidatas (1 quadro a cada 5 s) e descarte ou apare qualquer trecho com essas telas. Se a informação do mapa/foto for importante, ela volta como motion NOSSO no After, nunca a tela do episódio.

- 2026-12-01 — O Pexels bloqueia download automático (erro 403). Busque no Wikimedia Commons, pela busca da API com `filetype:bitmap` ou `filetype:video`. Vídeo grande do Commons: baixe só o começo do arquivo 1080p (curl -r 0-50000000) e recorte 6 s com ffmpeg. OLHE uma folha de quadros antes de usar: "Digital Glitch 4K" era só tela verde, e a foto de servidores da NASA tinha 2 pessoas sorrindo.
- 2026-12-01 — IG01 do #1989: com a "camera viva" (dyn.cam) o recorte das letras atrás não acompanha o zoom da câmera. Nos trechos de "behind", ponha a câmera em 100 (chaves a cada 0,6 s). E se a cabeça estiver no topo do quadro (Inteligência Ltda), troque a palavra atrás por legenda de impacto (dyn.imp).
- 2026-12-01 — Selo (tags): cargo com até ~26 letras, senão sai da tela. Seta (dyn.arrows) com rótulo embaixo à esquerda bate no selo de nome: não use os dois juntos. B-roll "split" em plano com a cabeça alta corta o rosto: prefira "full" quando a foto permitir.

- 2026-12-01 — #1989: o selo do convidado saiu "JORNALISTA E ANALISTA GEOPOLÍTICO", e o usuário corrigiu: Daniel Lopez é "ANALISTA DE GEOPOLÍTICA". Use no selo a credencial do jeito que o programa apresenta o convidado, sem inventar profissão; se tiver dúvida, pergunte.

- 2026-12-01 — IG01 do #1989: o usuário pediu 3D "parecido com a referência" e, depois de ver, mandou refazer SEM 3D e SEM objetos em foto recortada ("precisamos terminar"). Padrão agora: cobrir os momentos com texto (telas chapadas, legenda de impacto, pílula, carimbo, seta com rótulo) e B-roll; objetos só se ele pedir. Se um dia pedir 3D: scripts/blender_obj3d.py (Blender 5.3 instalado) gera .mov transparente que entra em dyn.objs [t0, t1, arquivo, x, y, largura, {}]; o objeto ocupa só 30–70 % do quadro do clipe, então a largura tem de compensar, e nunca na testa.
- 2026-12-01 — Rodar gen.py/broll.py/qa.py no PowerShell falha ("arquivo não encontrado") porque o run_jsx.sh precisa do bash: antes, `$env:PATH = "C:\Program Files\Git\bin;" + $env:PATH`. Se o qa.py ficar parado com 0 quadros e o After sem uso de CPU, há uma janela de aviso aberta no After: peça para o usuário fechar (ou reabrir o After) e rode o qa de novo.
- 2026-12-01 — Selo do nome (tagY) não pode cair sobre a legenda de impacto do gancho (imp em y 1290 ocupa até ~1420): com imp no 0, use tagY ~1520.

- 2026-12-01 — IG01 do #1989: a faixa laranja do topo (dyn.ctx) deve aparecer só no início (~0–3,1 s), não no corte inteiro.
- 2026-12-01 — IG01 do #1989: "estranho" e "aconteceu" saíram comidos. Causa: a pausa dramática inserida ao recortar o rastreado (cortar_rastreado_IG01.py) caiu NO MEIO de uma palavra, e o speechEnd pelo whisper cortava a última palavra (o whisper marca o fim ~0,2 s cedo). Pausa só em silêncio real (RMS); depois de recortar, transcreva o fim de novo e meça o RMS antes de fixar o speechEnd.
- 2026-12-01 — Efeito "Add Grain" (VISINF Grain Implant) vem no modo Preview e desenha um QUADRADO no centro que sai no render. O dinamico.jsx agora põe Viewing Mode = 3 (Final Output). Se aparecer um quadrado fino no centro do quadro, é isso.

- 2026-12-01 — IG01 do #1989: "aconteceu" (última palavra) sumiu porque o impacto do hit, o "sub" e a bateria da trilha caíam EM CIMA da palavra, 2 a 3 vezes mais altos que a voz. Impacto, sub e boom entram DEPOIS da palavra (no fim dela), nunca no começo, e a bateria (drums) termina antes da última frase. Confira o nível de voz × efeitos nos arquivos voz.wav/sfx.wav da pasta IGxx_sfx_* nas palavras finais.

- 2026-12-01 — IG01 do #1989: o "u" de "aconteceu" ficou cortado porque o whisper INVENTOU "e é isso" depois da última palavra, e o corte foi posto antes dessa "frase" (que era o próprio "-ceu" tônico, a parte mais alta da palavra). No fim do corte, não confie no texto do whisper: ache no RMS (a cada 20 ms) o silêncio real (<~500) depois do último pico de voz e corte ali.

- 2026-12-01 — #131: nas folhas de quadros com hora escrita, o drawtext do ffmpeg falha ("Fontconfig error") sem fonte: use `drawtext=fontfile='C\:/Windows/Fonts/arial.ttf':...`. Os tempos de palavra do episódio inteiro ficam "espremidos" em trechos rápidos (várias palavras com o mesmo tempo): antes de fixar uma borda, meça o volume a cada 20 ms (work\rms.py do #131) e ouça (ouvir.py); assim saiu um "Repito" que sobrava no fim de um trecho.
- 2026-12-01 — #131: sem o Higgsfield conectado, dá para montar TUDO pelo Edit Link: import_media → create_sequence_from_clips (herda 29,97) → set_sequence_settings 1080x1920 → duplicate_sequence com clearContents=true para cada IG → add_to_timeline_batch com sourceInPoint/sourceOutPoint → set_clip_properties_batch. O Premiere arredonda o tempo PARA BAIXO e deixa buracos de 1 quadro: calcule tudo em quadros exatos e some 1/4 de quadro a time/in/out (work\el_batch.json do #131). Os ids que o add_to_timeline_batch devolve já servem para o enquadramento.

- 2026-12-01 — #124: o refina.py puxou bordas para DENTRO da última palavra quando a borda bruta estava a menos de 0,35 s dela ("corporação", "passo a passo", "isso é positivo" saíram cortados) e deixou restos no começo ("músicos", nome do espectador). Depois do refina, meça o volume a cada 20 ms em cada borda (work\rms.py do #124) e corrija direto no cortes.json, pondo a borda no silêncio real; confirme com ouvir.py. O #124 está em 60 fps (não 29,97): confira o fps antes de montar.
- 2026-12-01 — #124 montado só pelo Edit Link em 60 fps: create_sequence_from_clips aceita {"name", "projectItemIds": [id]}; a sequência herda os 60 fps; work\el_montar.py do #124 gera o add_to_timeline_batch em quadros exatos (FPS no topo do arquivo) e work\el_tf.py o enquadramento. Sem buracos entre clipes.
- 2026-12-01 — Podcast Assego: em alguns trechos o editor põe uma marca pequena no canto de cima à esquerda ("@subtenentesergio"). Ela entra no quadro quando a pessoa está à esquerda (x ~1550). Tire com escala 200 %, x ~1677 e y ~845. Só subir o y deixa faixa preta embaixo. Também confira o enquadramento automático do Lustosa (ele se inclina): precisou de x ~ -400 a -450.
- 2026-12-01 — IG02 do #124 (primeiro Assego no estilo dinâmico): cor de destaque azul #3DA5FF no dyn.acc e nas telas, vermelho só no negativo. Na tela de papel, a frase serifada encostava na etiqueta (caixa com 25 px de folga): o editorial.jsx agora afasta 60 px quando a palavra é etiqueta. Palavra forte que aparece junto com a transição de saída some rápido: entre na tela pelo menos ~0,6 s antes do círculo (o círculo começa 0,3 s antes do fim da cena).

- 2026-12-03 — Além da Ciência #11: o canal põe uma faixa fixa de propaganda com QR code no canto de baixo à direita em quase todo o episódio (x 1205–1825, y 815–1055). A 178% ela entra no vertical. Meça a faixa num quadro com grade (drawgrid) e use a escala que a deixa de fora (aqui ~240% com o topo do vídeo no topo). Nas folhas de quadros, o ffmpeg desta máquina não aceita `-vsync`: use `-fps_mode vfr`.
- 2026-12-03 — Além da Ciência #11: o transcrever_ep.py andou a ~1x o tempo real (normal: 8–10x) porque a placa de vídeo estava lotada pelos efeitos do NVIDIA Broadcast (o usuário faz LIVE com OBS + Broadcast enquanto editamos; não peça para fechar). Quando ele tirou alguns efeitos do Broadcast, subiu para ~3,4x. Meça o ritmo pela última linha do ep_words.json logo no começo (nvidia-smi mostra a placa) e avise o usuário da hora prevista. Não rode outra transcrição em paralelo: as duas disputam a placa.
- 2026-12-03 — Além da Ciência #11: o refina2.py (borda no silêncio mais próximo) puxava bordas para cima de restos do apresentador ("Claro", "É grande?") e de palavras seguintes ("As pessoas", "Então"). Revise cada borda com rms.py (volume a cada 20 ms) + ouvir.py num trecho curto que termina/começa exatamente na borda, e grave o cortes.json à mão. O conferir.py inventa palavras em silêncio ("Obrigado", "Fica cá"): quando a dúvida for só dele, confirme com ouvir.py antes de mexer.
- 2026-12-03 — Enquadramento fora de 178% (faixa de propaganda): o plan_pr.py calcula x para 178%. Para outra escala E: x = 540 - (540 - x178) × E/178, limitado a ±(1920×E/200); y = 1080×E/200 deixa o topo do vídeo no topo da tela (240% → y 1296). Script pronto: work\el_tf.py do #11. Montagem de 10 cortes em 30 fps só pelo Edit Link (create_sequence_from_clips → set_sequence_settings → duplicate_sequence clearContents → add_to_timeline_batch → set_clip_properties_batch) levou ~15 min, sem buracos.
- 2026-12-03 — Regra do usuário: **cada vídeo de episódio fica numa pasta só dele** (a pasta do vídeo é a raiz do episódio). Se chegar um vídeo solto, crie a pasta com o nome do episódio e mova o vídeo para dentro antes de preparar.
- 2026-12-03 — Painel central: o editar_cortes.ps1 APAGA a trava (.em_edicao.json) ao abrir, mesmo com outra IA viva quando o usuário força. Em teste use `-Simular`, que não mexe na trava. Para saber o número da janela de uma sessão: Win32_Process do claude.exe → processo pai (powershell). Para fotografar uma página do painel: Edge `--headless=new --screenshot=... --virtual-time-budget=8000` chamado por Start-Process -Wait (direto no PowerShell ele não grava).

- (OBSOLETO desde 2026-12-03: software pausado, o usuario assiste no PREMIERE) Lista de cortes: o usuario ASSISTE antes de aprovar, no player do Painel (botao "Assistir"), que toca os trechos de work/cortes_bruto.json ou work/cortes.json (o mais recente) direto do video do episodio, sem render. Grave a proposta nesse formato [["IGxx","titulo",[[ini,fim],...]],...] e marque a coluna Premiere do ESTADO como "proposto". As decisoes voltam como LISTA APROVADA / FORA DA LISTA + recado em work/RECADOS.md.

- 2026-12-03 — REGRA DO USUARIO: esquecer o desenvolvimento de software (Painel de Cortes, Ponte Kit, ROADMAP, docs/METODO). Voltar a trabalhar SO com os scripts do kit e os atalhos "CONTINUAR EDICAO", aprimorando os scripts aos poucos. Montar no Premiere pelo Higgsfield/Edit Link (deram resultado melhor). Os 8 cortes do #142 com trechos de minutos diferentes juntados foram REPROVADOS ("ficaram muito ruins"): siga SEMPRE o metodo Opus Clip (trecho corrido, comeca na frase-gancho) e mostre os cortes ja montados no Premiere, nunca lista ou player.

- 2026-12-03 — "Preparar pasta de cortes" (clique direito / preparar_pasta.ps1) agora cria tambem os projetos VAZIOS do Premiere (<ep>.prproj) e do After (<aep do ep.json> ou <pasta>.aep) na raiz do episodio, copiados de D:\Kit Cortes\modelos\vazio.prproj e vazio.aep. Nunca sobrescreve projeto que ja existe. Ao escrever o ep.json, use em "aep" o nome do .aep que ja esta na pasta. O video do episodio NAO vem importado: importe no Premiere na montagem (Edit Link import_media). Para refazer o modelo do After: abra o After e rode um jsx com app.newProject() + app.project.save() (o AfterFX.exe -r com o After FECHADO nao roda o script).

- 2026-12-03 — REGRA DO USUARIO: os scripts abrem os projetos sozinhos, não o usuário. `abrir_projeto.py pr` (Premiere, antes de montar) e `abrir_projeto.py ae` (After, antes do gen.py). O PowerShell devolve o título da janela no código de página do Windows: para comparar nomes com acento, ponha [Console]::OutputEncoding = UTF8 no comando.

- 2026-12-03 — REGRA DO USUARIO: "Quando nao for usar o Premiere, feche-o." Salve antes (Edit Link save_project). `abrir_projeto.py ae` ja fecha o Premiere sozinho antes de abrir o After; para fechar a mao: `abrir_projeto.py fechar pr` (fecha como no X, nunca forca).

- 2026-12-03 — REGRA DO USUARIO: toda tarefa em segundo plano (rastrear, transcrever, mascaras, gen, qa...) vem com ESTIMATIVA DE TERMINO em horario ("deve acabar por volta das 11h50"). Ao terminar, anote aqui o tempo real para calibrar as proximas. Tempos medidos: broll.py ~10 s; qa.py ~1,5 min; gen.py --run ~4-6 min (IG01 #142, 43 s); transcrever.py ~25 s para 40 s; rastrear.py ~13 min para 40 s de corte (IG01 #142, com OBS/Broadcast ligados) = ~20 s de espera por segundo de corte; sem a placa ocupada, 4 min para 28 s (IG02 #142, ~9 s por segundo). gen.py --run ~2 min para 31 s (IG02 #142).

- 2026-12-03 — IG01 do #142: o gen.py montou com "legendas 0" porque o IGxx_words.json foi regravado com json.dumps padrao (com espacos) e a leitura so aceitava {"start":60,"end":80,...} colado. gen.py e ep.py agora aceitam os dois jeitos. Ao editar o words.json a mao, grave com separators=(",", ":") e confira a linha "legendas N" do gen.py (N nunca pode ser 0 em corte com fala).

- 2026-12-03 — IG01 do #142 (QA): (1) nas cenas "ed" as linhas SE SUBSTITUEM (nao empilham): cada palavra forte precisa de ~1 s na tela antes da proxima linha ou da transicao; se a frase tem 2 partes, alongue a cena. (2) O letreiro da tela final (ctaMarquee, contorno a 8%) parece embaralhado na FOLHA reduzida ("MILITAREVIDENCIA"), mas no quadro grande (motion/qa/IGxx_*/fNN.png) esta limpo: confira o quadro grande antes de mexer.

- 2026-12-03 — METODO OPUS CLIP (estudado a pedido do usuario; fontes: help.opus.pro virality-score e auto-headline, blog opus.pro). Padrao para escolher e montar TODO corte:
  (1) NOTA em 4 criterios, 0-10 cada (o Opus da 0-99): GANCHO (os 3 primeiros segundos param a rolagem; o algoritmo decide em ~1,5 s; ideia curta e clara: afirmacao forte ou pergunta), FLUIDEZ (segue logico ate um final que satisfaz), VALOR (informacao util ou emocao para o publico do canal), TENDENCIA (assunto quente agora). Ordene pela soma e monte so os melhores. Registre a tabela em work\notas_candidatos.md (colunas Total/Gancho/Fluxo/Valor/Tendencia/Abre com).
  (2) CHAMADA NO COMECO (payoff first): copie a frase mais forte do proprio corte (2 a 7 s, ex.: "ele vai ter que morrer primeiro pra ir pra reserva") e ponha como 1o trecho; depois o corte roda inteiro (a frase aparece de novo no lugar dela). Se a 1a frase do corte ja e o gancho (pergunta forte, afirmacao chocante), nao precisa.
  (3) DURACAO-ALVO 30 a 45 s (Reels rende melhor curto; maximo 60 com a tela final). Enxugue o meio: tire explicacao repetida, "entao acredito que...", detalhes que nao mudam a ideia.
  (4) TIRAR VICIOS E PAUSAS: o plan_pr tira as pausas; tire tambem "ne, Luiz", "e...", frases repetidas e gaguejadas quando houver silencio real em volta (rms.py + ouvir.py).
  (5) NO AFTER: frase-titulo de 1 linha no comeco (o "auto headline" do Opus: da o contexto em 1 olhada) e legenda animada com a palavra-chave destacada (80% dos virais tem legenda animada).
  (6) REFAZER CORTES JA MONTADOS: nao apague as sequencias antigas (o usuario quer comparar). ANTES de mudar os tempos rode `versao.py nova IGxx` (guarda tempos, plano, id da sequencia e etapas em work\versoes\IGxx_vN.json e passa para a proxima versao). Crie a sequencia "IGxx vN - <titulo>" com duplicate_sequence da BASE 9x16 (clearContents true) e ponha o id novo no seqs.json. A chamada repetida no comeco gera clipes repetidos na montagem: e de proposito.
- 2026-12-03 — APROVADO PELO USUARIO: os 9 cortes v3 do #142 (metodo Opus Clip acima) foram aprovados: "E esse padrao que eu quero daqui pra frente." Use SEMPRE esse metodo. Unica correcao dele (IG01): tirou a chamada do comeco ("so tem um tipo de gente que nao gosta de policia", 2,6 s, dita RINDO). No IG04 a chamada tambem repete o final e ele manteve. Regra: a chamada tem que ser dita com firmeza e entendida sozinha; frase dita rindo ou em tom de piada nao serve de chamada (abra direto no trecho).

- 2026-12-05 — Superdotação (Sem Groselha #421): transcrever_ep.py de um episódio de 3 h (10780 s) levou 26 min 49 s (~6,7x), com OBS e NVIDIA Broadcast ligados. Dá para ler a transcrição PARCIAL enquanto roda (o ep_words.json cresce em tempo real) e já ir anotando candidatos. O canal põe propaganda do curso do convidado com QR code (câmera frontal) 3 vezes no episódio, e a volta da propaganda é um corte seco de câmera: confira com quadros a cada 0,5 s onde o QR some antes de fixar a borda.
- 2026-12-05 — Superdotação: tempos de referência com OBS ligado: plan_pr.py ~50 s por corte (10 cortes = 8 min 31 s); conferir.py ~2,5 min para 10 cortes. Montagem pelo Edit Link de 10 cortes (127 clipes) + enquadramento num set_clip_properties_batch só (126 itens) funcionou de primeira. Nem todo x fora do normal é erro: o plan_pr acerta o rosto do apresentador mesmo com x entre -190 e 260 (escala 178); confira só com see_frames antes de mexer.
- 2026-12-03 — IG02 do #142: a legenda de impacto (dyn.imp) se ajusta a 980 px, mas com a camera viva em zoom a 2a linha longa ("ANTES DA RESERVA", 16 letras) chegou a 18 px das bordas. Na 2a linha use ate ~12 letras (ex.: "PRIMEIRO") e meca no quadro grande (motion/qa/IGxx_*/fNN.png).

- 2026-12-03 — REGRA DO USUARIO: "Nao use fotos ja usadas em episodios anteriores." Todo B-roll de um episodio tem de ser NOVO (buscado para ele, com permissao). Nunca copie fotos/videos de Recursos\Broll ou Brolls de outro episodio. Dentro do mesmo episodio, tambem nao repita a foto de outro corte.

- 2026-12-05 — REGRA DO USUARIO: o programa "Painel de Cortes" foi DESINSTALADO (apagados o .exe e o atalho da area de trabalho; o editar_cortes.ps1 nao abre mais o painel) e a ideia de desenvolver esse software esta parada "por enquanto". Tudo o que este manual diz sobre o Painel (botoes, Aprovar/Reprovar, RECADOS pelo painel, tarefa.py pelo painel) esta OBSOLETO: trabalhe so com os scripts do kit e os atalhos "CONTINUAR EDICAO". O codigo ficou guardado em painel\ (nao apague). Se ainda existir work\RECADOS.md num episodio, leia mesmo assim.

- 2026-12-05 — Auditoria do episodio Superdotacao (pedido do usuario: "faca as melhorias do Kit"). O que deu errado e o que o kit faz agora: (1) durante uma revisao os tempos, o plano, as sequencias e o ESTADO apontavam para versoes diferentes — aprovar a sequencia errada e aprovar OUTRO corte (IG03 v1 40,2 s x v2 30,8 s): agora `versao.py` amarra cada etapa a marca dos tempos e o el_montar/conferir param com plano velho; (2) os IGxx_chk.txt eram de ANTES do plan_pr e de outra versao e pareciam validar a nova: agora `conferir.py --montado` grava `conferencia\IGxx_montado_<marca>.txt`; (3) 4 scripts locais (pal/rms/silencios/bordas) viraram `conferencia.py` no kit — a borda de entrada colada no comeco da fala aparece com `!`/`!!`: ouvir sempre (no Superdotacao, IG05/IG07/IG09/IG10 tinham `!!` e estavam certos ao ouvido); (4) `ep_words.json` tinha 172 linhas invalidas por aspas: leitor unico `ep.read_words` + `ep_words_ok.json`; (5) o reconhecedor por PALAVRA inventa fim no silencio ("Tchau, tchau" no lugar de "sabe?"): para conferir montagem use frase (`conferir.py --montado`, `ouvir.py`); (6) `abrir_projeto.py` pegava o 1o .prproj em ordem alfabetica: agora `ep.json` → `prproj`; (7) quando a IA ajusta um clipe direto no Premiere (trim/overwrite), atualize o pedaco no pr_plan.json para o plano continuar igual ao que esta montado (IG07: 8805.28 → 8805.675).

## Armadilhas já conhecidas
- O After grava os PNG do QA em segundo plano. O `qa.py` já espera por eles.
- Arquivo em uso pelo After não pode ser sobrescrito. Por isso o `gen.py` cria uma pasta de efeitos nova a cada rodada.
- O `gen.py --run` faz backup do projeto aberto, abre o `.aep` do episódio e recria a comp do zero (apaga a anterior com o mesmo nome). Depois dele, rode o `broll.py` de novo.
- Letras atrás não funcionam bem quando a cabeça está no topo do quadro (sobra pouco espaço).
- O nome do arquivo de máscara usa o t0 com 2 casas (`mask_08.95.mp4`). O `behind` e o `mascaras.py` precisam do **mesmo** t0.
- No Edit Link, `delete_sequence` e `remove_from_timeline` pedem PERMISSAO ao usuario no painel; sem resposta em ~2 min voltam "blocked_by_panel". Antes de chamar, avise: "clique em Permitir no painel do Edit Link" (2026-12-03: assim apagou as 9 sequencias antigas do #142). Para so limpar uma sequencia, use o Higgsfield (`pr_clear_sequence`).
- Durações vindas do Premiere estão no fps da sequência (o do vídeo: 29,97, 30, 60...).
- 2026-12-01 — O usuário não aprova a lista de cortes só lendo: "Para aprovar preciso assistir antes". Monte as sequências no Premiere direto (o passo 2 do FLUXO já é a revisão dele) e só mostre a lista junto com as sequências prontas.
- 2026-12-01 — Inteligência Ltda: o plano aberto da mesa tem uma faixa de anúncio no rodapé ("Tecnologia e conforto…"). Nesses planos use escala ~250% com y ~1260 (x recalculado para o rosto) para a faixa sair do quadro.
- 2026-12-01 — Os 10 cortes do #1989 (Ciberinsegurança) foram REPROVADOS ("ficaram todos ruins") e o usuário apagou as sequências. Ele pediu para refazer "se inspirando no Opus Clip". Regras novas para escolher os cortes:
  (1) levantar MUITOS candidatos (20 ou mais) e dar nota de 0 a 10 a cada um (gancho nos 3 primeiros segundos, ideia completa sozinha, valor ou choque, final forte); montar só os melhores;
  (2) preferir UM trecho CORRIDO, sem emendas de partes distantes. Emenda só para tirar pergunta, enrolação ou repetição, nunca para juntar assuntos de minutos diferentes;
  (3) começar NA frase-gancho (a 1ª frase já diz o assunto) e terminar na conclusão ou punchline, nunca no meio do raciocínio;
  (4) quem fala no corte é o convidado; a fala do apresentador só entra se for curta e necessária;
  (5) tirar pausas, "é…", "hã" e frases repetidas para o ritmo ficar rápido.
- 2026-12-01 — APROVADO: a versão 2 do #1989 feita no jeito Opus Clip (muitos candidatos com nota, trechos corridos, começo na frase-gancho, final na conclusão) foi aprovada: "Agora sim os cortes ficaram bons". 8 de 10 aprovados; reprovou IG07 (hacker apagou a luz de 600 mil, começa com pergunta do apresentador) e IG08 (golpe de voz com IA, começa com pergunta do público). Mantenha esse método como padrão para escolher os cortes.
- 2026-12-01 — IG01 do #1989: "o nome está muito no rosto dele". O selo em y 1090 caía sobre boca e queixo (rosto grande no Inteligência Ltda). Agora a cfg tem `tagY` (usado 1510: no peito, abaixo da legenda) e cada selo aceita y próprio (5º item). Em B-roll "split", ponha o selo da pessoa da foto DENTRO da foto (y ~420) e faça ele sair junto com a foto. Confira o selo no QA sempre.
- 2026-12-01 — IG01 do #1989 (versão dinâmica 1) foi mandado REFAZER com a referência do Finch. Faltavam OBJETOS que surgem e se transformam (cadeado que abre, moeda que racha), carimbos, lista/infográfico, setas e transições variadas, e o Daniel ficava parado sem nada por cima em vários trechos. Todo corte precisa de 4 a 6 objetos, ao menos 1 infográfico e 4 transições diferentes; quem fala sem nada por cima fica abaixo de 15 %.
- 2026-12-01 — IG01 do #1989 v2: o B-roll que tapa o plano do apresentador tem de cobrir o plano INTEIRO. O rastreado fica ~0,2 s deslocado em relação ao XML: ache as trocas de câmera no próprio rastreado (ffmpeg select=gt(scene,0.3)) antes de fixar t0/t1. Carimbo e etiqueta que repetem a palavra da legenda escondem a legenda (o gen.py já faz isso nos carimbos e nas listas).
- 2026-12-01 — IG01 do #1989 v3 (crítica de direção de arte aplicada): objetos = FOTO REAL recortada (não emoji), ao LADO da cabeça (cantos de cima, no fundo) ou embaixo no peito, nunca na testa; entradas variadas (drop/flip/scan/slide) e saída voando; zoom da câmera no máximo 112 (dx ≤ (escala-100)×5,4); B-roll recebe a cor de cinema (broll entra abaixo de "DYN calor"); faixa do topo fica acima do desfoque da lista; paleta fixa preto/papel/laranja/vermelho (tela final preta: palette navy/ink); uma fonte de impacto (dyn.impFont "Anton-Regular"); telas de papel com textY ~760; transição círculo começa ~0,3 s ANTES da cena para não sobrar quadro branco vazio. Recorte de objeto: o rembg só tem o modelo de pessoa; recorte pela cor do fundo (fundo liso) ou polígono à mão (metal cromado em fundo branco). Comentário // dentro do broll_modelo.jsx quebra o script (é tudo em uma linha): use /* */.
- 2026-12-01 — #1989: objetos 3D de verdade (glTF Poly Haven + HDRI, renderizador Advanced 3D) funcionam numa comp de teste vazia, mas o After 2027 desta máquina FECHOU SOZINHO duas vezes com o 3D na comp do corte (inclusive em precomp, ao gerar os quadros do QA). Não use obj3d nesta máquina; use objeto em foto real recortada (dyn.objs). Código e modelos ficam no kit (dyn.obj3d, Recursos/3D) para uma máquina com placa de vídeo mais forte.
