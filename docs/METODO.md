# Método de desenvolvimento do Kit Cortes (método Fabio Akita aplicado)

Regra do usuário (2026-12-03): todo desenvolvimento do software segue este método.
Fontes: akitaonrails.com, "From Zero to Post-Production in 1 Week" (fev/2026) e "Akita's AI Tips and Toolkit" (mai/2026).

## Papéis
- **O usuário (editor) decide O QUÊ e POR QUÊ**: prioridades, o que entra no ROADMAP e o que conta como qualidade.
- **A IA (Claude ou Codex) faz o COMO** e trabalha como dupla de programação, não como geradora de código.
- A IA questiona, propõe alternativas e diz "não" quando algo atrapalha a qualidade das entregas. Ela não escolhe prioridades sozinha.
- Mudança de rumo e de prioridade: só com o usuário.

## Ciclo de cada item do ROADMAP (sempre um item por vez)
1. Leia `docs/ARQUITETURA.md`, `docs/ROADMAP.md` e as decisões em `docs/decisoes/`.
2. Pegue **só o próximo item** do ROADMAP. Se ele for grande, quebre em pedaços que caibam num commit.
3. Dúvida técnica (biblioteca, API da Adobe, desempenho)? Faça antes um experimento em `experiments/AAAA-MM-DD-assunto/`, meça e registre o resultado em `docs/decisoes/NNNN-assunto.md`. O código do experimento pode ser apagado depois; o documento fica.
4. **Teste junto com o código**: lógica nova ganha teste em `testes/`, e um bug corrigido ganha antes um teste que o reproduz. A regra é "não mudar comportamento sem teste".
5. Rode `python testes/ci.py`, que é a esteira. Só faça commit com ela verde. O hook de pre-commit roda a esteira sozinho.
6. **Commit pequeno**, com mensagem no imperativo em inglês e explicação em português: `Add ...`, `Fix ...`, `Extract ...`, `Replace ... with ...`, `Remove ...`. Se der errado, desfaz um commit.
7. Depois de mexer em muito código, **reavalie e apague código morto** (cópias .bak não: o histórico está no git).
8. Marque o item no ROADMAP. Cada obstáculo novo vira uma linha em "Armadilhas do software" (`docs/ARQUITETURA.md`) ou nos Aprendizados do `AGENTS.md`, se for de edição.
9. Teste de verdade num episódio real (ex.: o #11) e mostre ao usuário. **Pare** para a aprovação dele.

## Regras de código
- Não crie abstração antes de precisar. Evite duplicação desnecessária.
- Simples e legível vence esperto. Mensagens para o usuário em português, curtas e sem termos técnicos.
- Nada de instalar pacote sem permissão (Python do kit: só biblioteca padrão + rembg/numpy/pillow; PyInstaller autorizado).
- **Nunca renderizar**: quem aperta o render é o usuário. Download só com permissão.
- Segredos (chaves, senhas) nunca no repositório. Confira `git status` / `git diff --cached` antes do commit.
- Comandos que mexem fora do kit ou do episódio (registro do Windows, Program Files, apagar pastas): leia duas vezes e peça permissão.
- Segurança é hábito: o servidor do painel só aceita conexão local, e as ações exigem token.

## O que NÃO fazer
- Vibe coding (aceitar código sem entender nem testar).
- Insistir no mesmo pedido quando a direção está errada: pare, volte um commit e repense.
- Várias IAs em paralelo no mesmo código (planejador, executor, juiz): custa caro e confunde.
- Trocar a documentação oficial (`docs/`, `AGENTS.md`) por memória de sessão.
- Funcionalidade que não ajuda a entregar cortes melhores ou mais rápido (o objetivo é lucrar com edição).
