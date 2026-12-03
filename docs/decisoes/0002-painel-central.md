# 0002 — Painel de Cortes como central única da edição
Data: 2026-12-03 · Situação: APROVADA pelo usuário

## Contexto
A edição era disparada por atalhos .bat/PowerShell por episódio, pela IA no terminal e por um painel só de leitura. O usuário quer ganhar tempo com tudo num só programa, que também seja ferramenta da IA e que se desenvolva usando a si mesmo.

## Decisão
- `Painel de Cortes.exe` (Python http.server + página HTML numa janela do Edge em modo app, porta 8766) é a interface única.
- O .exe roda o `painel/painel_todos.py` e o `.html` da pasta do kit quando existem: melhorias valem sem gerar o .exe de novo.
- Abrir a IA reaproveita o `editar_cortes.ps1` (parâmetros `-Tarefa -Corte -Recado -Direto -Simular`), para não duplicar a lógica do pedido.
- Toda etapa demorada roda por `scripts/tarefa.py` (registro em `work/tarefas/`, linha no DIÁRIO), seja disparada pelo usuário ou pela IA.
- Decisões do usuário (aprovar/reprovar, recados, regras) ficam em arquivos do episódio que a IA já lê (ESTADO, DIÁRIO, RECADOS) e no `AGENTS.md`.
- A aba **Software** do painel mostra o ROADMAP e abre a IA no kit para fazer o próximo item.

## Segurança
Servidor só em 127.0.0.1. Ações (POST) exigem o token da página e a origem localhost. Imagens só de dentro da pasta do episódio.
