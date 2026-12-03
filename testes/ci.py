"""Esteira do Kit Cortes (metodo Akita: so commit com tudo verde).
python testes/ci.py  -> 1) compila todo .py  2) confere a sintaxe dos .ps1  3) roda os testes de testes/test_*.py
O hook .git/hooks/pre-commit roda isto antes de cada commit."""
import glob, os, subprocess, sys, time, unittest

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
t0 = time.time(); falhas = []

def etapa(nome):
    print(f'\n== {nome}', flush=True)

etapa('1. compilar Python')
pys = [p for p in glob.glob(os.path.join(KIT, '**', '*.py'), recursive=True) if '.git' not in p and 'experiments' not in p]
for p in pys:
    try:
        compile(open(p, encoding='utf-8-sig').read(), p, 'exec')
    except SyntaxError as e:
        falhas.append(f'compilar {os.path.relpath(p, KIT)}'); print(e)
print(f'{len(pys)} arquivos')

etapa('2. sintaxe PowerShell')
for p in glob.glob(os.path.join(KIT, '*.ps1')):
    cmd = ("$e=$null; [void][System.Management.Automation.Language.Parser]::ParseFile('%s',[ref]$null,[ref]$e); "
           "if ($e) { $e | %% { $_.Message }; exit 1 }" % p.replace("'", "''"))
    r = subprocess.run(['powershell', '-NoProfile', '-Command', cmd], capture_output=True, text=True, creationflags=0x08000000)
    print(('ok  ' if r.returncode == 0 else 'ERRO ') + os.path.basename(p))
    if r.returncode:
        falhas.append('sintaxe ' + os.path.basename(p)); print(r.stdout)

etapa('2b. sintaxe do JavaScript das paginas (node --check)')
import re, shutil, tempfile
if shutil.which('node'):
    for p in glob.glob(os.path.join(KIT, 'painel', '*.html')):
        js = '\n'.join(re.findall(r'<script>(.*?)</script>', open(p, encoding='utf-8').read(), re.S))
        tmp = os.path.join(tempfile.gettempdir(), 'kit_ci_pagina.js'); open(tmp, 'w', encoding='utf-8').write(js)
        r = subprocess.run(['node', '--check', tmp], capture_output=True, text=True, encoding='utf-8', errors='ignore', creationflags=0x08000000)
        print(('ok  ' if r.returncode == 0 else 'ERRO ') + os.path.basename(p))
        if r.returncode:
            falhas.append('javascript ' + os.path.basename(p)); print(r.stderr[:600])
else:
    print('node nao encontrado: pulei')

etapa('3. testes')
suite = unittest.defaultTestLoader.discover(os.path.join(KIT, 'testes'), pattern='test_*.py')
res = unittest.TextTestRunner(verbosity=1).run(suite)
if not res.wasSuccessful():
    falhas.append(f'testes ({len(res.failures)} falhas, {len(res.errors)} erros)')

resumo = f'{"VERDE" if not falhas else "VERMELHO: " + "; ".join(falhas)}  ({time.time() - t0:.0f} s, {res.testsRun} testes)'
print('\n' + resumo)
try:  # o painel (aba Software) mostra o ultimo resultado
    import json
    json.dump({'rodando': False, 'verde': not falhas, 'resumo': resumo, 'fim': time.time(), 'testes': res.testsRun},
              open(os.path.join(KIT, 'testes', 'ultimo_ci.json'), 'w', encoding='utf-8'), ensure_ascii=False)
except Exception:
    pass
sys.exit(1 if falhas else 0)
