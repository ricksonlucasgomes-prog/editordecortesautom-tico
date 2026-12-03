# PAINEL DE CORTES - a central da edicao (vira "Painel de Cortes.exe"). Janela propria em http://localhost:8766.
# Mostra TODOS os episodios (pastas com work\ESTADO.md) e faz o que os atalhos faziam, com botoes:
#   - abrir o Claude/Codex no episodio (continuar ou uma das 7 tarefas), com recado e trava de uma IA por vez;
#   - preparar pasta nova; rodar as etapas dos scripts em segundo plano (scripts\tarefa.py: barra, historico, diario);
#   - aprovar/reprovar cortes (grava no ESTADO e no DIARIO); recados para a IA (work\RECADOS.md); regras novas (Aprendizados).
# NUNCA renderiza (regra do usuario). So escreve: ESTADO (decisoes), DIARIO, RECADOS, Aprendizados e work\tarefas.
# O .exe roda ESTE arquivo da pasta do kit quando ele existe: mudar o codigo aqui vale sem gerar o .exe de novo.
# Uso: python painel_todos.py [--sem-janela]
import http.server, json, os, re, sys, time, glob, urllib.parse, subprocess, threading, socket, shutil, tempfile, secrets, datetime, ctypes

PORT = int(os.environ.get("PAINEL_PORTA", "8766"))
NOWIN = 0x08000000 if os.name == 'nt' else 0
NEWCON = 0x00000010
KIT = r'D:\Kit Cortes'
SCRIPTS = os.path.join(KIT, 'scripts')
PY = r'C:\Users\ricks\AppData\Local\Programs\Python\Python312\python.exe'
CONGELADO = getattr(sys, 'frozen', False)
PASTA_APP = os.path.dirname(sys.executable) if CONGELADO else os.path.dirname(os.path.abspath(__file__))
PASTA_RECURSOS = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
KIT_PAINEL = os.path.join(KIT, 'painel')
TOKEN = secrets.token_hex(16)
IGNORAR = re.compile(r'(repack|fitgirl|gta|red dead|games?$|steam|temp$|\$recycle|system volume|windows|program)', re.I)

ETAPAS = ['Escolhido', 'Montado no Premiere', 'Aprovado', 'Rosto rastreado', 'Fala transcrita', 'Recortes da pessoa',
          'Roteiro da edicao', 'Comp no After', 'B-roll', 'Conferencia', 'Renderizado']
TAREFAS_IA = {'1': 'Continuar de onde parou', '2': 'Episodio novo: transcrever e escolher os cortes',
              '3': 'Montar no Premiere os cortes aprovados', '4': 'Levar um corte aprovado para o After',
              '5': 'B-roll e objeto do gancho de um corte', '6': 'Melhorar um corte (diretor de arte)',
              '7': 'Legenda do post de um corte'}

HIST, DURS = {}, {}
PROC = {'t': 0, 'nomes': set()}
EPIS = {'lista': [], 't': 0, 'rodando': False}
TRAVA = threading.Lock()

def ler(p):
    try:
        return open(p, encoding='utf-8-sig', errors='ignore').read()
    except Exception:
        return ''

def run(cmd, timeout=20):
    return subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='ignore', timeout=timeout, creationflags=NOWIN)

def vivo(pid):
    try:
        pid = int(pid)
    except Exception:
        return False
    if os.name != 'nt':
        try:
            os.kill(pid, 0); return True
        except Exception:
            return False
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    code = ctypes.c_ulong(); k.GetExitCodeProcess(h, ctypes.byref(code)); k.CloseHandle(h)
    return code.value == 259

def agora_txt():
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M')

def diario(ep, texto):
    try:
        with open(os.path.join(ep, 'work', 'DIARIO.md'), 'a', encoding='utf-8') as f:
            f.write(f'- {agora_txt()} (Painel) — {texto}\n')
    except Exception:
        pass

# ---------- achar episodios ----------
def raizes():
    for base in (PASTA_APP, KIT_PAINEL):
        t = ler(os.path.join(base, 'raizes.txt'))
        if t.strip():
            return [l.strip() for l in t.splitlines() if l.strip() and not l.startswith('#')]
    return ['D:\\']

def extras():
    out = []
    for base in (PASTA_APP, KIT_PAINEL):
        for nome in ('episodios.txt', 'episodio_atual.txt'):
            out += [l.strip().strip('"').rstrip('\\/') for l in ler(os.path.join(base, nome)).splitlines() if l.strip()]
    return out

def varrer():
    achou = set()
    def desce(p, nivel):
        try:
            itens = list(os.scandir(p))
        except Exception:
            return
        if any(i.name == 'work' and i.is_dir() and os.path.exists(os.path.join(i.path, 'ESTADO.md')) for i in itens):
            achou.add(os.path.normpath(p)); return
        if nivel >= 3:
            return
        for i in itens:
            if i.is_dir() and not i.name.startswith('.') and not IGNORAR.search(i.name) and i.name not in ('work', 'Rastreados', 'Recursos', 'Cortes', 'Adobe Premiere Pro Auto-Save'):
                desce(i.path, nivel + 1)
    for r in raizes():
        desce(r, 0)
    for e in extras():
        if os.path.exists(os.path.join(e, 'work', 'ESTADO.md')):
            achou.add(os.path.normpath(e))
    EPIS['lista'] = sorted(achou); EPIS['t'] = time.time(); EPIS['rodando'] = False

def episodios(forcar=False):
    if (forcar or time.time() - EPIS['t'] > 300 or not EPIS['lista']) and not EPIS['rodando']:
        EPIS['rodando'] = True
        th = threading.Thread(target=varrer, daemon=True); th.start()
        if not EPIS['lista'] or forcar:
            th.join(60)
    return EPIS['lista']

# ---------- ler o ESTADO ----------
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

def col(cab, row, padrao):
    for i, c in enumerate(cab):
        if re.search(padrao, c, re.I) and i < len(row):
            return row[i]
    return ''

VAZIO = re.compile(r'^\s*(-|—|–|)\s*$')
def feito(txt):
    return bool(txt) and not VAZIO.match(txt) and not re.search(r'aguard|pendente|falta|^n[aã]o|esperando|rodando', txt, re.I)

def cfg_de(ep, ig):
    try:
        return json.loads(ler(os.path.join(ep, 'work', 'motion', ig + '_cfg.json')) or '{}')
    except Exception:
        return {}

