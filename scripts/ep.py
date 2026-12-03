"""ep.py — configuração do episódio. Todos os scripts do kit rodam DE DENTRO da pasta <episódio>/work,
onde fica o ep.json (copie de D:/Kit Cortes/exemplos/ep.json e ajuste)."""
import json, os, subprocess, re

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\', '/')
SCRIPTS = KIT + '/scripts'
WHISPER_DEFAULT = 'C:/Users/ricks/models/whisper/ggml-medium.bin'


def load():
    p = os.path.join(os.getcwd(), 'ep.json')
    if not os.path.exists(p):
        raise SystemExit('ep.json não encontrado. Rode o script de dentro de <episódio>/work (copie exemplos/ep.json).')
    E = json.load(open(p, encoding='utf-8'))
    E['epDir'] = E['epDir'].replace('\\', '/').rstrip('/') + '/'
    E['work'] = os.getcwd().replace('\\', '/') + '/'
    E['motion'] = E['work'] + 'motion/'
    os.makedirs(E['motion'], exist_ok=True)
    E['src'] = E['epDir'] + E['source']
    E.setdefault('whisperModel', WHISPER_DEFAULT)
    return E


def whisper(wav, out_json, model):
    """Transcrição por palavra (whisper.cpp via ffmpeg). Saída: linhas JSON {"start":ms,"end":ms,"text":"..."}."""
    m = model.replace(':', '\\:')
    env = dict(os.environ, MSYS2_ARG_CONV_EXCL='*')
    subprocess.run(['ffmpeg', '-v', 'error', '-i', wav, '-af',
                    f"whisper=model='{m}':language=pt:queue=5:max_len=1:destination={out_json}:format=json",
                    '-f', 'null', '-'], check=True, env=env)


def read_words(path, fix=None):
    W = []
    for l in open(path, encoding='utf-8', errors='ignore'):
        mm = re.match(r'\{\s*"start":\s*(\d+),\s*"end":\s*(\d+),\s*"text":\s*"(.*)"\s*\}\s*$', l.strip())
        if mm and mm.group(3).strip():
            w = mm.group(3).strip()
            W.append({'w': (fix or {}).get(w, w), 't': int(mm.group(1)) / 1000, 'e': int(mm.group(2)) / 1000})
    return W


def run_jsx(local_jsx, log, timeout=300):
    """Manda para o After um .jsx que JÁ ESTÁ SALVO na pasta do episódio. O After não executa scripts de caminho com '#'
    (ex.: '#141'), então uma cópia descartável vai para C:/aejsx só para rodar; o original fica no episódio."""
    import shutil, hashlib
    os.makedirs('C:/aejsx', exist_ok=True)
    tag = hashlib.md5(os.path.dirname(os.path.abspath(local_jsx)).encode()).hexdigest()[:6]
    run = 'C:/aejsx/' + tag + '_' + os.path.basename(local_jsx)
    shutil.copy(local_jsx, run)
    r = subprocess.run(['bash', SCRIPTS + '/run_jsx.sh', run, log, str(timeout)], capture_output=True, text=True, encoding='utf-8', errors='ignore')
    return (r.stdout.strip() or r.stderr.strip())
