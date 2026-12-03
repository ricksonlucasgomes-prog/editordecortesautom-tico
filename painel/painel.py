# PAINEL DA EDICAO - pagina que se atualiza sozinha mostrando o andamento do episodio atual.
# Abre em http://localhost:8765 . O episodio atual fica em painel\episodio_atual.txt (o atalho editar_cortes.ps1 grava).
# Le so arquivos da pasta do episodio (work\ESTADO.md, DIARIO.md, logs, folhas de conferencia): serve para Claude e Codex.
# Uso: python painel.py            (servidor; deixe rodando)
#      python painel.py --ep "<pasta>"   (troca o episodio atual e sai)
import http.server, json, os, re, sys, time, glob, urllib.parse, subprocess, threading

AQUI = os.path.dirname(os.path.abspath(__file__))
ATUAL = os.path.join(AQUI, 'episodio_atual.txt')
PORT = 8765
HIST = {}      # trabalho -> [(hora, progresso 0-1)] para estimar o tempo que falta
DURS = {}      # video -> duracao (s)
PROC = {'t': 0, 'nomes': set()}

def ep_dir():
    try:
        return open(ATUAL, encoding='utf-8').read().strip().rstrip('\\/')
    except Exception:
        return ''

def ler(p):
    try:
        return open(p, encoding='utf-8-sig', errors='ignore').read()
    except Exception:
        return ''

def secoes(md):
    out, cur = {}, None
    for l in md.splitlines():
        m = re.match(r'^##\s+(.*)', l)
        if m:
            cur = m.group(1).strip(); out[cur] = []; continue
        if cur is not None:
            out[cur].append(l)
    return out

def acha(sec, padrao):
    for k, v in sec.items():
        if re.search(padrao, k, re.I):
            return k, '\n'.join(v).strip()
    return '', ''

def tabela(txt):
    linhas = [l.strip() for l in txt.splitlines() if l.strip().startswith('|')]
    linhas = [l for l in linhas if not re.match(r'^\|[\s\-|:]+\|$', l)]
    rows = [[c.strip() for c in l.strip('|').split('|')] for l in linhas]
    return (rows[0], rows[1:]) if rows else ([], [])

def duracao(video):
    if video in DURS:
        return DURS[video]
    try:
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video],
                           capture_output=True, text=True, encoding='utf-8', errors='ignore', timeout=20)
        DURS[video] = float(r.stdout.strip())
    except Exception:
        DURS[video] = 0
    return DURS[video]

def processos():
    if time.time() - PROC['t'] > 10:
        try:
            r = subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True, encoding='utf-8', errors='ignore', timeout=15)
            PROC['nomes'] = {l.split('","')[0].strip('"').lower() for l in r.stdout.splitlines() if l}
        except Exception:
            pass
        PROC['t'] = time.time()
    n = PROC['nomes']
    return {'Premiere': 'adobe premiere pro.exe' in n, 'After Effects': 'afterfx.exe' in n}

def eta(chave, prog):
    agora = time.time(); h = HIST.setdefault(chave, [])
    if not h or prog < h[-1][1] - 0.02:
        h.clear()
    h.append((agora, prog)); h[:] = [x for x in h if agora - x[0] < 900] or [(agora, prog)]
    t0, p0 = h[0]
    if prog > p0 + 0.001 and agora - t0 > 15:
        return (1 - prog) * (agora - t0) / (prog - p0)
    return None

