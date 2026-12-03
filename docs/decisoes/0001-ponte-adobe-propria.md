# 0001 — Ponte própria com a Adobe (sem Edit Link e sem Higgsfield)
Data: 2026-12-03 · Situação: APROVADA; leitura VALIDADA no Premiere 2027 real (08:15). Escrita (montar e enquadrar) é o próximo item

## Contexto
- **After Effects** já tem ponte própria: `scripts/run_jsx.sh` executa um .jsx no After aberto (`AfterFX.exe -r arquivo.jsx`) e espera o arquivo de log. Funciona, mas é lento (abre um processo por chamada e espera o log por arquivo) e não devolve resposta direta.
- **Premiere** depende de terceiros: Edit Link (brainstorm.academy) para montar, enquadrar, exportar XML e ver quadros, e Higgsfield para montar e limpar. Se eles mudarem, saírem do ar ou cobrarem, a entrega para.
- Máquina: Premiere Pro 2027 (27.0) e After Effects 2027. Extensões CEP continuam carregando (o próprio Edit Link é CEP, CSXS 11). `PlayerDebugMode=1` já está ligado para CSXS 9 a 14, então extensão sem assinatura carrega.

## Decisão
Criar a extensão **"Ponte Kit"** (CEP, Node ligado) para Premiere e After:
- Abre um servidor só local (127.0.0.1, porta 8770 no Premiere e 8771 no After), com token gravado em `%LOCALAPPDATA%\PainelCortes\ponte_token.txt`.
- `POST /eval` executa ExtendScript no programa e devolve o resultado em JSON. `GET /ping` diz versão e projeto.
- Uma biblioteca nossa de funções carregada na extensão (`ponte/host/pr_lib.jsx`): importar mídia, criar sequência vertical, montar trechos com quadros exatos, enquadrar (escala e posição), exportar XML, exportar quadro PNG e listar sequências e clipes.
- Cliente Python `scripts/ponte.py`, usado pelos scripts do kit, pelo Painel e pela IA.
- Instalação por usuário, sem administrador, em `%APPDATA%\Adobe\CEP\extensions\kit.ponte` (cópia de `D:\Kit Cortes\ponte`).

## Alternativas descartadas
- **Só FCP XML para importar à mão**: depende de um clique do usuário a cada montagem e não enquadra depois.
- **UXP**: é o futuro da Adobe, mas no Premiere a API ainda é parcial e não roda Node com servidor. Reavaliar quando a Adobe desligar o ExtendScript.
- **Continuar com Edit Link**: risco de dependência, como dito acima. Ele fica como reserva até a Ponte cobrir tudo.

## Riscos
- A Adobe pode desligar CEP/ExtendScript numa versão futura. A biblioteca fica isolada em `pr_lib.jsx` para facilitar a troca por UXP.
- O Premiere precisa ser reiniciado uma vez para carregar a extensão nova.
