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


def faixa_audio(E):
    """['-map', '0:a:N'] da faixa de audio escolhida (midia.py, ep.json escolhas.audio); vazio = a primeira."""
    n = (E.get('escolhas') or {}).get('audio')
    return ['-map', '0:a:%d' % int(n)] if str(n).isdigit() and int(n) > 0 else []


def whisper(wav, out_json, model):
    """Transcrição por palavra (whisper.cpp via ffmpeg). Saída: linhas JSON {"start":ms,"end":ms,"text":"..."}."""
    m = model.replace(':', '\\:')
    env = dict(os.environ, MSYS2_ARG_CONV_EXCL='*')
    subprocess.run(['ffmpeg', '-v', 'error', '-i', wav, '-af',
                    f"whisper=model='{m}':language=pt:queue=5:max_len=1:destination={out_json}:format=json",
                    '-f', 'null', '-'], check=True, env=env)


def whisper_frases(wav, srt, model):
    """Transcricao por FRASE (como o ouvir.py): mais fiel que a por palavra, que inventa palavras no silencio do fim
    (ex.: "Tchau, tchau" no lugar de "sabe?"). Devolve [(inicio s, fim s, texto)]."""
    m = model.replace(':', '\\:')
    env = dict(os.environ, MSYS2_ARG_CONV_EXCL='*')
    if os.path.exists(srt):
        os.remove(srt)
    subprocess.run(['ffmpeg', '-v', 'error', '-i', wav, '-af', f"whisper=model='{m}':language=pt:queue=3:destination={srt}:format=srt",
                    '-f', 'null', '-'], check=True, env=env)
    txt = open(srt, encoding='utf-8', errors='ignore').read()
    seg = lambda h, mi, s, ms: int(h) * 3600 + int(mi) * 60 + int(s) + int(ms) / 1000
    return [(seg(h1, m1, s1, ms1), seg(h2, m2, s2, ms2), t.strip().replace('\n', ' '))
        for h1, m1, s1, ms1, h2, m2, s2, ms2, t in re.findall(
            r'(\d\d):(\d\d):(\d\d)[,.](\d+) --> (\d\d):(\d\d):(\d\d)[,.](\d+)\s*\n(.*?)(?:\n\n|\n*$)', txt, re.S)]


_LINHA = re.compile(r'\{\s*"start":\s*(\d+),\s*"end":\s*(\d+),\s*"text":\s*"(.*)"\s*\}\s*$')


def limpa_palavra(t):
    """Tira as aspas que o whisper grava SEM escape quando a fala e uma citacao ('"eu', 'fiz"', 'livros",')."""
    return t.replace('\\"', '"').replace('\\\\', '\\').replace('"', '').strip()


def read_words(path, fix=None):
    """LEITOR UNICO das transcricoes (ep_words.json, IGxx_words.json, IGxx_chk*.json). Todo script le por aqui.
    O whisper grava aspas internas sem escape e ~0,6% das linhas viram JSON invalido (episodio Superdotacao: 172 de 27.595);
    aqui toda linha e recuperada e as aspas soltas saem da palavra. Aceita tambem o arquivo normalizado (lista JSON, ver normalizar).
    Devolve [{'w': palavra, 't': inicio s, 'e': fim s}] em ordem."""
    txt = open(path, encoding='utf-8', errors='ignore').read()
    if txt.lstrip().startswith('['):
        return [dict(w, w=(fix or {}).get(w['w'], w['w'])) for w in json.loads(txt)]
    W = []
    for l in txt.splitlines():
        mm = _LINHA.match(l.strip())
        if mm:
            w = limpa_palavra(mm.group(3))
            if w:
                W.append({'w': (fix or {}).get(w, w), 't': int(mm.group(1)) / 1000, 'e': int(mm.group(2)) / 1000})
    return W


def normalizar(path):
    """Grava <nome>_ok.json (lista JSON valida, abre em qualquer leitor) ao lado do bruto, que fica como esta. Devolve o caminho."""
    W = read_words(path)
    out = re.sub(r'\.json$', '', path) + '_ok.json'
    json.dump(W, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return out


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