def etapas_corte(ep, cab, row, w):
    ig = row[0].strip()
    m = re.match(r'(IG\d+)', ig, re.I); ig = m.group(1).upper() if m else ig
    pr, af, br, qa, rd = (col(cab, row, p) for p in (r'premiere', r'after', r'b-?roll', r'^qa|confer', r'render'))
    mo = os.path.join(w, 'motion')
    reprov = bool(re.search(r'reprov|fora da lista', pr + af, re.I))
    na_lista = bool(re.search(r'propost|lista aprovada|fora da lista', pr, re.I))   # fase da lista: ainda nao montado
    def tem(*pads):
        return any(glob.glob(os.path.join(ep, *p.split('/'))) for p in pads)
    build = sorted(glob.glob(os.path.join(mo, ig + '_build*.jsx')), key=os.path.getmtime)
    folhas = sorted(glob.glob(os.path.join(mo, 'qa', ig + '_folha*.jpg')))
    qa_ok = (bool(folhas) and (not build or max(map(os.path.getmtime, folhas)) >= os.path.getmtime(build[-1]))) or bool(re.search(r'\bok\b|conferid|pronto', qa, re.I))
    cfgj = cfg_de(ep, ig)
    saida = []
    for d in ('Cortes', 'Render', 'renders'):
        saida += glob.glob(os.path.join(ep, d, '*' + ig + '*.mp4')) + (glob.glob(os.path.join(ep, d, '*' + cfgj['outTitle'] + '*')) if cfgj.get('outTitle') else [])
    arq = {'revisado': tem('work/' + ig + '_revisado.xml'), 'reframe': tem('work/reframe_' + ig + '.json'),
           'rastreado': tem('Rastreados/' + ig + '*.mp4', 'Rastreados/' + ig.lower() + '*.mp4'),
           'words': tem('work/motion/' + ig + '_words.json'), 'cfg': bool(cfgj), 'behind': len(cfgj.get('behind', []) or []),
           'mascaras': tem('Recursos/Mascaras/' + ig + '/mask_*'), 'build': bool(build),
           'broll': tem('work/motion/' + ig + '_broll.json'), 'folhas': len(folhas)}
    s = [True,
         not na_lista and (feito(pr) or bool(re.search(r'montad|aprov', pr, re.I))),
         not na_lista and bool(re.search(r'aprovad', pr, re.I)) and not reprov,
         arq['rastreado'], arq['words'], arq['mascaras'], arq['cfg'],
         arq['build'] or bool(re.search(r'comp', af, re.I)),
         arq['broll'] or bool(re.search(r'\bok\b|pronto|sem b-?roll|feito', br, re.I)),
         qa_ok,
         bool(saida) or (feito(rd) and bool(re.search(r'ok|feito|render|postad|pronto', rd, re.I)))]
    ult = max([i for i, v in enumerate(s) if v] or [0])
    if ult >= 3:
        s = [True if i < ult and i not in (5, 8) else v for i, v in enumerate(s)]
    feitas = sum(s)
    prox = next((ETAPAS[i] for i, v in enumerate(s) if not v), 'Pronto')
    titulo = col(cab, row, r't[ií]tulo|assunto') or (row[1] if len(row) > 1 else '')
    return {'ig': ig, 'titulo': titulo, 'dur': col(cab, row, r'dura'), 'etapas': s, 'feitas': feitas, 'prog': feitas / len(ETAPAS),
            'proxima': 'Reprovado' if reprov else prox, 'reprovado': reprov, 'aprovado': s[2], 'montado': s[1], 'arq': arq,
            'na_lista': na_lista, 'lista_ok': bool(re.search(r'lista aprovada', pr, re.I)),
            'folhas': [os.path.relpath(f, ep).replace('\\', '/') for f in folhas],
            'txt': {'Premiere': pr, 'After': af, 'B-roll': br, 'QA': qa, 'Render': rd}}

# ---------- tarefas (scripts\tarefa.py) e trabalhos rodando ----------
def duracao(video):
    if video not in DURS:
        try:
            DURS[video] = float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video]).stdout.strip())
        except Exception:
            DURS[video] = 0
    return DURS[video]

def processos():
    if time.time() - PROC['t'] > 10:
        try:
            PROC['nomes'] = {l.split('","')[0].strip('"').lower() for l in run(['tasklist', '/fo', 'csv', '/nh'], 15).stdout.splitlines() if l}
        except Exception:
            pass
        PROC['t'] = time.time()
    n = PROC['nomes']
    return {'Premiere': 'adobe premiere pro.exe' in n, 'After Effects': 'afterfx.exe' in n}

PONTE = {'t': 0, 'v': {}}
def ponte_estado():
    # Ponte Kit (nossa ponte com a Adobe): ligada no Premiere (8770) / After (8771)?
    if time.time() - PONTE['t'] > 8:
        try:
            if SCRIPTS not in sys.path:
                sys.path.insert(0, SCRIPTS)
            import ponte
            PONTE['v'] = {'Premiere': ponte.ligada('pr'), 'After Effects': ponte.ligada('ae')}
        except Exception:
            PONTE['v'] = {}
        PONTE['t'] = time.time()
    return PONTE['v']

def instalar_ponte():
    r = run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(KIT, 'ponte', 'instalar.ps1')], 120)
    if r.returncode:
        raise ValueError('Nao consegui instalar a Ponte: ' + (r.stdout + r.stderr)[-300:])
    return (r.stdout.strip() or 'Ponte instalada.') + ' Abra ou reinicie o Premiere/After para ligar.'

def eta(chave, prog):
    agora = time.time(); h = HIST.setdefault(chave, [])
    if not h or prog < h[-1][1] - 0.02:
        h.clear()
    h.append((agora, prog)); h[:] = [x for x in h if agora - x[0] < 900] or [(agora, prog)]
    t0, p0 = h[0]
    if prog > p0 + 0.001 and agora - t0 > 15:
        return (1 - prog) * (agora - t0) / (prog - p0)
    return None

def rabo(p, n=6000):
    try:
        with open(p, 'rb') as f:
            f.seek(0, 2); tam = f.tell(); f.seek(max(0, tam - n))
            return f.read().decode('utf-8', 'ignore')
    except Exception:
        return ''

def progresso_log(txt):
    linhas = [l for l in re.split(r'[\r\n]+', txt) if l.strip()]
    ult = linhas[-1] if linhas else ''
    for l in reversed(linhas[-15:]):
        m = re.findall(r'(\d+(?:[.,]\d+)?)\s*%', l)
        if m:
            return min(1.0, float(m[-1].replace(',', '.')) / 100), ult
        m = re.search(r'\b(\d+)\s*(?:de|/)\s*(\d+)\b', l)
        if m and int(m.group(2)) > 0 and int(m.group(1)) <= int(m.group(2)):
            return int(m.group(1)) / int(m.group(2)), ult
    return None, ult

