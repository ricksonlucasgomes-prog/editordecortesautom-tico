# Continuar o Preparar Cortes

Use a `main` do GitHub como ponto de partida. Leia `AGENTS.md`, [METODO.md](METODO.md) e [ARQUITETURA.md](ARQUITETURA.md).

## Estado da entrega

- `ABRIR PREPARAR CORTES.bat` abre a janela do programa. Ela escolhe pasta e perfil, acompanha o preparo, mostra a lista e os recados, e encaminha a tarefa para Claude ou Codex Desktop.
- **Liberar para montar** registra a escolha da proposta. Cortes já montados ficam em **Aguardando revisão** até existir uma aprovação registrada na coluna Premiere do `ESTADO.md`.
- A retomada foi verificada no Premiere com uma cópia do #142. No Superdotação, o programa abriu o IG01 após conferir as dez sequências que já estavam prontas. Os atalhos de chat foram testados em simulação. [Retomada](decisoes/0005-preparar-cortes-retomada.md) · [Janela](decisoes/0006-janela-preparar-cortes.md)

## Próxima etapa

Empacotar `Preparar Cortes.exe` com PyInstaller e verificar a execução a partir de uma pasta fora do repositório. Testar a seleção de pasta com acento e espaço, carregamento dos perfis, início do preparo e retomada. Usar uma cópia para qualquer teste que escreva num projeto do Premiere. Rodar `python testes/ci.py` e parar para o usuário aprovar esta etapa antes dos cenários finais de entrega. [Roadmap](ROADMAP.md)
