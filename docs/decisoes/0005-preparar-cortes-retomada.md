# 0005 — Preparar Cortes por etapas e retomar a montagem

Data: 2026-12-05

O programa registra o andamento em `work/preparar.json` e mostra no `ESTADO.md` o que depende de uma decisão. O pedido enviado ao chat informa a tarefa da seleção de cortes e leva o perfil e o estado do episódio. O refinamento parte da proposta atual e preserva os ajustes manuais dos cortes cujas marcas de tempo continuam iguais.

A trava impede duas execuções no mesmo episódio. Se o programa fechar após a montagem no Premiere, ele confere os clipes da sequência da versão. Se a sequência bater com o plano, salva o projeto, registra o ID e grava juntas as etapas lote, montado e salvo. Se houver diferença, para e preserva a sequência para revisão.

## Provas

- Os 99 testes da esteira passaram. Incluem aprovação e exclusão da lista, preservação de ajustes manuais e de BOM/CRLF, processos vivos e encerrados, os pontos de espera, a trava, a retomada com uma ponte simulada e o filtro de relatórios de outro projeto.
- No #142, a 29,97 quadros/s, a cópia `work/teste_preparar/TestePreparar142.prproj` recebeu o IG01. O processo foi interrompido após o Premiere inserir 10 clipes de vídeo, antes de salvar e registrar a montagem. Na nova execução, a mesma sequência foi recuperada com os mesmos 10 clipes e 1.193 quadros. O IG02 foi montado com 13 clipes de vídeo e 839 quadros. As duas sequências foram conferidas e gravadas na cópia, com o IG01 aberto no Premiere às 06:29. O arquivo oficial do #142 manteve o mesmo SHA-256.
- No Superdotação, a 30 quadros/s, as dez sequências prontas foram lidas no Premiere. O programa reaproveitou as conferências e abriu o IG01 às 06:32. O arquivo oficial manteve o mesmo SHA-256. A primeira passagem encontrou relatórios antigos de IG01 e IG03 ligados à cópia de teste. Com a comparação restrita ao caminho do projeto ativo, a segunda passagem terminou sem esses avisos.
