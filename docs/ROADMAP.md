# ROADMAP do Kit Cortes
Prioridade = o que mais corta tempo de entrega ou sobe a qualidade dos cortes. O usuário decide a ordem; a IA faz um item por vez (ver `docs/METODO.md`).
O Painel (aba Software) lê este arquivo: fases são títulos `## Fase`, itens são linhas `- [ ]` / `- [x]`, e o tempo estimado vai entre `(~ )`.

Para continuar o Preparar Cortes, leia o [estado da entrega](continuar_codex.md).

## Fase 0 — Fundação (método Akita) · meta 2026-12-03
- [x] Painel de progresso de todos os episódios (.exe) (~2 h)
- [x] Painel vira central: abrir Claude/Codex, aprovar/reprovar, recados, regras, etapas com um clique (~3 h)
- [x] Versionar o kit no git e tirar as cópias .bak (~15 min)
- [x] Documentos: METODO, ARQUITETURA (mapa mental), ROADMAP, decisões (~40 min)
- [x] Testes automáticos + esteira `testes/ci.py` + pre-commit (~1 h)
- [x] Aba Software no painel: ROADMAP com barras + botão "Desenvolver o próximo item" (~1 h)

## Fase 1 — Ponte Adobe própria (sem Edit Link/Higgsfield) · meta 2026-12-05
- [x] Experimento: biblioteca `pr_lib.jsx` (hoje `ponte/host/kit.jsx`) testada no Premiere aberto (somente leitura: versão, sequências, clipes, enquadramento) (~1 h)
- [x] Extensão CEP "Ponte Kit" (servidor local + token) para Premiere, instalada por usuário (~2 h)
- [x] Cliente `scripts/ponte.py` + luz "Ponte" no painel (testado no Premiere 2027 real) (~1 h)
- [x] Montar cortes no Premiere pela Ponte (importar, sequência 1080x1920, trechos em quadros exatos): `montar_ponte.py`, provado numa cópia em 2026-12-05 (decisão 0003); falta trocar o `el_montar.py` no manual (~3 h)
- [x] Enquadrar pela Ponte (escala/posição por clipe) junto com a montagem: `kit_montar` (2026-12-05) (~1 h)
- [ ] Exportar XML do corte aprovado e quadros PNG para conferência pela Ponte (~1 h)
- [ ] Ponte no After (resposta direta no lugar de `AfterFX -r` + esperar log) (~2 h)
- [ ] Manual sem Edit Link/Higgsfield (ficam só de reserva) (~30 min)

## Fase 2 — Montagem e aprovação no painel · meta 2026-12-10
- [x] Lista de cortes proposta no painel: player que toca cada corte do vídeo do episódio (sem render), texto, duração; aprovar/tirar/recado (~1 h)
- [x] Botões "Continuar no Claude Code" / "Continuar no Codex Desktop" com pedido do estado real (corte, versão, rodando, próximo passo): `scripts/chat.py`, testado ao vivo em 2026-12-05 (~1 h)
- [x] Reconhecer o episódio (vídeo, fps, áudio, projeto; pergunta e guarda) + perfis de cliente: `midia.py`, `perfis/`, provado também a 29,97 no #142 (decisão 0004) (~2 h)
- [x] Preparar Cortes por etapas e retomar após interrupção pela linha de comando. Validado no #142 e no Superdotação (decisão 0005).
- [x] Janela do Preparar Cortes com seleção de pasta e perfil, andamento, aprovação da lista, recados e acesso aos chats (decisão 0006).
- [x] Empacotar o Preparar Cortes como `.exe` e testar fora da pasta do código: lançador que abre a janela do kit (decisão 0007).
- [x] Caça a falhas da janela e da lista da IA: vídeo/work/disco/kit na escolha da pasta, lista quebrada ou errada volta para a IA (2026-12-05).
- [ ] Botão "Montar no Premiere os cortes aprovados" (refina → conferir → plan_pr → Ponte) (~2 h)
- [ ] Botão "Levar ao After" por corte, encadeando XML → reframe → rastrear → transcrever (~2 h)
- [ ] Ouvir/ver uma emenda no player com ajuste fino da borda (arrastar início/fim) (~2 h)

## Fase 3 — Qualidade automática · meta 2026-12-17
- [ ] Bordas automáticas confiáveis (volume + transcrição) com relatório "emendas suspeitas" (~3 h)
- [ ] QA automático nas folhas: letras atrás do rosto, texto cortado na borda, B-roll de baixa resolução, tela parada > 3 s (~4 h)
- [ ] Nota do gancho (primeiros 3 s) e sugestões de corte morto (~2 h)

## Fase 4 — Entrega e negócio · meta 2026-12-24
- [ ] Fila de render preparada (o usuário só aperta) + pasta de entrega por cliente (~2 h)
- [ ] Legenda do post, capa e hashtags num clique (~2 h)
- [ ] Clientes e projetos: preço por corte, prazo, status de entrega e pagamento (~3 h)
- [ ] Tempo gasto por etapa e por corte (dos registros de tarefas e do DIÁRIO) → custo e lucro por trabalho (~2 h)

## Fase 5 — Memória e aprendizado · contínuo
- [ ] Busca em todos os DIÁRIOS, Aprendizados e decisões (índice local) (~2 h)
- [ ] Desempenho dos cortes postados (views/retenção informados pelo usuário) ligado ao estilo usado, para aprender o que funciona (~3 h)