def trabalhos(ep):
    w = os.path.join(ep, 'work'); out = []; agora = time.time()
    # transcricao do episodio inteiro (ep_words.json cresce enquanto o whisper roda)
    wj, lg = os.path.join(w, 'ep_words.json'), os.path.join(w, 'transcrever.log')
    if os.path.exists(wj) and agora - os.path.getmtime(wj) < 180 and not re.search(r'^ok ', ler(lg), re.M):
        try:
            ultimo = [l for l in open(wj, encoding='utf-8', errors='ignore').read().splitlines() if l.strip()][-1]
            t = int(re.search(r'"start":(\d+)', ultimo).group(1)) / 1000
            epj = json.loads(ler(os.path.join(w, 'ep.json')) or '{}')
            d = duracao(os.path.join(ep, epj.get('source', ''))) or 1
            p = min(1, t / d); out.append({'nome': 'Transcricao do episodio', 'prog': p, 'eta': eta('transc', p),
                                           'det': '%d de %d min' % (t // 60, d // 60)})
        except Exception:
            out.append({'nome': 'Transcricao do episodio', 'prog': None, 'eta': None, 'det': 'rodando'})
    # recortes da pessoa (mascaras): tmp_* com quadros extraidos e recortados
    for tmp in glob.glob(os.path.join(ep, 'Recursos', 'Mascaras', '*', 'tmp_*')):
        fs = len(glob.glob(os.path.join(tmp, 'f*.png'))); ms = len(glob.glob(os.path.join(tmp, 'm*_m.png')))
        if fs and agora - os.path.getmtime(tmp) < 600:
            p = ms / fs; corte = os.path.basename(os.path.dirname(tmp))
            out.append({'nome': 'Recorte da pessoa %s (%s s)' % (corte, os.path.basename(tmp)[4:]), 'prog': p,
                        'eta': eta('mask' + tmp, p), 'det': '%d de %d quadros' % (ms, fs)})
    # qualquer outro log mexido nos ultimos 2 min (rastreamento, gen, broll...)
    for lgf in glob.glob(os.path.join(w, '*.log')) + glob.glob(os.path.join(w, 'motion', '*.log')):
        if os.path.basename(lgf) == 'transcrever.log' or agora - os.path.getmtime(lgf) > 120:
            continue
        ult = [l for l in ler(lgf).splitlines() if l.strip()]
        out.append({'nome': os.path.basename(lgf).replace('.log', '').replace('_', ' '), 'prog': None, 'eta': None,
                    'det': (ult[-1][-120:] if ult else 'rodando')})
    return out

def status():
    ep = ep_dir()
    if not ep or not os.path.isdir(ep):
        return {'ep': ep, 'erro': 'Nenhum episodio atual. Abra pelo atalho Editar Cortes.'}
    w = os.path.join(ep, 'work'); est = ler(os.path.join(w, 'ESTADO.md')); sec = secoes(est)
    titulo = (est.splitlines() or [''])[0].lstrip('# ').strip()
    atual = re.search(r'Atualizado:\s*(.*)', est)
    k1, onde = acha(sec, r'ENCERRADO|Onde paramos')
    k2, prox = acha(sec, r'PR.?XIMO PASSO')
    k3, ctxt = acha(sec, r'^Cortes')
    cab, rows = tabela(ctxt)
    # "aguardando voce" so quando o passo COMECA esperando o usuario (aprovar, assistir, autorizar, baixar...)
    aguarda = bool(re.match(r'\W*(\d+\.\s*)?(aguard|esper|o usu.rio (assiste|aprova|baixa|decide)|pedir permiss|pe.a ao usu)', prox, re.I))
    imgs = []
    for pat in ('work/motion/qa/*.jpg', 'work/analise/*.jpg', 'work/analise/*.png'):
        imgs += glob.glob(os.path.join(ep, *pat.split('/')))
    imgs = sorted(imgs, key=os.path.getmtime, reverse=True)[:6]
    diario = [l for l in ler(os.path.join(w, 'DIARIO.md')).splitlines() if l.strip().startswith(('-', '|', '#'))][-6:]
    trava = ler(os.path.join(w, '.em_edicao.json'))
    return {'ep': ep, 'nome': os.path.basename(ep), 'titulo': titulo, 'atualizado': atual.group(1).strip() if atual else '',
            'estado_mtime': os.path.getmtime(os.path.join(w, 'ESTADO.md')) if est else 0,
            'onde_titulo': k1, 'onde': onde, 'prox': prox, 'aguarda': aguarda, 'cab': cab, 'cortes': rows,
            'trab': trabalhos(ep), 'apps': processos(), 'diario': diario,
            'ia': json.loads(trava) if trava.strip().startswith('{') else None,
            'imgs': [{'p': os.path.relpath(i, ep).replace('\\', '/'), 'm': os.path.getmtime(i)} for i in imgs]}

def PAGINA():  # le a pagina a cada pedido (assim mudancas no html valem sem reiniciar)
    return open(os.path.join(AQUI, 'painel.html'), encoding='utf-8').read()

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def envia(self, cod, tipo, dados, cache=False):
        self.send_response(cod); self.send_header('Content-Type', tipo); self.send_header('Cache-Control', 'max-age=86400' if cache else 'no-store')
        self.end_headers(); self.wfile.write(dados)
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == '/':
            return self.envia(200, 'text/html; charset=utf-8', PAGINA().encode('utf-8'))
        if u.path == '/status':
            try:
                return self.envia(200, 'application/json; charset=utf-8', json.dumps(status(), ensure_ascii=False).encode('utf-8'))
            except Exception as e:
                return self.envia(200, 'application/json', json.dumps({'erro': str(e)}).encode())
        if u.path == '/arquivo':
            ep = ep_dir(); rel = urllib.parse.parse_qs(u.query).get('p', [''])[0]
            alvo = os.path.realpath(os.path.join(ep, rel))
            if ep and alvo.startswith(os.path.realpath(ep) + os.sep) and os.path.isfile(alvo) and alvo.lower().endswith(('.jpg', '.png')):
                return self.envia(200, 'image/png' if alvo.lower().endswith('.png') else 'image/jpeg', open(alvo, 'rb').read(), cache=True)
        self.envia(404, 'text/plain', b'nao achei')

if __name__ == '__main__':
    if '--ep' in sys.argv:
        open(ATUAL, 'w', encoding='utf-8').write(sys.argv[sys.argv.index('--ep') + 1].strip('"').rstrip('\\/'))
        print('episodio atual:', ep_dir()); sys.exit(0)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), H)
    print('Painel em http://localhost:%d  (Ctrl+C para fechar)' % PORT)
    srv.serve_forever()
