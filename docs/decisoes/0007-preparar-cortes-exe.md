# 0007 — Preparar Cortes.exe é um lançador

Data: 2026-12-05

`Preparar Cortes.exe` não leva a janela dentro dele. Ele acha a pasta do kit e o Python 3.12 e abre `scripts/janela_preparar.py` da pasta do kit, como o `ABRIR PREPARAR CORTES.bat` já fazia.

## Por quê

- O preparo dispara outros scripts (transcrição, ffmpeg, numpy, Ponte). Dentro de um .exe empacotado, `sys.executable` é o próprio .exe, e essa cadeia quebraria. Com o Python de verdade, ela continua igual à da linha de comando.
- Mudar o código da janela ou do preparo vale sem gerar o .exe de novo (o Painel de Cortes já funcionava assim). Só é preciso gerar outro .exe se mudar o `lancador_preparar.py`.

## Como usar

- Gerar: `python scripts/empacotar_preparar.py` → `Preparar Cortes.exe` na raiz do kit (~8 MB, ~20 s). O .exe fica fora do git (`*.exe`).
- Abrir: dois cliques, ou arrastar a pasta do episódio sobre o .exe.
- Onde procura o kit: `KIT_CORTES` → pasta do .exe e as de cima → pasta onde foi gerado (gravada dentro do .exe) → `D:\Kit Cortes`. Por isso uma cópia na área de trabalho abre o kit certo.
- Onde procura o Python: `KIT_PYTHONW` → `%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe` → `pythonw` no PATH. Se faltar algum dos dois, aparece um aviso em português.

## Verificação

- 10 testes em `testes/test_lancador_preparar.py`: ordem de procura do kit e do Python, caminho com acento, espaço e `#` chegando inteiro na janela, comando do PyInstaller com caminhos absolutos, janela no tamanho normal.
- .exe gerado num clone em `...\Teste Kit ação e espaço\...`, copiado para uma pasta `Área de trabalho teste` e aberto com `Podcast ação\#141 Episódio`. A janela abriu com a pasta certa, os 6 perfis carregaram, e o **Preparar cortes** iniciou o preparo, que parou pedindo o vídeo e o projeto (pasta de teste vazia).
- Primeira tentativa: a janela aberta pelo .exe nascia minimizada e, ao restaurar, ficava preta, sem botões. Pelo .bat ela abria normal. O lançador agora pede `SW_SHOWNORMAL` ao abrir a janela, e o teste cobre isso.
- Não testado pelo .exe: a retomada com um projeto do Premiere (precisa de uma cópia de episódio real e do Premiere aberto).
