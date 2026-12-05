# 0003 — Montar no Premiere fora do chat (prova para o programa "Preparar Cortes")
Data: 2026-12-05 · Situação: PROVA FEITA numa cópia do projeto do episódio Superdotação; aguarda o usuário escolher o caminho

## Pergunta
O programa (.exe) consegue, sem uma sessão de IA aberta, importar a mídia, criar a sequência vertical, pôr os trechos em quadros exatos, enquadrar, salvar e ler a montagem de volta?

## Resultado
**Sim, pela Ponte Kit** (`ponte/host/kit.jsx` + `scripts/montar_ponte.py`):
- Funções novas na biblioteca: `kit_importar`, `kit_sequencia`, `kit_montar`, `kit_salvar` e `kit_montagem` (leitura em quadros).
- Tempo em ticks inteiros do fps do vídeo (30 fps = 8.467.200.000 ticks por quadro). Não precisa do truque de 1/4 de quadro.
- Toda escrita confere antes que o projeto aberto é o esperado (`app.project.path`).
- O IG03 v2 e o IG01 foram montados na cópia `work/teste_montagem/TesteMontagemKit2.prproj` em ~7 s os dois.
- A leitura de volta conferiu 8/9 pedaços, sem buraco, com entrada e saída exatas, áudio igual ao vídeo e escala 178 com o x do plano.
- Saiu **idêntico, quadro a quadro, à montagem que o Edit Link tinha feito**.
- O projeto salvo no disco tem as duas sequências.
- **IG01:** o primeiro quadro da montagem é o 28086, sem QR (o 28085 ainda tem QR).
- **Segunda tentativa:** é barrada ("já existe e tem 16 clipes"), sem duplicar.
- Não precisa reiniciar o Premiere: `ponte.py recarregar pr` põe as funções novas no `$.global`.

**Também possível: o Edit Link direto** (`scripts/edit_link.py`):
- O conector do Edit Link para o Claude é só um repassador. Ele lê `%APPDATA%\Plugins Brainstorm\Edit Link\connection.json` (porta + chave local) e manda MCP por HTTP para `127.0.0.1:47821/mcp`.
- O cliente do kit faz o mesmo, sem copiar nem imprimir a chave.
- Limite: só responde com o **painel Edit Link aberto** no Premiere. A Ponte Kit liga sozinha, porque é uma extensão escondida que inicia junto com o programa.
- Ainda não testado ao vivo: o painel estava fechado.

## Recomendação
- **Montar e enquadrar:** pela Ponte Kit (é nossa, liga sozinha, já provada).
- **Edit Link:** fica de reserva para o que a Ponte ainda não faz (ver quadros e transcrever a sequência), chamado pelo `edit_link.py` quando o painel estiver aberto.

## Botões do chat (Claude Code e Codex Desktop) — TESTADO AO VIVO
- `scripts/chat.py claude|codex <episodio> [--corte IGxx] [--pedido "..."] [--simular]` monta o pedido a partir do estado real:
  - corte e pedido do usuário;
  - versão de cada corte (`versao.py status`);
  - o que está rodando (`work/tarefas`, trava de sessão);
  - PROXIMO PASSO do ESTADO;
  - com um corte pedido, o roteiro de ajuste com os mesmos comandos do programa (`versao.py nova` → cortes.json → `plan_pr.py` → `montar_ponte.py` → `conferir.py --montado` → `versao.py marcar` → ESTADO/DIARIO).
- Ele abre pelo módulo único `claude_desktop.ps1` (`Open-ClaudeDesktop` / `Open-CodexDesktop`). O pedido vai por variável de ambiente, sem passar pela linha de comando.
- Ao abrir de verdade, grava uma linha "(Programa) Abriu o …" no DIARIO.
- O Codex usa `codex://threads/new?path=<pasta>&prompt=<pedido>`.
- Teste de 2026-12-05 numa pasta com acento e espaço ("Teste Kit ação e espaço"):
  - **Codex Desktop:** abriu na pasta certa (cwd conferido na sessão gravada em `~/.codex/sessions`) e **ENVIOU o pedido sozinho**: já respondeu "ok".
  - **Claude Desktop:** abriu a sessão na pasta certa (`list_sessions`) e **também ENVIOU sozinho** (a sessão foi de "trabalhando" para "parada" em 7 s).
  - **Consequência:** nenhum dos dois precisa de Enter. O programa avisa "o pedido já foi enviado" e o pedido tem de estar certo ANTES de abrir.
- O lançador `editar_cortes.ps1` e os `.bat` "CONTINUAR EDICAO - Codex/Claude" agora abrem os dois apps Desktop. Conferido com `-SoPreparar` e `-Simular` numa pasta com acento.

## Armadilhas encontradas
- **Ordem das sequências:** `app.project.sequences` NÃO está em ordem de criação. Depois de `clone()`, ache a cópia pelo id que não existia antes. A primeira versão pegou "a última", renomeou e esvaziou outra sequência. Isso aconteceu só na cópia de teste. Agora o `montar_ponte.py` também tira uma foto das sequências antes e depois e para se outra mudou.
- **Abrir projeto com espaço no nome:** `Start-Process "Adobe Premiere Pro.exe" "<projeto com espaço no nome>"` falha ("file path does not exist"). Abrir pela associação do Windows (`Invoke-Item` / `os.startfile`) funciona.
- **Nome do Codex no Windows:** o app Codex Desktop roda como `ChatGPT.exe` (pacote OpenAI.Codex) e aparece como "ChatGPT" na lista de programas. O `codex.exe` que roda junto é o motor, não a janela.
- **Escopo do `$.evalFile`:** dentro do `/eval` da Ponte, as funções carregadas pelo `$.evalFile` ficam presas no escopo daquela chamada. É preciso pô-las no `$.global`.
