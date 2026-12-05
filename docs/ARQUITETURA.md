# Arquitetura do Kit Cortes
Objetivo do negócio: **entregar cortes verticais de podcast (Reels/TikTok, até 60 s) com motion graphics de alta qualidade, cada vez mais rápido, para lucrar com edição.** Toda peça do software existe para isso.

## Mapa mental
```mermaid
mindmap
  root((Kit Cortes))
    Interface
      Painel de Cortes.exe
        Episodios e progresso
        Botoes da IA
        Etapas com um clique
        Aprovar e reprovar
        Recados e regras
        Aba Software
    IA
      Claude e Codex
      editar_cortes.ps1
      AGENTS.md manual e Aprendizados
      claude_papel.md
      hooks lembrete do ESTADO
    Pipeline
      Episodio
        transcrever_ep
        folhas_ep
      Escolha dos cortes
        refina e conferir
        ouvir e rms
      Premiere
        plan_pr
        montagem e enquadramento
        xml_reframe
      After
        rastrear
        transcrever
        mascaras
        gen e cfg
        broll
        qa
    Ponte Adobe
      After via run_jsx.sh
      Premiere via Edit Link HOJE
      Ponte Kit propria FASE 1
    Motion
      main.jsx
      dinamico.jsx
      editorial.jsx
      broll_modelo.jsx
      ae_lib.jsx
    Dados do episodio
      ESTADO DIARIO RECADOS
      ep.json cortes.json
      motion cfg words broll
      tarefas
    Qualidade e metodo
      testes e ci.py
      git
      docs decisoes
      ROADMAP
```

## Camadas (de cima para baixo; cada uma só chama a de baixo)
| Camada | O que é | Arquivos |
|---|---|---|
| 1. Interface | Painel de Cortes (usuário e IA) | `painel/painel_todos.py`, `painel/painel_todos.html`, `Painel de Cortes.exe` |
| 2. Orquestração | Abrir a IA com o pedido certo; rodar etapas rastreáveis | `editar_cortes.ps1`, `scripts/tarefa.py`, `claude_papel.md`, `claude_settings.json`, `hooks/` |
| 3. Conhecimento | Manual, estilo, regras aprendidas, exemplos | `AGENTS.md`, `exemplos/`, `referencias/`, `docs/` |
| 4. Pipeline | Um script por etapa, rodado de `<episódio>\work` | `scripts/*.py` (ver tabela abaixo) |
| 5. Motion | Bibliotecas ExtendScript que montam a comp no After | `scripts/main.jsx`, `dinamico.jsx`, `editorial.jsx`, `broll_modelo.jsx`, `ae_lib.jsx` |
| 6. Ponte Adobe | Como o kit manda ordens ao Premiere e ao After | `scripts/run_jsx.sh` (After), Edit Link (Premiere, hoje), `ponte/` + `scripts/ponte.py` (Fase 1) |
| 7. Dados | Tudo do episódio fica na pasta dele | `<ep>\work\...`, `Rastreados\`, `Recursos\`, `Cortes\` |

## Pipeline (etapa → script → entrada → saída)
| Etapa | Script | Lê | Grava |
|---|---|---|---|
| 1a Transcrever episódio | `transcrever_ep.py` | vídeo (`ep.json` source) | `work/ep_words.json`, `ep_t20.txt` |
| 1a' Folhas do episódio | `folhas_ep.py` | vídeo | `work/analise/ep_folhaNN.jpg` |
| 1c Bordas | `refina.py` (+ `rms`/`ouvir` à mão) | `cortes_bruto.json` | `cortes.json` |
| 1d Conferir emendas | `conferir.py` | `cortes.json` | `IGxx_chk.txt` |
| 1e Enquadramento | `plan_pr.py` | `cortes.json` | `pr_plan.json` |
| 1f Montar no Premiere | Edit Link → **Ponte Kit** | `pr_plan.json` | sequências IGxx |
| 3a Ler corte aprovado | `xml_reframe.py` | `IGxx_revisado.xml` | `reframe_IGxx.json` |
| 3b Rastrear rosto | `rastrear.py` | `reframe_IGxx.json` | `Rastreados/IGxx rastreado - *.mp4` |
| 3c Transcrever corte | `transcrever.py` | rastreado | `motion/IGxx_words.json` |
| 3d Recortar pessoa | `mascaras.py` → `mask.py` | rastreado + `behind` da cfg | `Recursos/Mascaras/IGxx/` |
| 3e Roteiro | (a IA escreve) | words + manual | `motion/IGxx_cfg.json` |
| 3f Comp no After | `gen.py --run` (+ `gen_audio.py`) | cfg + words | `motion/IGxx_build.jsx`, comp no .aep |
| 4 B-roll | `broll.py` | `motion/IGxx_broll.json` | camadas na comp |
| 5 Conferência | `qa.py` | comp | `motion/qa/IGxx_folhaNN.jpg` |
| 6 Render | **o usuário** | — | `Cortes/` |

## Contratos que não podem quebrar
- Tabela `## Cortes` do `work/ESTADO.md`: 1ª coluna `IGxx` e colunas Premiere/After/B-roll/QA/Render. O painel lê esta tabela e o botão Aprovar/Reprovar escreve na coluna Premiere.
- `work/RECADOS.md`: linhas `- [ ]` (aberto) e `- [x]` (cumprido).
- `work/tarefas/<id>.json`: `{id, nome, corte, cmd, inicio, fim, status, codigo, pid, tarefa_pid, log}`, com status `rodando|ok|erro|cancelada|interrompida`.
- Scripts do pipeline rodam com `cwd = <ep>\work` e acham o episódio por `work/ep.json`.