def tarefas(ep, n=12):
    out = []
    for js in sorted(glob.glob(os.path.join(ep, 'work', 'tarefas', '*.json')), reverse=True)[:40]:
        try:
            t = json.load(open(js, encoding='utf-8'))
        except Exception:
            continue
        if t.get('status') == 'rodando' and not vivo(t.get('tarefa_pid')):
            t['status'] = 'interrompida'
            try:
                json.dump(t, open(js, 'w', encoding='utf-8'), ensure_ascii=False)
            except Exception:
                pass
        p, ult = progresso_log(rabo(t.get('log', '')))
        t['prog'] = p if t['status'] == 'rodando' else (1.0 if t['status'] == 'ok' else p)
        t['ult'] = ult[-140:]
        t['eta'] = eta(js, p) if (t['status'] == 'rodando' and p is not None) else None
        t['dur'] = (t.get('fim') or time.time()) - t.get('inicio', time.time())
        out.append(t)
    return out[:n]

def prog_transcricao(ep):
    """(progresso 0..1 ou None, texto): ultima palavra do work/ep_words.json sobre a duracao do video."""
    w = os.path.join(ep, 'work'); wj = os.path.join(w, 'ep_words.json')
    if not os.path.exists(wj):
        return None, 'preparando o audio'
    try:
        txt = rabo(wj, 4000)
        tt = int(re.findall(r'"start":\s*(\d+)', txt)[-1]) / 1000
        epj = json.loads(ler(os.path.join(w, 'ep.json')) or '{}')
        d = duracao(os.path.join(ep, epj.get('source', ''))) or 1
        return min(1.0, tt / d), '%d de %d min' % (tt // 60, d // 60)
    except Exception:
        return None, 'rodando'

def trabalhos(ep, tars):
    w = os.path.join(ep, 'work'); out = []; agora = time.time()
    for t in tars:
        if t['status'] == 'rodando':
            j = {'id': t['id'], 'nome': t['nome'], 'prog': t['prog'], 'eta': t['eta'], 'det': t['ult'], 'painel': True}
            if t['nome'].startswith('Transcrever o epis') and t['prog'] is None:
                j['prog'], j['det'] = prog_transcricao(ep)
                j['eta'] = eta(ep + 'transc', j['prog']) if j['prog'] is not None else None
            out.append(j)
    wj, lg = os.path.join(w, 'ep_words.json'), os.path.join(w, 'transcrever.log')
    if os.path.exists(wj) and agora - os.path.getmtime(wj) < 180 and not re.search(r'^ok ', ler(lg), re.M) and not any('Transcrever o epis' in t['nome'] for t in out):
        p, det = prog_transcricao(ep)
        out.append({'nome': 'Transcricao do episodio', 'prog': p, 'eta': eta(ep + 'transc', p) if p is not None else None, 'det': det})
    for tmp in glob.glob(os.path.join(ep, 'Recursos', 'Mascaras', '*', 'tmp_*')):
        fs = len(glob.glob(os.path.join(tmp, 'f*.png'))); ms = len(glob.glob(os.path.join(tmp, 'm*_m.png')))
        if fs and agora - os.path.getmtime(tmp) < 600:
            p = ms / fs; corte = os.path.basename(os.path.dirname(tmp))
            out.append({'nome': 'Recorte da pessoa %s' % corte, 'prog': p, 'eta': eta('mask' + tmp, p), 'det': '%d de %d quadros' % (ms, fs)})
    for lgf in glob.glob(os.path.join(w, '*.log')) + glob.glob(os.path.join(w, 'motion', '*.log')):
        if os.path.basename(lgf) == 'transcrever.log' or agora - os.path.getmtime(lgf) > 120:
            continue
        txt = rabo(lgf)
        if re.search(r'fim codigo', txt[-200:]):
            continue
        p, ult = progresso_log(txt)
        out.append({'nome': os.path.basename(lgf).replace('.log', '').replace('_', ' '), 'prog': p,
                    'eta': eta(lgf, p) if p is not None else None, 'det': ult[-110:] or 'rodando'})
    return out

# ---------- ferramentas (botoes que rodam os scripts) ----------
def sem_acento(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    s = re.sub(r'\(.*?\)|"[^"]*"', '', s)
    return re.sub(r'[^A-Za-z0-9 ,-]+', '', s).strip()[:60] or 'Corte'

def cortes_json(ep):
    try:
        return [c[0] for c in json.load(open(os.path.join(ep, 'work', 'cortes.json'), encoding='utf-8'))]
    except Exception:
        return []

def S(nome):
    return os.path.join(SCRIPTS, nome)

USA_AFTER = {'gen', 'broll', 'qa'}
FERRAMENTAS = {
    # chave: (nome, por corte?, precisa After?, descricao)
    'transcrever_ep': ('Transcrever o episodio', False, 'Transcreve o episodio inteiro por palavra (demora; ~1/5 da duracao).'),
    'folhas_ep': ('Folhas de quadros do episodio', False, '1 quadro a cada 30 s com a hora: para achar propaganda e telas do editor.'),
    'conferir': ('Conferir emendas dos cortes', False, 'Junta os trechos de cada corte e transcreve (work\\IGxx_chk.txt).'),
    'plan_pr': ('Calcular enquadramento', False, 'Tira as pausas e acha o rosto em cada plano (pr_plan.json).'),
    'ouvir': ('Ouvir um trecho', False, 'Transcreve um trecho do episodio (ex.: 1234.5:1240) para conferir emenda.'),
    'xml_reframe': ('Ler o corte aprovado (XML)', True, 'Le o XML exportado do Premiere (work\\IGxx_revisado.xml).'),
    'rastrear': ('Rastrear o rosto', True, 'Segue o rosto quadro a quadro (alguns minutos).'),
    'transcrever': ('Transcrever o corte', True, 'Transcreve o video rastreado por palavra.'),
    'mascaras': ('Recortar a pessoa', True, 'Recortes para as letras atras (trechos do "behind" da cfg).'),
    'gen': ('Montar a comp no After', True, 'Recria a comp do corte no After (o After precisa estar aberto).'),
    'broll': ('Colocar os B-rolls', True, 'Coloca os B-rolls do IGxx_broll.json na comp.'),
    'qa': ('Conferencia (folhas)', True, 'Exporta 1 quadro a cada 1,5 s e monta as folhas de conferencia.'),
}

def comando(ep, chave, ig, args):
    w = os.path.join(ep, 'work')
    def precisa(cond, msg):
        if not cond:
            raise ValueError(msg)
    precisa(os.path.exists(os.path.join(w, 'ep.json')), 'Falta o work\\ep.json deste episodio (a IA cria na preparacao).')
    if chave == 'transcrever_ep':
        return [PY, S('transcrever_ep.py')]
    if chave == 'folhas_ep':
        return [PY, S('folhas_ep.py'), '--cada', str(args.get('cada') or 30)]
    if chave in ('conferir', 'plan_pr'):
        lista = args.get('cortes') or cortes_json(ep)
        precisa(lista, 'Ainda nao ha work\\cortes.json (a IA escolhe os cortes primeiro).')
        return [PY, S('conferir.py' if chave == 'conferir' else 'plan_pr.py'), ','.join(lista)]
    if chave == 'ouvir':
        tr = str(args.get('trecho', '')).replace(' ', '')
        precisa(re.match(r'^\d+(\.\d+)?:\d+(\.\d+)?$', tr), 'Escreva o trecho como inicio:fim em segundos, ex.: 1234.5:1240')
        return [PY, S('ouvir.py'), tr]
    precisa(re.match(r'^IG\d+$', ig or ''), 'Escolha o corte.')
    if chave == 'xml_reframe':
        precisa(os.path.exists(os.path.join(w, ig + '_revisado.xml')), f'Falta exportar o XML do {ig} do Premiere (a IA faz pelo Edit Link).')
        return [PY, S('xml_reframe.py'), ig]
    if chave == 'rastrear':
        precisa(os.path.exists(os.path.join(w, 'reframe_' + ig + '.json')), f'Falta ler o corte aprovado do {ig} (botao "Ler o corte aprovado").')
        return [PY, S('rastrear.py'), ig, sem_acento(args.get('titulo') or ig)]
    if chave == 'transcrever':
        precisa(glob.glob(os.path.join(ep, 'Rastreados', ig + '*.mp4')), f'Falta rastrear o rosto do {ig}.')
        return [PY, S('transcrever.py'), ig]
    cfg = cfg_de(ep, ig)
    if chave == 'mascaras':
        precisa(cfg.get('behind'), f'A cfg do {ig} ainda nao tem "behind" (letras atras).')
        return [PY, S('mascaras.py'), ig] + ['%.2f:%.2f' % (b[0], b[1]) for b in cfg['behind']]
    if chave == 'gen':
        precisa(cfg, f'Falta o roteiro da edicao (motion\\{ig}_cfg.json): a IA escreve.')
        precisa(os.path.exists(os.path.join(w, 'motion', ig + '_words.json')), f'Falta transcrever o {ig}.')
        return [PY, S('gen.py'), ig, '--run']
    if chave == 'broll':
        precisa(os.path.exists(os.path.join(w, 'motion', ig + '_broll.json')), f'Falta a lista de B-rolls (motion\\{ig}_broll.json).')
        return [PY, S('broll.py'), ig]
    if chave == 'qa':
        precisa(glob.glob(os.path.join(w, 'motion', ig + '_build*.jsx')), f'A comp do {ig} ainda nao foi montada.')
        return [PY, S('qa.py'), ig]
    raise ValueError('Ferramenta desconhecida.')

def rodar(ep, chave, ig, args):
    if chave not in FERRAMENTAS:
        raise ValueError('Ferramenta desconhecida.')
    nome = FERRAMENTAS[chave][0] + (' ' + ig if FERRAMENTAS[chave][1] else '')
    with TRAVA:
        rod = [t for t in tarefas(ep, 40) if t['status'] == 'rodando']
        if any(t['nome'] == nome for t in rod):
            raise ValueError(f'"{nome}" ja esta rodando.')
        if chave in USA_AFTER:
            if not processos()['After Effects']:
                raise ValueError('Abra o After Effects antes (esta etapa usa o After).')
            if any(re.match(r'(Montar a comp|Colocar os B-rolls|Conferencia)', t['nome']) for t in rod):
                raise ValueError('Ja tem outra etapa usando o After. Espere terminar.')
        if chave == 'transcrever_ep' and any('Transcrever' in t['nome'] for t in rod):
            raise ValueError('Ja tem uma transcricao rodando (duas disputam a placa de video).')
        cmd = comando(ep, chave, ig, args)
        subprocess.Popen([PY, S('tarefa.py'), '--ep', ep, '--nome', nome, '--corte', ig or '', '--diario', '--'] + cmd,
                         cwd=os.path.join(ep, 'work'), creationflags=NOWIN)
    time.sleep(0.6)
    return f'"{nome}" comecou. Acompanhe em "Rodando agora".'

def cancelar(ep, tid):
    js = os.path.join(ep, 'work', 'tarefas', os.path.basename(tid) + '.json')
    t = json.load(open(js, encoding='utf-8'))
    if t.get('status') != 'rodando':
        return 'Essa tarefa nao esta rodando.'
    t['status'] = 'cancelada'; json.dump(t, open(js, 'w', encoding='utf-8'), ensure_ascii=False)
    for pid in (t.get('pid'), t.get('tarefa_pid')):
        if pid:
            run(['taskkill', '/T', '/F', '/PID', str(pid)])
    return f'"{t["nome"]}" cancelada.'

# ---------- IA (Claude / Codex) ----------
def trava_ia(ep):
    t = ler(os.path.join(ep, 'work', '.em_edicao.json'))
    try:
        t = json.loads(t)
    except Exception:
        return None
    return t if vivo(t.get('pid')) else None

def abrir_ia(ep, agente, tarefa, corte, recado, forcar=False):
    agente = 'codex' if agente == 'codex' else 'claude'
    tarefa = str(tarefa or '1')
    if tarefa not in TAREFAS_IA:
        raise ValueError('Tarefa desconhecida.')
    if tarefa in ('4', '5', '6', '7') and not re.match(r'^IG\d+$', corte or ''):
        raise ValueError('Escolha o corte para esta tarefa.')
    viva = trava_ia(ep)
    if viva and not forcar:
        return {'pergunta': f'O {viva.get("agente")} ja esta editando este episodio desde {viva.get("inicio")} (janela aberta). '
                            'Duas IAs no mesmo episodio estragam o trabalho uma da outra. Abrir mesmo assim?'}
    args = ['powershell', '-NoExit', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(KIT, 'editar_cortes.ps1'),
            '-Agente', agente, '-Ep', ep, '-Tarefa', tarefa, '-Direto']
    if corte:
        args += ['-Corte', corte]
    if recado:
        args += ['-Recado', recado.replace('"', "'")]
    subprocess.Popen(args, cwd=ep, creationflags=NEWCON)
    diario(ep, f'abriu o {agente.capitalize()} na tarefa "{TAREFAS_IA[tarefa]}"' + (f' ({corte})' if corte else '') + (f' com recado: {recado}' if recado else ''))
    return {'msg': f'{agente.capitalize()} abrindo numa janela nova: {TAREFAS_IA[tarefa]}' + (f' ({corte})' if corte else '') + '.'}

# ---------- decisoes, recados e aprendizados ----------
def decidir(ep, ig, decisao, nota, lista=False):
    """Grava a decisao do usuario na coluna Premiere do ESTADO. lista=True: aprovacao da LISTA (antes de montar)."""
    pe = os.path.join(ep, 'work', 'ESTADO.md'); est = ler(pe)
    ok = decisao == 'aprovado'
    sim, nao = ('LISTA APROVADA', 'FORA DA LISTA') if lista else ('APROVADO', 'REPROVADO')
    dito = ('aprovado NA LISTA' if ok else 'FORA DA LISTA') if lista else ('APROVADO' if ok else 'REPROVADO')
    if not est:
        raise ValueError('Nao achei o ESTADO deste episodio.')
    linhas = est.splitlines(); cab = None; idx = None; feito_ = False
    for i, l in enumerate(linhas):
        if l.strip().startswith('|') and re.search(r'\bCorte\b', l) and re.search(r'Premiere', l, re.I):
            cab = [c.strip() for c in l.strip().strip('|').split('|')]
            idx = next((k for k, c in enumerate(cab) if re.search('premiere', c, re.I)), None)
            continue
        if cab and idx is not None and re.match(r'^\|\s*' + re.escape(ig) + r'\s*\|', l.strip()):
            cel = [c.strip() for c in l.strip().strip('|').split('|')]
            hoje = datetime.date.today().isoformat()
            cel[idx] = f'{sim} ({hoje})' if ok else f'{nao} ({hoje})' + (f': {nota}' if nota else '')
            linhas[i] = '| ' + ' | '.join(c.replace('|', '/') for c in cel) + ' |'; feito_ = True; break
    if not feito_:
        raise ValueError(f'Nao achei a linha do {ig} na tabela de cortes do ESTADO.')
    open(pe, 'w', encoding='utf-8').write('\n'.join(linhas) + '\n')
    txt = f'{ig} {dito} pelo usuario no painel' + (f': {nota}' if nota else '')
    diario(ep, txt)
    recado_add(ep, txt + '. Atualize o PROXIMO PASSO do ESTADO de acordo.')
    return f'{ig}: {dito.lower()}. Anotei no ESTADO, no DIARIO e deixei recado para a IA.'

# ---------- player da lista de cortes (assistir antes de aprovar; toca o video do episodio aos pedacos) ----------
PALAVRAS = {}

def palavras_ep(ep):
    p = os.path.join(ep, 'work', 'ep_words.json')
    try:
        mt = os.path.getmtime(p)
    except OSError:
        return []
    if PALAVRAS.get(p, (0,))[0] != mt:
        W = []
        for l in open(p, encoding='utf-8', errors='ignore'):
            m = re.match(r'\{"start":(\d+),"end":(\d+),"text":"(.*)"\}\s*$', l.strip())
            if m and m.group(3).strip() and not m.group(3).startswith('['):
                W.append((int(m.group(1)) / 1000, m.group(3).strip()))
        PALAVRAS[p] = (mt, W)
    return PALAVRAS[p][1]

def proposta(ep):
    """Cortes para assistir: o mais recente entre work/cortes.json (bordas refinadas) e work/cortes_bruto.json (proposta)."""
    arqs = [os.path.join(ep, 'work', n) for n in ('cortes.json', 'cortes_bruto.json')]
    arqs = sorted((p for p in arqs if os.path.exists(p)), key=os.path.getmtime)
    if not arqs:
        return None
    p = arqs[-1]; nome = os.path.basename(p)
    try:
        lista = json.load(open(p, encoding='utf-8'))
    except Exception:
        return None
    W = palavras_ep(ep); out = []
    for c in lista:
        tr = [{'a': float(a), 'b': float(b), 'txt': ' '.join(w for t, w in W if a - 0.05 <= t < b)} for a, b in c[2]]
        out.append({'ig': c[0], 'titulo': c[1], 'trechos': tr, 'dur': round(sum(t['b'] - t['a'] for t in tr), 1)})
    return {'arquivo': nome, 'cortes': out}

def video_ep(ep):
    try:
        src = json.loads(ler(os.path.join(ep, 'work', 'ep.json')) or '{}').get('source', '')
    except Exception:
        src = ''
    p = os.path.join(ep, src) if src else ''
    return p if p and os.path.isfile(p) else None

def faixa(cab, tam):
    """Cabecalho Range ('bytes=a-b') -> (inicio, fim) dentro do arquivo; None se impossivel."""
    if not cab:
        return 0, tam - 1
    m = re.match(r'bytes=(\d*)-(\d*)', cab.strip())
    if not m or (not m.group(1) and not m.group(2)):
        return 0, tam - 1
    if not m.group(1):
        return max(0, tam - int(m.group(2))), tam - 1
    a = int(m.group(1)); b = min(int(m.group(2)) if m.group(2) else tam - 1, tam - 1)
    return None if a >= tam or a > b else (a, b)

def recado_add(ep, texto):
    p = os.path.join(ep, 'work', 'RECADOS.md')
    novo = not os.path.exists(p)
    with open(p, 'a', encoding='utf-8') as f:
        if novo:
            f.write('# RECADOS DO USUARIO PARA A IA\n"- [ ]" = ainda nao cumprido. A IA le no comeco da sessao, cumpre e marca "- [x]".\n\n')
        f.write(f'- [ ] {agora_txt()} — {texto.strip()}\n')

def recados(ep):
    return [l.strip()[2:] for l in ler(os.path.join(ep, 'work', 'RECADOS.md')).splitlines() if re.match(r'^\s*- \[[ x]\]', l)][-8:]

def aprendizado_add(texto, ep):
    p = os.path.join(KIT, 'AGENTS.md'); md = ler(p)
    linha = f'- {datetime.date.today().isoformat()} — {texto.strip()} (anotado pelo usuario no Painel, episodio {os.path.basename(ep)})'
    m = re.search(r'\n## Armadilhas', md)
    md = md[:m.start()] + '\n' + linha + md[m.start():] if m else md.rstrip() + '\n' + linha + '\n'
    open(p, 'w', encoding='utf-8').write(md)
    diario(ep, 'regra nova anotada no manual (Aprendizados): ' + texto.strip())
    return 'Regra anotada no manual. Toda IA vai ler antes do proximo corte.'

def aprendizados():
    md = ler(os.path.join(KIT, 'AGENTS.md'))
    m = re.search(r'## Aprendizados.*?\n(.*?)(\n## |\Z)', md, re.S)
    return [l[2:] for l in (m.group(1) if m else '').splitlines() if l.startswith('- ')][-6:]

def preparar(pasta):
    pasta = pasta.strip().strip('"').rstrip('\\/')
    if not os.path.isdir(pasta):
        raise ValueError('Pasta nao encontrada.')
    r = run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(KIT, 'editar_cortes.ps1'), '-Ep', pasta, '-SoPreparar'], 120)
    ok = os.path.exists(os.path.join(pasta, 'work', 'ESTADO.md'))
    try:
        with open(os.path.join(KIT, 'preparar_pasta.log'), 'a', encoding='utf-8') as f:
            f.write(f'{agora_txt()} | {pasta} | {"ok" if ok else "ERRO"} (Painel)\n')
    except Exception:
        pass
    if not ok:
        raise ValueError('Nao consegui preparar: ' + (r.stdout + r.stderr)[-300:])
    episodios(True)
    sem_video = not any(f.lower().endswith(('.mp4', '.mov', '.mkv')) for f in os.listdir(pasta))
    return {'msg': 'Pasta preparada.' + (' ATENCAO: ainda nao ha video do episodio nela.' if sem_video else ''), 'ep': os.path.normpath(pasta)}

