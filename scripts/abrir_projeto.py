"""abrir_projeto.py pr|ae : abre o projeto do episodio no Premiere (pr = o "prproj" do ep.json; sem ele, o unico .prproj da raiz) ou no After (ae = o "aep" do ep.json).
Rode de dentro de <episodio>/work. Se o projeto ja estiver aberto, nao faz nada. Espera o programa mostrar o projeto (ate 4 min).
Usado no PASSO 1f (antes de montar no Premiere) e no PASSO 3 (antes do gen.py / broll.py / qa.py no After).
REGRA DO USUARIO: programa que nao vai ser usado fica FECHADO. Por isso "ae" fecha o Premiere antes de abrir o After.
abrir_projeto.py fechar pr|ae : fecha o programa (pede para fechar, como clicar no X; SALVE antes pelo Edit Link save_project).
Se aparecer pergunta de salvar, ele avisa e nao forca."""
import glob, json, os, subprocess, sys, time

APPS = {'pr': ('Adobe Premiere Pro', 'C:/Program Files/Adobe/Adobe Premiere Pro 20*/Adobe Premiere Pro.exe', 'Premiere'),
        'ae': ('AfterFX', 'C:/Program Files/Adobe/Adobe After Effects 20*/Support Files/AfterFX.exe', 'After')}

def titulos(proc):
    """Titulos das janelas do processo (vazio se nao estiver aberto)."""
    cmd = f"[Console]::OutputEncoding = [Text.Encoding]::UTF8; Get-Process -Name '{proc}' -ErrorAction SilentlyContinue | ForEach-Object {{ $_.MainWindowTitle }}"
    r = subprocess.run(['powershell', '-NoProfile', '-Command', cmd], capture_output=True, text=True, encoding='utf-8', errors='ignore')
    return [t.strip() for t in r.stdout.splitlines() if t.strip()]

def projeto(qual, ep):
    """Caminho do projeto. Premiere: o "prproj" do ep.json. Sem ele, so se houver UM .prproj na raiz (e ele e gravado no
    ep.json, para uma copia/segunda versao guardada depois na raiz nunca trocar o projeto que abre). Com varios: para e pede."""
    raiz = ep['epDir'].replace('\\', '/').rstrip('/') + '/'
    if qual == 'pr':
        if ep.get('prproj'):
            p = raiz + ep['prproj']
            if not os.path.exists(p):
                sys.exit(f'O ep.json manda abrir "{ep["prproj"]}", mas esse arquivo nao esta na pasta do episodio.')
            return p
        p = sorted(glob.glob(glob.escape(raiz) + '*.prproj'))
        if len(p) > 1:
            sys.exit('Ha mais de um projeto do Premiere na pasta do episodio:\n  ' + '\n  '.join(os.path.basename(x) for x in p)
                     + '\nPonha no work/ep.json qual e o certo: "prproj": "<nome>.prproj".')
        if p:
            fixar_prproj(os.path.basename(p[0]))
        return p[0] if p else None
    p = raiz + ep.get('aep', '')
    return p if ep.get('aep') and os.path.exists(p) else None

def fixar_prproj(nome):
    """Grava "prproj" no ep.json (mantendo o resto do arquivo)."""
    try:
        e = json.load(open('ep.json', encoding='utf-8'))
        if not e.get('prproj'):
            e['prproj'] = nome
            json.dump(e, open('ep.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print(f'ep.json: "prproj" fixado em {nome}')
    except Exception as x:
        print('aviso: nao consegui gravar "prproj" no ep.json:', x)

def aberto(qual, caminho):
    nome = os.path.splitext(os.path.basename(caminho))[0].lower()
    return any(nome in t.lower() for t in titulos(APPS[qual][0]))

def fechar(qual):
    """Fecha o programa como no X (sem forcar). Devolve True se fechou."""
    proc, _, nome_app = APPS[qual]
    if not titulos(proc):
        print(f'{nome_app}: ja esta fechado.'); return True
    subprocess.run(['powershell', '-NoProfile', '-Command',
                    f"Get-Process -Name '{proc}' -ErrorAction SilentlyContinue | ForEach-Object {{ [void]$_.CloseMainWindow() }}"])
    for _ in range(45):
        time.sleep(2)
        r = subprocess.run(['powershell', '-NoProfile', '-Command', f"@(Get-Process -Name '{proc}' -ErrorAction SilentlyContinue).Count"],
                           capture_output=True, text=True)
        if r.stdout.strip() in ('', '0'):
            print(f'{nome_app}: fechado.'); return True
    print(f'{nome_app}: nao fechou em 90 s (talvez esteja perguntando se quer salvar). Confira a janela dele.')
    return False

def main():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    qual = (sys.argv[1] if len(sys.argv) > 1 else '').lower()
    if qual == 'fechar':
        alvo = (sys.argv[2] if len(sys.argv) > 2 else '').lower()
        if alvo not in APPS:
            sys.exit('uso: abrir_projeto.py fechar pr|ae')
        sys.exit(0 if fechar(alvo) else 1)
    if qual not in APPS:
        sys.exit('uso: abrir_projeto.py pr|ae')
    if not os.path.exists('ep.json'):
        sys.exit('ep.json nao encontrado: rode de dentro de <episodio>/work.')
    ep = json.load(open('ep.json', encoding='utf-8'))
    proc, exe_glob, nome_app = APPS[qual]
    if qual == 'ae':
        fechar('pr')                                  # no After o Premiere nao e usado: fica fechado
    cam = projeto(qual, ep)
    if not cam:
        sys.exit(f'Nao achei o projeto do {nome_app} na pasta do episodio (rode o "Preparar pasta de cortes").')
    if aberto(qual, cam):
        print(f'{nome_app}: o projeto ja esta aberto ({os.path.basename(cam)}).'); return
    exes = sorted(glob.glob(exe_glob))
    if titulos(proc) or not exes:
        os.startfile(os.path.normpath(cam))          # programa ja aberto: ele mesmo abre o projeto
    else:
        subprocess.Popen([exes[-1], os.path.normpath(cam)])
    print(f'{nome_app}: abrindo {os.path.basename(cam)} ...', flush=True)
    for _ in range(120):
        time.sleep(2)
        if aberto(qual, cam):
            time.sleep(5)
            print(f'{nome_app}: projeto aberto.'); return
    print(f'{nome_app}: o programa nao mostrou o projeto em 4 min. Confira se apareceu alguma janela pedindo resposta.')
    sys.exit(1)

if __name__ == '__main__':
    main()
