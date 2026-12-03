# Experimento pr_lib.jsx (2026-12-03)
Objetivo: validar no Premiere 2027 aberto as chamadas de leitura (versão, sequências, fps, clipes, Movimento por matchName "AE.ADBE Motion").
1ª tentativa (Edit Link, comando livre): recusada no painel dele. Não insistir.
2ª tentativa (Ponte Kit, 08:15): VALIDADO. A Ponte ligou sozinha ao abrir o Premiere (janela invisível). `kit_info` leu as 11 sequências do #11, com nome, id, 30 fps, 1080x1920, duração e número de clipes iguais à montagem. `kit_clipes` do IG01 deu 21 clipes em 0,21 s, e escala 240 e posição em pixels iguais ao el_tf.json enviado pelo Edit Link (340/414.2/358.2/402.6, y 1296). Sem pedido de confirmação. A biblioteca agora está em ponte/host/kit.jsx.