def escolher_pasta():
    ps = ("Add-Type -AssemblyName System.Windows.Forms; $f = New-Object System.Windows.Forms.FolderBrowserDialog; "
          "$f.Description = 'Escolha a pasta do episodio'; $f.SelectedPath = 'D:\\'; "
          "if ($f.ShowDialog((New-Object System.Windows.Forms.Form -Property @{TopMost=$true})) -eq 'OK') { [Console]::OutputEncoding=[Text.Encoding]::UTF8; $f.SelectedPath }")
    r = subprocess.run(['powershell', '-NoProfile', '-STA', '-Command', ps], capture_output=True, text=True, encoding='utf-8', errors='ignore', creationflags=NOWIN, timeout=600)
    return r.stdout.strip()

def abrir(ep, alvo, extra=''):
    if alvo == 'pasta':
        os.startfile(ep); return 'Pasta aberta.'
    if alvo == 'premiere':
        p = glob.glob(os.path.join(ep, '*.prproj'))
        if not p:
            raise ValueError('Nao ha projeto do Premiere na pasta.')
        os.startfile(p[0]); return 'Abrindo o Premiere.'
    if alvo == 'after':
        epj = json.loads(ler(os.path.join(ep, 'work', 'ep.json')) or '{}')
        p = os.path.join(ep, epj.get('aep', '')) if epj.get('aep') else ''
        p = p if p and os.path.exists(p) else (glob.glob(os.path.join(ep, '*.aep')) or [''])[0]
        if not p:
            raise ValueError('Ainda nao ha projeto do After (.aep) na pasta.')
        os.startfile(p); return 'Abrindo o After Effects.'
    if alvo == 'cortes':
        d = os.path.join(ep, 'Cortes'); os.makedirs(d, exist_ok=True); os.startfile(d); return 'Pasta dos cortes aberta.'
    if alvo == 'log':
        p = os.path.join(ep, 'work', 'tarefas', os.path.basename(extra) + '.log')
        if os.path.exists(p):
            os.startfile(p); return 'Log aberto.'
    raise ValueError('Nao sei abrir isso.')

