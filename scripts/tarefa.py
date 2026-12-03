"""tarefa.py --ep <pasta do episodio> --nome "Rastrear IG01" [--corte IG01] [--diario] -- <comando ...>
Roda um comando do kit EM SEGUNDO PLANO de forma rastreavel (o Painel de Cortes mostra barra, tempo e historico):
- pasta de trabalho = <ep>\\work ; PATH com o Git Bash (gen/broll/qa precisam do bash) ; saida em UTF-8 sem buffer;
- grava work\\tarefas\\<id>.json (nome, corte, comando, inicio, fim, status rodando/ok/erro/cancelada, codigo, pid) e <id>.log;
- --diario: no fim acrescenta uma linha no work\\DIARIO.md (para a IA saber o que o usuario rodou pelo painel).
Use tambem pela IA: assim o que ela roda em segundo plano aparece no painel.
  python "D:/Kit Cortes/scripts/tarefa.py" --ep "<ep>" --nome "Rastrear IG01" --corte IG01 -- python "D:/Kit Cortes/scripts/rastrear.py" IG01 "Titulo"
"""
import json, os, subprocess, sys, time, datetime, re

def main():
    a = sys.argv[1:]
    if '--' not in a:
        print(__doc__); sys.exit(2)
    i = a.index('--'); opts, cmd = a[:i], a[i + 1:]
    def opt(k, d=''):
        return opts[opts.index(k) + 1] if k in opts else d
    ep = opt('--ep').rstrip('\\/'); nome = opt('--nome', ' '.join(cmd)[:60]); corte = opt('--corte')
    work = os.path.join(ep, 'work'); pasta = os.path.join(work, 'tarefas'); os.makedirs(pasta, exist_ok=True)
    tid = time.strftime('%Y%m%d_%H%M%S') + '_' + re.sub(r'[^A-Za-z0-9]+', '_', nome)[:40].strip('_')
    js, lg = os.path.join(pasta, tid + '.json'), os.path.join(pasta, tid + '.log')
    if cmd and cmd[0].lower() in ('python', 'python.exe', 'py'):
        cmd[0] = sys.executable
    info = {'id': tid, 'nome': nome, 'corte': corte, 'cmd': cmd, 'inicio': time.time(), 'fim': None,
            'status': 'rodando', 'codigo': None, 'pid': None, 'tarefa_pid': os.getpid(), 'log': lg}
    def salva():
        tmp = js + '.tmp'
        json.dump(info, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False); os.replace(tmp, js)
    env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8')
    git = r'C:\Program Files\Git\bin'
    if os.path.isdir(git) and git.lower() not in env.get('PATH', '').lower():
        env['PATH'] = git + ';' + env.get('PATH', '')
    salva()
    with open(lg, 'w', encoding='utf-8', errors='replace') as f:
        f.write('$ ' + ' '.join(f'"{c}"' if ' ' in c else c for c in cmd) + '\n'); f.flush()
        try:
            p = subprocess.Popen(cmd, cwd=work, env=env, stdout=f, stderr=subprocess.STDOUT,
                                 creationflags=0x08000000 if os.name == 'nt' else 0)
        except Exception as e:
            f.write(f'ERRO ao iniciar: {e}\n'); info.update(status='erro', fim=time.time(), codigo=-1); salva(); sys.exit(1)
        info['pid'] = p.pid; salva()
        cod = p.wait()
    info.update(fim=time.time(), codigo=cod)
    if info['status'] == 'rodando':
        try:
            atual = json.load(open(js, encoding='utf-8'))
            if atual.get('status') == 'cancelada':
                info['status'] = 'cancelada'
        except Exception:
            pass
    if info['status'] == 'rodando':
        info['status'] = 'ok' if cod == 0 else 'erro'
    salva()
    if '--diario' in opts:
        dur = info['fim'] - info['inicio']
        quando = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
        res = {'ok': 'terminou OK', 'erro': f'deu ERRO (codigo {cod})', 'cancelada': 'foi cancelada'}[info['status']]
        linha = f'- {quando} (Painel) — {nome}: {res} em {int(dur // 60)} min {int(dur % 60)} s. Log: work\\tarefas\\{tid}.log\n'
        try:
            with open(os.path.join(work, 'DIARIO.md'), 'a', encoding='utf-8') as d:
                d.write(linha)
        except Exception:
            pass
    sys.exit(cod)

if __name__ == '__main__':
    main()
