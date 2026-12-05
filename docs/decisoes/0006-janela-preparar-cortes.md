# 0006 — Janela do Preparar Cortes

Data: 2026-12-05

Abra `ABRIR PREPARAR CORTES.bat` na raiz do repositório. Escolha ou arraste a pasta do episódio e selecione o perfil. O modo Automático usa o perfil já salvo ou sugere um pelo nome da pasta.

O botão **Preparar cortes** inicia ou retoma o fluxo. A janela acompanha a etapa, o tempo estimado, os erros e as dúvidas sobre mídia. A lista recebe as propostas conforme aparecem e permite liberar para montagem ou retirar cortes individualmente. Os recados do chat, as escolhas registradas e as decisões vindas do ESTADO aparecem na janela. Quando a lista estiver decidida, clique em **Preparar cortes** para continuar.

Os cortes montados aparecem como **Aguardando revisão** até existir uma decisão registrada na coluna Premiere do `ESTADO.md`. A revisão usa os títulos e tempos da versão montada. O comando **Liberar para montar** registra a escolha da proposta.

Os botões de chat usam o mesmo lançador do Kit. Quando o episódio espera uma proposta, o pedido descreve a tarefa de seleção. A confirmação de que o pedido já foi enviado aparece após a abertura do app.

## Verificação

- Uma janela real do Tk recebeu o evento de arrastar uma pasta do Windows com espaço e acento. Outro teste usou o botão de escolha e iniciou o preparo de uma pasta temporária até o aviso sobre arquivos ausentes.
- A lista exibiu propostas e decisões do chat, aceitou aprovação e retirada e gravou o resultado. Os dois atalhos de chat foram verificados em modo de simulação.
- A esteira passou com 106 testes. O atalho abriu a janela a partir de uma pasta fora do repositório às 06:42.