def checagem(ep):
    fs = os.listdir(ep)
    try:
        livre = shutil.disk_usage(ep).free / 1e9
    except Exception:
        livre = 0
    w = os.path.join(ep, 'work'); ap = processos()
    return [
        {'n': 'Premiere aberto', 'ok': ap['Premiere']},
        {'n': 'After aberto', 'ok': ap['After Effects']},
        {'n': 'Projeto do Premiere', 'ok': any(f.lower().endswith('.prproj') for f in fs)},
        {'n': 'Video do episodio', 'ok': any(f.lower().endswith(('.mp4', '.mov', '.mkv')) for f in fs)},
        {'n': 'Configuracao (ep.json)', 'ok': os.path.exists(os.path.join(w, 'ep.json'))},
        {'n': 'Transcricao do episodio', 'ok': os.path.exists(os.path.join(w, 'ep_t20.txt'))},
        {'n': 'Espaco livre %d GB' % livre, 'ok': livre >= 20},
    ]

# ---------- resumo de um episodio ----------
def resumo(ep, detalhe=False):
    w = os.path.join(ep, 'work'); pe = os.path.join(w, 'ESTADO.md')
    try:
        mt = os.path.getmtime(pe)
    except Exception:
        mt = 0
    est = ler(pe); sec = secoes(est)
    titulo = (est.splitlines() or [''])[0].lstrip('# ').replace('ESTADO DA EDICAO -', '').strip()
    atual = re.search(r'Atualizado:\s*(.*)', est)
    _, onde = acha(sec, r'ENCERRADO|Onde paramos')
    _, prox = acha(sec, r'PR.?XIMO PASSO')
    _, ctxt = acha(sec, r'^Cortes')
    cab, rows = tabela(ctxt)
    cortes = [etapas_corte(ep, cab, r, w) for r in rows if r and re.match(r'\s*IG\d+', r[0], re.I)]
    etapa = re.search(r'Etapa do FLUXO:\s*(.*)', onde)
    aguarda = bool(re.match(r'\W*(\d+[.)]\s*)?(aguard|esper|o usu.rio (assiste|aprova|baixa|decide)|pedir permiss|pe.a ao usu)', prox, re.I))
    prog = sum(c['prog'] for c in cortes) / len(cortes) if cortes else 0
    tars = tarefas(ep)
    r = {'ep': ep, 'nome': os.path.basename(ep), 'pai': os.path.basename(os.path.dirname(ep)), 'titulo': titulo,
         'atualizado': atual.group(1).strip() if atual else '', 'mtime': mt, 'etapa': etapa.group(1).strip() if etapa else '',
         'prox': prox, 'aguarda': aguarda, 'prog': prog, 'n': len(cortes),
         'prontos': sum(1 for c in cortes if c['etapas'][-1]), 'trab': trabalhos(ep, tars), 'ia': trava_ia(ep)}
    if detalhe:
        imgs = []
        for pat in ('work/motion/qa/*.jpg', 'work/analise/*.jpg', 'work/analise/*.png'):
            imgs += glob.glob(os.path.join(ep, *pat.split('/')))
        imgs = sorted(imgs, key=os.path.getmtime, reverse=True)[:6]
        r.update({'onde': onde, 'cortes': cortes, 'etapas_nomes': ETAPAS, 'hist': [t for t in tars if t['status'] != 'rodando'][:8],
                  'diario': [l for l in ler(os.path.join(w, 'DIARIO.md')).splitlines() if l.strip().startswith(('-', '|'))][-8:],
                  'recados': recados(ep), 'checagem': checagem(ep), 'proposta': proposta(ep), 'tem_video': bool(video_ep(ep)),
                  'imgs': [{'p': os.path.relpath(i, ep).replace('\\', '/'), 'm': os.path.getmtime(i)} for i in imgs]})
    else:
        r['mini'] = [c['prog'] for c in cortes]
    return r

