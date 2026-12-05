# Melhorias do Kit Cortes — 2026-12-05

Feitas a pedido do usuário, a partir da auditoria do episódio Superdotação. Testadas nesse episódio, sem mexer no Premiere e sem mudar nenhum corte.

## O que mudou

| Problema da auditoria | O que o kit faz agora | Onde |
|---|---|---|
| Os tempos, o plano, as sequências e o ESTADO podiam apontar para versões diferentes de um corte | Cada corte tem uma versão. Cada etapa guarda a "marca" dos tempos. Se um tempo muda, as etapas antigas aparecem desatualizadas. Um corte só aparece "PRONTO PARA ASSISTIR" quando plano, lote, montagem, conferência e projeto salvo são da mesma versão | `scripts/versao.py`, `work/versoes.json`, `work/versoes/IGxx_vN.json` |
| Montar duas vezes duplicava os clipes; montar com um plano velho passava sem aviso | A geração da montagem para nos dois casos (`--forcar` só serve para uma sequência vazia nova) | `scripts/el_montar.py` |
| A conferência antiga ouvia os trechos antes de as pausas serem tiradas, e uma conferência velha parecia validar a versão nova | Nova conferência da montagem: os pedaços exatos da sequência, transcritos por frase, com cada emenda ouvida sozinha e a marca da versão no nome do arquivo | `scripts/conferir.py IGxx --montado` → `work/conferencia/` |
| A transcrição tinha 172 linhas com defeito (aspas) | Um único leitor recupera todas e tira as aspas soltas. Uma cópia normalizada é gravada ao lado (o original fica) | `scripts/ep.py` (`read_words`, `normalizar`), `ep_words_ok.json` |
| 4 ferramentas soltas na pasta do episódio (pal, rms, silencios, bordas) | Uma ferramenta só no kit: medir, pausas (com o meio), palavras (inclui a que já estava sendo falada) e emendas (antes e depois da borda separados, tempo no episódio e no corte). Avisa quando o trecho é inválido e funciona mesmo sem o áudio grande | `scripts/conferencia.py` (`palavras.py` virou atalho dela) |
| O acerto automático das bordas não registrava o quanto cada borda andou e podia mexer numa borda escolhida no quadro exato | Registro de cada borda em `work/refina.log`, com aviso quando andou mais de 0,2 s. Bordas travadas no `ep.json` → `"travas"` não se movem | `scripts/refina.py` |
| O plano centralizava a imagem em silêncio quando não achava a pessoa | Marca esses planos com "conf: baixa" e lista os trechos para conferir | `scripts/plan_pr.py` |
| Abrir o projeto pegava o primeiro .prproj em ordem alfabética | Usa o `ep.json` → `"prproj"`. Sem essa chave, usa o único projeto que houver e grava a chave. Se houver mais de um, para e pede para escolher | `scripts/abrir_projeto.py`, `exemplos/ep.json` |
| O manual citava 29,97 fps como regra e o Painel no meio do texto | Avisos no topo (Painel desinstalado, fps vem do vídeo, regra da versão). Novo passo 1h (conferir a montagem e marcar a versão). Passos 1a a 1f atualizados e uma linha nos Aprendizados | `AGENTS.md` |

Testes: 13 testes novos (`testes/test_conferencia_versao.py`). A esteira completa do kit ficou verde, com 56 testes.

## Provas no episódio Superdotação
- **Mesmo resultado nas medições:** a ferramenta nova dá números idênticos aos das 4 ferramentas antigas e funciona sem o áudio grande (extrai direto do vídeo).
- **Plano refeito igual ao montado:** o plano do IG10 e do IG04 gerado de novo saiu idêntico ao que está montado no Premiere, sem nenhum plano com rosto incerto.
- **Trava do IG01:** a entrada do IG01, no quadro em que o QR some (936,19), ficou travada. O acerto automático, que antes puxaria a entrada do IG10 de volta para dentro do "porque o", agora avisa "andou muito: conferir".
- **Emendas coladas na fala:** as 5 emendas que começam colado na fala (IG05, IG07, IG09 duas vezes, IG10) foram ouvidas uma a uma. Estão todas certas.
- **Proteções testadas numa cópia:** montar de novo é barrado, o tempo mudado aparece desatualizado e uma versão nova arquiva a anterior.
- **Conferência da montagem nos 10 cortes:** os arquivos estão em `work/conferencia/`. A primeira frase, a última frase e as emendas batem com o que foi ouvido na revisão. Os finais inventados pelo reconhecedor ("se inscreva no canal", "tchau") agora são retirados das emendas. A primeira palavra às vezes sai trocada (IG02 sem o "O"); ouvida isolada, está inteira.
- **IG03 v2 conferido montado:** começa em "Recebo um laudo e dá vontade de jogar no lixo" e termina em "...pagou cinco mil reais, sabe?".
- **Versões registradas:** os 10 cortes estão como PRONTO PARA ASSISTIR (IG01/IG08 v1, os outros v2). As v1 ficaram guardadas em `work/versoes/`.
- **Plano do IG07 acertado:** o último pedaço agora começa em 8805,675, igual ao que foi ajustado à mão no Premiere.

## O que NÃO foi feito
- **Atalho do Codex:** continua abrindo no terminal. Aguardo o usuário dizer se quer o app do Codex.
- **Commit no kit:** nada foi gravado no histórico do kit. Aguardo o pedido do usuário.
- **Limpeza:** o áudio grande (~329 MB) e os 4 scripts locais ficaram na pasta do episódio. Podem sair quando os cortes estiverem prontos; o kit já não depende deles.
- **Conferência automática da sequência salva no Premiere:** continua sendo feita pela IA (contagem de clipes, escala, buracos, transcrição e quadros) e anotada com `versao.py marcar`.
