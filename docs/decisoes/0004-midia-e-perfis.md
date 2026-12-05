# 0004 — Reconhecer o episódio e perfis de cliente
Data: 2026-12-05 · Situação: FEITO (incremento 2 do programa "Preparar Cortes")

## Pergunta
Como o programa sabe, sozinho, qual é o vídeo, o projeto, o fps e o estilo do cliente, sem a IA "descobrir" a cada episódio?

## Decisão
**`scripts/midia.py`** reconhece a raiz do episódio:
- vídeos, `.prproj` e `.aep`;
- pelo ffprobe: resolução, fps exato em fração (30000/1001), fps variável, duração e faixas de áudio.

O resultado separa três coisas:
- **dúvidas** (perguntas com opções): mais de um vídeo, mais de um projeto, mais de uma faixa de áudio;
- **faltando**: sem vídeo, sem projeto, sem áudio;
- **avisos**: fps variável, fps incomum, vídeo fora de 1920x1080. Nesses casos o enquadramento automático precisa de conferência.

As respostas vão para `ep.json` → `escolhas` e não são perguntadas de novo. A faixa de áudio escolhida é usada na transcrição, no `ouvir.py`, na `conferencia.py` e no `conferir.py`.

**`perfis/*.json` + `scripts/perfil.py`**:
- O `padrao.json` tem tudo. Cada cliente guarda só o que muda e o resto é herdado.
- Campos: paleta, fontes, legenda, rodapé com `{ep}`/`{titulo}`, tela final, quantidade e duração dos cortes, e orientação sobre vinhetas, anúncios/QR e outros cuidados.
- Perfis criados a partir dos episódios e das regras aprendidas: padrão, Assego, Além da Ciência, Inteligência Ltda e Sem Groselha.
- `procurar` sugere o perfil pelo nome da pasta (inclusive a pasta-mãe, ex.: "Podcast assego\#141").
- `midia.py --gravar` aplica o perfil no ep.json **sem trocar o que o episódio já tem** (travas, cores ajustadas, rodapé).
- O pedido do chat (`chat.py`) leva o resumo do perfil e os avisos do vídeo.

**`montar_ponte.py`** agora PARA antes de montar quando:
- o vídeo não é 1920x1080 ou tem fps variável;
- a sequência criada a partir da BASE 9x16 não tem o fps do vídeo ou não é 1080x1920.

## Provas (2026-12-05)
- **5 episódios reais do disco reconhecidos, só lendo:**
  - Superdotação 30, Assego #141 29,97, Inteligência Ltda 30, Snider Cast 30, Além da Ciência 30.
  - O #141 não tem projeto na raiz, e isso foi apontado.
- **Segundo episódio com outro fps, no Premiere real:**
  - O IG01 do #142 (29,97) foi montado numa CÓPIA (`#142\work\teste_montagem\TesteMontagem142.prproj`): 10 pedaços, 1193 quadros, conferido e salvo.
  - Saiu **idêntico, quadro a quadro e no enquadramento, ao "IG01 v3"** que o Edit Link tinha montado.
  - O projeto oficial do #142 não foi tocado.
- **Testes:** `testes/test_midia_perfil.py` (16 testes), incluindo um vídeo gerado na hora a 29,97 com duas faixas de áudio.

## Ainda não
- Enquadrar vídeo que não é 1920x1080 (4K, 720p): hoje para e pede conferência.
- Converter fps variável.
- Usar `telaFinal` e `cortes` do perfil na tela do programa (por enquanto vão no pedido da IA).