def status(sel):
    eps = episodios(); lista = []
    for e in eps:
        try:
            lista.append(resumo(e))
        except Exception as ex:
            lista.append({'ep': e, 'nome': os.path.basename(e), 'erro': str(ex), 'prog': 0, 'mtime': 0})
    lista.sort(key=lambda x: -x.get('mtime', 0))
    if not sel or sel not in eps:
        sel = lista[0]['ep'] if lista else ''
    det = None
    if sel:
        try:
            det = resumo(sel, True)
        except Exception as ex:
            det = {'ep': sel, 'erro': str(ex)}
    return {'lista': lista, 'sel': sel, 'det': det, 'apps': processos(), 'ponte': ponte_estado(), 'hora': time.strftime('%H:%M:%S'),
            'ferramentas': {k: {'nome': v[0], 'corte': v[1], 'desc': v[2]} for k, v in FERRAMENTAS.items()},
            'tarefas_ia': TAREFAS_IA, 'aprendizados': aprendizados(), 'software': software()}

# ---------- aba Software: o painel se desenvolvendo (docs/ROADMAP.md, git, esteira testes/ci.py) ----------
DOCS = os.path.join(KIT, 'docs')
CI_JSON, CI_LOG = os.path.join(KIT, 'testes', 'ultimo_ci.json'), os.path.join(KIT, 'testes', 'ultimo_ci.log')
GIT = {'t': 0, 'log': []}

