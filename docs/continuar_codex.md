# Continuar o Preparar Cortes

Use a `main` do GitHub como ponto de partida. Leia `AGENTS.md`, [METODO.md](METODO.md) e [ARQUITETURA.md](ARQUITETURA.md).

## Estado da entrega

- `ABRIR PREPARAR CORTES.bat` abre a janela do programa. Ela escolhe pasta e perfil, acompanha o preparo, mostra a lista e os recados, e encaminha a tarefa para Claude ou Codex Desktop.
- **Liberar para montar** registra a escolha da proposta. Cortes já montados ficam em **Aguardando revisão** até existir uma aprovação registrada na coluna Premiere do `ESTADO.md`.
- A retomada foi verificada no Premiere com uma cópia do #142. No Superdotação, o programa abriu o IG01 após conferir as dez sequências que já estavam prontas. Os atalhos de chat foram testados em simulação. [Retomada](decisoes/0005-preparar-cortes-retomada.md) · [Janela](decisoes/0006-janela-preparar-cortes.md)

- `Preparar Cortes.exe` (gere com `python scripts/empacotar_preparar.py`) abre a mesma janela de qualquer pasta, também arrastando o episódio sobre ele. Foi testado fora do repositório, com acento, espaço e `#`: perfis, escolha da pasta e início do preparo. [Decisão 0007](decisoes/0007-preparar-cortes-exe.md)

- Atalhos "Preparar Cortes" no menu Iniciar e na área de trabalho apontam para `D:\Kit Cortes\Preparar Cortes.exe`.

## Caça a falhas (pedido do usuário, 2026-12-05: "procurando falhar e aprimorando cada vez mais, usando autoprompt")

Cada rodada: escreva o autoprompt (o que provocar e por quê), provoque as falhas num roteiro de sondagem com casos do dia a dia, escreva o teste que falha, corrija, `python testes/ci.py` verde, commit pequeno, e escreva aqui o autoprompt da próxima rodada a partir do que falhou. Trabalhe no ramo `melhorias-preparar`; o `main` só recebe com o OK do usuário.

| Rodada | Autoprompt | Falhas achadas → corrigidas |
|---|---|---|
| 1 | Provocar a escolha da pasta e o lançador: vídeo arrastado, pasta `work`, disco, kit, caminhos com `& % ' !` | 4: vídeo recusado; `work`, `D:\` e kit aceitos (criavam outra `work`). `& % ' !` já passavam |
| 2 | Provocar o preparo com o que a IA pode gravar errado em `cortes_bruto.json` | 3: arquivo quebrado preso em "Aguardando seleção"; lista errada indo para aprovação; tempo como texto com erro em inglês |

## Próxima etapa — autoprompt da rodada 3

"Provocar o que a janela MOSTRA ao usuário e o estado preso:
(a) mensagens sem acento e com termos técnicos que chegam à janela (`preparar.py`, `midia.py`: 'Nao achei o video', 'work\\cortes_bruto.json', 'versao.py marcar'). Corrija os textos e os testes que dependem deles;
(b) 'Em andamento' preso quando o PID gravado em `preparar.json` foi reaproveitado por outro programa. A trava `preparar.lock` diz a verdade; a janela deveria perguntar a ela;
(c) duas janelas no mesmo episódio decidindo a lista ao mesmo tempo."

Depois, só com o usuário: testar a retomada pelo `.exe` numa CÓPIA de episódio real com o Premiere aberto, e seguir o ROADMAP no botão "Montar no Premiere os cortes aprovados". [Roadmap](ROADMAP.md)