## Armadilhas do software (cada obstáculo vira uma linha)
- O git desta máquina tem `core.autocrlf=true` global. No kit está desligado (`.gitattributes: * -text`), porque `run_jsx.sh` e os .jsx não podem ser convertidos.
- `editar_cortes.ps1` apaga a trava `.em_edicao.json` ao abrir. Em teste use `-Simular`, e com `KIT_TESTE=1` ele também não grava `painel/episodio_atual.txt`.
- PyInstaller: `--add-data` e `--icon` são relativos ao `--specpath`. Use caminhos absolutos.
- Edge em modo app: se já houver janela do mesmo perfil, o `Popen` volta na hora. O painel espera o `lockfile` do perfil sumir antes de desligar.
- Edge headless para fotografar o painel: rode com `Start-Process -Wait` (chamado direto no PowerShell, não grava o png).
- Não há pytest nesta máquina, e não se instala nada sem permissão: os testes usam `unittest` (biblioteca padrão).
- Edit Link: o comando livre (`execute_extendscript`) pede confirmação no painel dele dentro do Premiere, e se o usuário não aceitar volta "recusou o comando livre" (2026-12-03). Não insistir. Testar a biblioteca `pr_lib.jsx` só com o OK do usuário ou pela Ponte Kit.
- Premiere (Ponte): `app.project.sequences` NAO esta em ordem de criacao; depois de `clone()` ache a copia pelo id novo (decisao 0003). Toda escrita confere `app.project.path` antes.
- Premiere nao abre projeto com espaco no nome por `Start-Process exe "<projeto>"`; abra pela associacao do Windows (`os.startfile`/`Invoke-Item`).
- Ponte: funcoes carregadas por `$.evalFile` dentro do `/eval` ficam no escopo da chamada; `ponte.py recarregar` as poe no `$.global`.
- **Links `claude://code/new` e `codex://threads/new` ENVIAM o pedido sozinhos** (testado 2026-12-05). Não existe "rascunho para conferir": monte o pedido certo antes de abrir (`scripts/chat.py`). O Codex Desktop aparece no Windows como `ChatGPT.exe`.
- **fps do vídeo x fps da sequência:** a montagem usa ticks inteiros do fps do VÍDEO (29,97 = 8.475.667.200 ticks por quadro). Se a BASE 9x16 do projeto estiver em outro fps, os quadros não batem: o `montar_ponte.py` para antes de pôr os pedaços (`checar_sequencia`).
- **Interrupção entre montagem e registro:** a sequência pode já ter clipes antes de `montado` aparecer em `versoes.json`. Na retomada, `montar_ponte.py` confere a sequência existente pelo nome da versão. Só depois de validar os clipes salva o projeto, atualiza `seqs.json` e grava as etapas juntas. Se houver divergência, para e preserva a sequência.
- **Trava do Preparar Cortes:** o Windows libera a trava de `preparar.lock` quando o processo termina. Em uma saída normal, o arquivo fica vazio. Apagar o arquivo a cada saída permitiria que duas execuções segurassem travas diferentes para o mesmo episódio.
- **Refinamento de uma lista revisada:** `refina.py --saida` grava separadamente dos tempos em uso. `preparar.py` combina o resultado com os ajustes manuais antes de substituir `cortes.json`.
- **Conferências de cópias:** o identificador salvo num relatório da Ponte pertence ao projeto que foi aberto para o teste. `preparar.py` só compara o relatório com a sequência quando o caminho do projeto coincide.
- **Preparar Cortes.exe** (`scripts/lancador_preparar.py`, gerado por `scripts/empacotar_preparar.py`) só abre a janela do kit com o Python de verdade, nunca a leva empacotada: dentro do .exe, `sys.executable` é o próprio .exe e o preparo não conseguiria rodar os outros scripts (decisão 0007).
- **Janela aberta pelo .exe sem console** nascia minimizada e, restaurada, ficava preta sem botões. O lançador passa `STARTUPINFO` com `SW_SHOWNORMAL` ao abrir a janela.
- **Pasta do episódio** passa sempre por `preparar.pasta_do_episodio` (janela e linha de comando): vídeo, projeto ou `work` arrastados levam à raiz do episódio; disco inteiro e pasta do kit são recusados. Antes, o preparo criava `work` dentro deles.
- **Lista da IA** (`cortes_bruto.json`) passa por `preparar.ler_bruto` antes da aprovação: arquivo quebrado, vazio, nome fora de IGxx, corte repetido e tempo inválido ou além da duração voltam para a IA com o problema escrito. **Trechos repetidos ou fora de ordem são válidos**: a chamada do método Opus Clip repete a frase-gancho no começo.
- **Janela do Preparar Cortes:** `ABRIR PREPARAR CORTES.bat` abre `scripts/janela_preparar.py`. A janela consulta os arquivos do episódio e inicia `preparar.py` como processo separado. `scripts/soltar_pasta.py` integra o arrasto de pastas do Explorador ao Tk. [Documentação do Windows](https://learn.microsoft.com/pt-br/windows/win32/api/shellapi/nf-shellapi-dragacceptfiles)