def roadmap(txt):
    fases, prox = [], None
    for l in txt.splitlines():
        m = re.match(r'^##\s+(Fase.*?)(?:\s+·.*)?$', l)
        if m:
            fases.append({'titulo': m.group(1).strip(), 'itens': [], 'feitos': 0, 'total': 0}); continue
        m = re.match(r'^\s*- \[([ xX])\]\s+(.*?)\s*(?:\(~\s*([^)]*)\))?\s*$', l)
        if m and fases:
            it = {'txt': m.group(2).strip(), 'feito': m.group(1) != ' ', 'tempo': (m.group(3) or '').strip()}
            f = fases[-1]; f['itens'].append(it); f['total'] += 1; f['feitos'] += it['feito']
            if not it['feito'] and prox is None:
                prox = {'fase': f['titulo'], 'txt': it['txt'], 'tempo': it['tempo']}
    return {'fases': fases, 'proximo': prox}

def software():
    if time.time() - GIT['t'] > 30:
        try:
            r = run(['git', '-C', KIT, 'log', '-8', '--format=%h|%cr|%s'])
            GIT['log'] = [dict(zip(('h', 'quando', 'msg'), l.split('|', 2))) for l in r.stdout.splitlines() if l.count('|') >= 2]
            GIT['sujo'] = len([l for l in run(['git', '-C', KIT, 'status', '--porcelain']).stdout.splitlines() if l.strip()])
        except Exception:
            pass
        GIT['t'] = time.time()
    try:
        ci = json.loads(ler(CI_JSON) or 'null')
    except Exception:
        ci = None
    rodando = bool(ci and ci.get('rodando') and vivo(ci.get('pid')))
    return {'roadmap': roadmap(ler(os.path.join(DOCS, 'ROADMAP.md'))), 'commits': GIT['log'], 'pendentes': GIT.get('sujo', 0),
            'ci': ci, 'ci_rodando': rodando, 'docs': sorted(os.path.relpath(p, KIT).replace('\\', '/') for p in glob.glob(os.path.join(DOCS, '**', '*.md'), recursive=True))}

def rodar_ci():
    if software()['ci_rodando']:
        raise ValueError('A esteira ja esta rodando.')
    with open(CI_LOG, 'w', encoding='utf-8') as f:
        p = subprocess.Popen([PY, os.path.join(KIT, 'testes', 'ci.py')], cwd=KIT, stdout=f, stderr=subprocess.STDOUT, creationflags=NOWIN,
                             env=dict(os.environ, PYTHONIOENCODING='utf-8'))
    json.dump({'rodando': True, 'pid': p.pid, 'inicio': time.time()}, open(CI_JSON, 'w', encoding='utf-8'))
    return 'Esteira rodando (testes do software).'

def desenvolver(agente, recado, ep_teste):
    prox = software()['roadmap']['proximo']
    if not prox:
        raise ValueError('O ROADMAP nao tem item aberto. Combine com a IA o proximo passo.')
    pedido = (f'DESENVOLVIMENTO DO SOFTWARE Kit Cortes (pasta {KIT}). Leia docs/METODO.md (metodo Fabio Akita: obrigatorio), '
              f'docs/ARQUITETURA.md, docs/ROADMAP.md e docs/decisoes/. Faca SO o proximo item do ROADMAP: "{prox["txt"]}" ({prox["fase"]}). '
              'Teste primeiro (testes/), rode python testes/ci.py, commit pequeno so com tudo verde, marque o item no ROADMAP, '
              'registre obstaculos em Armadilhas do software (ARQUITETURA) e regras de edicao nos Aprendizados do AGENTS.md. '
              'Nunca renderize; download e mudancas fora do kit so com permissao. '
              + (f'Para teste real use o episodio {ep_teste}. ' if ep_teste else '') + 'Mostre o resultado ao usuario e PARE.')
    if recado:
        pedido += ' RECADO DO USUARIO (vale mais que o ROADMAP): ' + recado
    arq = os.path.join(tempfile.gettempdir(), 'kit_pedido_dev.txt')
    open(arq, 'w', encoding='utf-8').write(pedido)
    subprocess.Popen(['powershell', '-NoExit', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(KIT, 'desenvolver.ps1'),
                      '-Agente', 'codex' if agente == 'codex' else 'claude', '-PedidoArquivo', arq], cwd=KIT, creationflags=NEWCON)
    return f'{"Codex" if agente == "codex" else "Claude"} abrindo no kit para: {prox["txt"]}.'

def acao(d):
    a = d.get('acao'); ep = d.get('ep', '')
    if a == 'escolher_pasta':
        return {'pasta': escolher_pasta()}
    if a == 'instalar_ponte':
        return {'msg': instalar_ponte()}
    if a == 'ci':
        return {'msg': rodar_ci()}
    if a == 'desenvolver':
        return {'msg': desenvolver(d.get('agente'), d.get('recado', '').strip(), ep if ep in episodios() else '')}
    if a == 'abrir_doc':
        alvo = os.path.realpath(os.path.join(KIT, d.get('p', '')))
        if not (alvo.startswith(os.path.realpath(KIT) + os.sep) and os.path.isfile(alvo)):
            raise ValueError('Arquivo invalido.')
        os.startfile(alvo); return {'msg': 'Abrindo ' + os.path.basename(alvo)}
    if a == 'preparar':
        return preparar(d.get('pasta', ''))
    if ep not in episodios():
        raise ValueError('Episodio desconhecido.')
    if a == 'rodar':
        return {'msg': rodar(ep, d.get('ferramenta'), d.get('corte', ''), d.get('args') or {})}
    if a == 'cancelar':
        return {'msg': cancelar(ep, d.get('id', ''))}
    if a == 'abrir_ia':
        return abrir_ia(ep, d.get('agente'), d.get('tarefa'), d.get('corte', ''), d.get('recado', ''), bool(d.get('forcar')))
    if a == 'decidir':
        return {'msg': decidir(ep, d.get('corte', ''), d.get('decisao'), d.get('nota', '').strip(), bool(d.get('lista')))}
    if a == 'recado':
        if not d.get('texto', '').strip():
            raise ValueError('Escreva o recado.')
        recado_add(ep, d['texto']); return {'msg': 'Recado guardado. A IA le na proxima vez que abrir este episodio.'}
    if a == 'aprendizado':
        if not d.get('texto', '').strip():
            raise ValueError('Escreva a regra.')
        return {'msg': aprendizado_add(d['texto'], ep)}
    if a == 'abrir':
        return {'msg': abrir(ep, d.get('alvo'), d.get('id', ''))}
    raise ValueError('Acao desconhecida.')

