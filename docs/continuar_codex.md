# Continuar o Preparar Cortes

Use a `main` do GitHub como ponto de partida. Leia `AGENTS.md`, [METODO.md](METODO.md) e [ARQUITETURA.md](ARQUITETURA.md).

## Estado da entrega

- `ABRIR PREPARAR CORTES.bat` abre a janela do programa. Ela escolhe pasta e perfil, acompanha o preparo, mostra a lista e os recados, e encaminha a tarefa para Claude ou Codex Desktop.
- **Liberar para montar** registra a escolha da proposta. Cortes já montados ficam em **Aguardando revisão** até existir uma aprovação registrada na coluna Premiere do `ESTADO.md`.
- A retomada foi verificada no Premiere com uma cópia do #142. No Superdotação, o programa abriu o IG01 após conferir as dez sequências que já estavam prontas. Os atalhos de chat foram testados em simulação. [Retomada](decisoes/0005-preparar-cortes-retomada.md) · [Janela](decisoes/0006-janela-preparar-cortes.md)

- `Preparar Cortes.exe` (gere com `python scripts/empacotar_preparar.py`) abre a mesma janela de qualquer pasta, também arrastando o episódio sobre ele. Foi testado fora do repositório, com acento, espaço e `#`: perfis, escolha da pasta e início do preparo. [Decisão 0007](decisoes/0007-preparar-cortes-exe.md)

## Próxima etapa

Aguardando o usuário aprovar o `.exe`. Depois: (1) gerar o `.exe` em `D:\Kit Cortes` e testar a retomada numa CÓPIA de episódio real com o Premiere aberto; (2) seguir o ROADMAP, no botão "Montar no Premiere os cortes aprovados". [Roadmap](ROADMAP.md)
