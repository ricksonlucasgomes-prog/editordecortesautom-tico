# Hook "Stop" do Claude (ligado pelo atalho Editar Cortes / CONTINUAR EDICAO).
# Quando o Claude vai parar de responder numa pasta de episodio, confere se algum arquivo de trabalho mudou
# DEPOIS da ultima atualizacao do work/ESTADO.md. Se mudou, pede (uma vez) para atualizar ESTADO e DIARIO antes de parar.
import json, os, sys

try:
    d = json.load(sys.stdin)
except Exception:
    sys.exit(0)
if d.get('stop_hook_active'):          # ja lembrou nesta parada: nao insiste (evita laco)
    sys.exit(0)
cwd = d.get('cwd') or os.getcwd()
work = os.path.join(cwd, 'work')
estado = os.path.join(work, 'ESTADO.md')
if not os.path.exists(estado):
    sys.exit(0)
t_estado = os.path.getmtime(estado)
ignora_ext = ('.log', '.wav', '.jpg', '.png', '.tmp')
ignora_arq = {'ESTADO.md', 'DIARIO.md', '.em_edicao.json'}
mais_novo, qual = 0.0, ''
for raiz, pastas, arquivos in os.walk(work):
    pastas[:] = [p for p in pastas if p != 'analise' and '_sfx_' not in p]
    for a in arquivos:
        if a in ignora_arq or a.lower().endswith(ignora_ext):
            continue
        t = os.path.getmtime(os.path.join(raiz, a))
        if t > mais_novo:
            mais_novo, qual = t, a
if mais_novo > t_estado + 90:
    print(json.dumps({
        'decision': 'block',
        'reason': ('Antes de parar: o arquivo ' + qual + ' mudou depois da ultima atualizacao do work\\ESTADO.md. '
                   'Reescreva o work\\ESTADO.md (onde paramos, PROXIMO PASSO exato, tabela dos cortes) e acrescente '
                   'uma linha no work\\DIARIO.md (data/hora, corte, o que foi feito, arquivos, pendencias). Depois pode parar.')
    }))
sys.exit(0)