# ---------- servidor ----------
def pagina():
    for base in (KIT_PAINEL, PASTA_APP, PASTA_RECURSOS):
        p = os.path.join(base, 'painel_todos.html')
        if os.path.exists(p):
            return open(p, encoding='utf-8').read().replace('__TOKEN__', TOKEN)
    return '<h1>painel_todos.html nao encontrado</h1>'

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def envia(self, cod, tipo, dados, cache=False):
        self.send_response(cod); self.send_header('Content-Type', tipo)
        self.send_header('Cache-Control', 'max-age=86400' if cache else 'no-store'); self.end_headers(); self.wfile.write(dados)
    def js(self, obj, cod=200):
        self.envia(cod, 'application/json; charset=utf-8', json.dumps(obj, ensure_ascii=False).encode('utf-8'))
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        if u.path == '/':
            return self.envia(200, 'text/html; charset=utf-8', pagina().encode('utf-8'))
        if u.path == '/status':
            try:
                return self.js(status(q.get('ep', [''])[0]))
            except Exception as e:
                return self.js({'erro': str(e)})
        if u.path == '/arquivo':
            ep = q.get('ep', [''])[0]; rel = q.get('p', [''])[0]
            if ep in episodios():
                alvo = os.path.realpath(os.path.join(ep, rel))
                if alvo.startswith(os.path.realpath(ep) + os.sep) and os.path.isfile(alvo) and alvo.lower().endswith(('.jpg', '.png')):
                    return self.envia(200, 'image/png' if alvo.lower().endswith('.png') else 'image/jpeg', open(alvo, 'rb').read(), cache=True)
        if u.path == '/video':
            ep = q.get('ep', [''])[0]
            v = video_ep(ep) if ep in episodios() else None
            if not v:
                return self.envia(404, 'text/plain', b'sem video')
            return self.video(v)
        if u.path == '/log':
            ep = q.get('ep', [''])[0]; tid = os.path.basename(q.get('id', [''])[0])
            if ep in episodios():
                return self.envia(200, 'text/plain; charset=utf-8', rabo(os.path.join(ep, 'work', 'tarefas', tid + '.log'), 20000).encode('utf-8'))
        if u.path == '/ping':
            return self.envia(200, 'text/plain', b'painel-cortes')
        self.envia(404, 'text/plain', b'nao achei')
    def video(self, v):
        tam = os.path.getsize(v); fx = faixa(self.headers.get('Range'), tam)
        if fx is None:
            self.send_response(416); self.send_header('Content-Range', 'bytes */%d' % tam); self.end_headers(); return
        a, b = fx; parcial = bool(self.headers.get('Range'))
        self.send_response(206 if parcial else 200)
        self.send_header('Content-Type', 'video/mp4'); self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(b - a + 1))
        if parcial:
            self.send_header('Content-Range', 'bytes %d-%d/%d' % (a, b, tam))
        self.end_headers()
        try:
            with open(v, 'rb') as f:
                f.seek(a); falta = b - a + 1
                while falta > 0:
                    bloco = f.read(min(1 << 20, falta))
                    if not bloco:
                        break
                    self.wfile.write(bloco); falta -= len(bloco)
        except (ConnectionError, OSError):
            pass   # o navegador fecha a conexao quando pula para outro trecho: normal
    def do_POST(self):
        origem = self.headers.get('Origin', '')
        if self.headers.get('X-Token') != TOKEN or (origem and origem not in ('http://localhost:%d' % PORT, 'http://127.0.0.1:%d' % PORT)):
            return self.js({'erro': 'acesso negado'}, 403)
        try:
            d = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0) or 0)) or b'{}')
            return self.js(acao(d))
        except ValueError as e:
            return self.js({'erro': str(e)})
        except Exception as e:
            return self.js({'erro': 'Falhou: %s' % e})

def porta_ocupada():
    try:
        with socket.create_connection(('127.0.0.1', PORT), 0.5) as s:
            s.sendall(b'GET /ping HTTP/1.0\r\n\r\n'); return b'painel-cortes' in s.recv(500)
    except Exception:
        return False

def navegador():
    for p in (r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
              r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe'):
        if os.path.exists(p):
            return p
    return None

def janela():
    url = 'http://localhost:%d/' % PORT; nav = navegador()
    if not nav:
        import webbrowser; webbrowser.open(url); return None
    perfil = os.path.join(os.environ.get('LOCALAPPDATA', tempfile.gettempdir()), 'PainelCortes', 'janela')
    os.makedirs(perfil, exist_ok=True)
    return subprocess.Popen([nav, '--app=' + url, '--user-data-dir=' + perfil, '--window-size=1560,980', '--no-first-run',
                             '--disable-features=Translate', '--no-default-browser-check'])

def principal():
    if porta_ocupada():
        if '--sem-janela' not in sys.argv:
            janela()
        return
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), H)
    threading.Thread(target=varrer, daemon=True).start()
    if '--sem-janela' in sys.argv:
        try:
            print('Painel em http://localhost:%d' % PORT)
        except Exception:
            pass
        srv.serve_forever()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    p = janela()
    if p is None:
        while True:
            time.sleep(3600)
    p.wait()
    lock = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'PainelCortes', 'janela', 'lockfile')
    while os.path.exists(lock):
        try:
            os.remove(lock); break
        except Exception:
            time.sleep(2)
    srv.shutdown()

if __name__ == '__main__':
    fonte = os.path.join(KIT_PAINEL, 'painel_todos.py')
    if CONGELADO and os.path.exists(fonte) and '--embutido' not in sys.argv:
        # o .exe roda a versao do kit (assim as melhorias valem sem gerar o .exe de novo); se falhar, usa a embutida
        try:
            import runpy
            runpy.run_path(fonte, run_name='__painel__')['principal']()
            sys.exit(0)
        except SystemExit:
            raise
        except Exception:
            pass
    principal()
