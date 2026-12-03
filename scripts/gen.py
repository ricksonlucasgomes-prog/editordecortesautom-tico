"""PASSO 3f — gen.py IG01 [--run] : lê motion/IG01_cfg.json + motion/IG01_words.json e gera motion/IG01_build.jsx
(e os efeitos sonoros/trilha em motion/IG01_sfx_<n>/). Com --run, manda o script para o After aberto e monta a comp
no .aep do episódio (ep.json "aep"). Campos que faltam na cfg vêm do ep.json (palette, fonts, brandLine, ep, renderDir)."""
import json, os, re, sys, subprocess, time, glob, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep
EE = ep.load()
N = sys.argv[1]
HERE = EE['motion']
EP = EE['epDir']
cfg = json.load(open(HERE + N + '_cfg.json', encoding='utf-8'))
for k in ('palette', 'fonts'):
    cfg[k] = dict(EE.get(k, {}), **cfg.get(k, {}))
for k in ('brandLine', 'ep'):
    cfg.setdefault(k, EE.get(k, ''))
cfg.setdefault('outDir', EE.get('renderDir', 'Cortes/'))
cfg.setdefault('maskDir', 'Recursos/Mascaras/' + N + '/')
if not cfg.get('video'):
    cfg['video'] = sorted(glob.glob(EP + 'Rastreados/' + N + ' rastreado - *.mp4'))[-1].replace(chr(92), '/')
W = []
for l in open(HERE + N + '_words.json', encoding='utf-8', errors='ignore'):
    m = re.match(r'\{\s*"start":\s*(\d+),\s*"end":\s*(\d+),\s*"text":\s*"(.*)"\s*\}\s*$', l.strip())
    if m and m.group(3).strip(): W.append({'w': cfg.get('fix', {}).get(m.group(3).strip(), m.group(3).strip()), 't': int(m.group(1)) / 1000})
speech_end = cfg.get('speechEnd') or (W[-1]['t'] + 0.7)
DUR = round(speech_end + 3.3, 2)
HIDE = [(0, cfg['hookEnd'])] + ([] if cfg.get('lineStyle') == 'neon' else [(l[0] - 0.05, l[1]) for l in cfg['lines']]) + [(s[0] - 0.05, s[1]) for s in cfg.get('slams', []) + cfg.get('behind', [])] + [(g[1] - 0.05, g[2]) for g in cfg.get('grids', []) if g[0] == 'topic'] + [(f[0] - 0.05, f[1]) for f in cfg.get('flows', [])] + [(e['t0'] - 0.05, e['t1']) for e in cfg.get('ed', {}).get('scenes', [])] + [(i[0] - 0.05, i[4]) for i in (cfg.get('dyn') or {}).get('imp', [])] + [(l[0] - 0.05, l[1]) for l in (cfg.get('dyn') or {}).get('list', [])] + [(l[0] - 0.05, l[1]) for l in (cfg.get('dyn') or {}).get('stamps', [])] + [(a[0] - 0.05, a[6]) for a in (cfg.get('dyn') or {}).get('arrows', []) if cfg.get('arrowHideCaps', True)] + ([(t[0] - 0.05, t[1]) for t in cfg['tags'] if len(t) < 5 or t[4] is None] if cfg.get('tagHideCaps') else []) + [(l[0] - 0.05, l[1]) for l in (cfg.get('dyn') or {}).get('labels', []) if len(l) > 6 and l[6]] + [(speech_end, DUR)]
KEYW = set(cfg.get('kw', []))
def clean(w): return re.sub(r'[.,!;:]+$', '', w.upper().strip().replace("'", ''))
def hidden(t): return any(a <= t < b for a, b in HIDE)
words = [dict(w, u=clean(w['w'])) for w in W if clean(w['w']) and not hidden(w['t'])]
chunks, cur = [], []
for w in words:
    if cur:
        prev = cur[-1]; joined = ' '.join(x['u'] for x in cur + [w])
        if len(cur) >= cfg.get('maxWords', 4) or len(joined) > 22 or (w['t'] - prev['t']) > 0.9 or re.search(r'[.?!,]$', prev['w']) or any(prev['t'] < a <= w['t'] for a, b in HIDE):
            chunks.append(cur); cur = []
    cur.append(w)
if cur: chunks.append(cur)
caps = []
for k, ch in enumerate(chunks):
    tin = ch[0]['t'] - 0.06; nxt = chunks[k + 1][0]['t'] - 0.06 if k + 1 < len(chunks) else ch[-1]['t'] + 0.7
    tout = nxt if nxt - (ch[-1]['t'] + 0.75) < 0.5 else ch[-1]['t'] + 0.75
    for a, b in HIDE:
        if tin < a < tout: tout = a
    T = [round(x['t'], 3) for x in ch]; E = T[1:] + [round(tout, 3)]; KW = [1 if x['u'].rstrip('?') in KEYW else 0 for x in ch]
    caps.append({'text': ' '.join((re.sub(r'[.,!;:]+$', '', x['w'].strip()).lower() if cfg.get('capLower') else x['u']) for x in ch), 'tin': round(tin, 3), 'tout': round(min(tout, speech_end), 3), 'T': json.dumps(T), 'E': json.dumps(E), 'kw': any(KW), 'KW': json.dumps(KW)})
# efeitos sonoros (síntese própria, sem trilha)
sfx = [["whoosh", 0.05, 0.4], ["pop", 0.3, 0.35]] + [["pop", t[0], 0.3] for t in cfg['tags']] + [["impact" if l[3] == 'red' else "whoosh", l[0], 0.5] for l in cfg['lines']] \
      + [["impact", h[0], 0.45] for h in cfg.get('hits', [])] + [["impact", s[0], 0.6] for s in cfg.get('slams', []) + cfg.get('behind', [])] + [["whoosh", w[0], 0.5] for w in cfg.get('wipes', [])] +[["whoosh", speech_end, 0.5], ["pop", speech_end + 0.7, 0.4], ["ding", speech_end + 1.1, 0.35]]       + [["whoosh", z[0], 0.4] for z in cfg.get('zooms', [])] + cfg.get('sfxExtra', []) + [["whoosh", g[1], 0.5] for g in cfg.get('grids', [])] + [["pop", g[1] + 0.3, 0.35] for g in cfg.get('grids', []) if g[0] == 'topic']
SFXD = HERE + N + '_sfx_' + str(int(time.time()))  # pasta nova: o After trava o sfx.wav antigo
os.makedirs(SFXD, exist_ok=True)
ac = {'out': SFXD, 'dur': DUR, 'bpm': 100, 'voice_src': cfg['video'], 'music_db': cfg.get('musicDb', -120), 'sfx_db': -9, 'fade_out': 0.5, 'drums': cfg.get('drums', []), 'sfx': sfx}
json.dump(ac, open(HERE + N + '_audio.json', 'w', encoding='utf-8'))
subprocess.run(['python', '-I', os.path.join(ep.SCRIPTS, 'gen_audio.py'), HERE + N + '_audio.json'], check=True, capture_output=True)
D = {'name': N + '_' + cfg['slug'] + '_9x16', 'outName': N + ' - ' + cfg['outTitle'], 'epDir': EP, 'epAep': EP + EE['aep'], 'ep': cfg.get('ep', ''), 'brandLine': cfg.get('brandLine', ''), 'outDir': cfg.get('outDir', 'Render/'), 'palette': cfg.get('palette', {}), 'capSize': cfg.get('capSize', 0), 'maskDir': cfg.get('maskDir', ''), 'flows': cfg.get('flows', []), 'neonY': cfg.get('neonY', 0), 'bright': cfg.get('bright', 0), 'contrast': cfg.get('contrast', 0), 'sharpen': cfg.get('sharpen', 0), 'fonts': cfg.get('fonts', {}),
     'video': cfg['video'], 'sfx': SFXD + '/sfx.wav', 'music': (SFXD + '/musica.wav') if cfg.get('musicDb') else '', 'musicDb': cfg.get('musicDb', -30), 'dur': DUR, 'speechEnd': round(speech_end, 2), 'hookEnd': cfg['hookEnd'], 'title': cfg['title'],
     'tags': cfg['tags'], 'tagY': cfg.get('tagY', 1090), 'lines': cfg['lines'], 'cta': cfg['cta'], 'ctaOpts': cfg.get('ctaOpts', []), 'ctaEarly': cfg.get('ctaEarly', 0), 'ctaMarquee': cfg['ctaMarquee'], 'capY': 1420, 'caps': caps,
     'slams': cfg.get('slams', []), 'behind': cfg.get('behind', []),'wipes': cfg.get('wipes', []), 'heavy': cfg.get('heavy', False),
     'hookStyle': cfg.get('hookStyle', ''), 'zooms': cfg.get('zooms', []), 'grids': cfg.get('grids', []), 'scenes': cfg.get('scenes', []), 'lineStyle': cfg.get('lineStyle', ''), 'shake': cfg.get('shake', []),
     'ed': cfg.get('ed'), 'dyn': cfg.get('dyn'), 'capFont': cfg.get('capFont', ''), 'hitsStr': json.dumps(cfg.get('hits', [])), 'flashStr': json.dumps([h[0] for h in cfg.get('hits', [])])}
lib = open(os.path.join(ep.SCRIPTS, 'ae_lib.jsx'), encoding='utf-8').read()
main = open(os.path.join(ep.SCRIPTS, 'main.jsx'), encoding='utf-8').read()
if cfg.get('ed'):  # estilo editorial: cenas de motion entram antes do flash/áudio
    edj = open(os.path.join(ep.SCRIPTS, 'editorial.jsx'), encoding='utf-8').read()
    main = main.replace('// ---------- flash, áudio ----------', edj + chr(10) + '// ---------- flash, áudio ----------')
if cfg.get('dyn'):  # edicao dinamica: pecas novas depois do editorial
    dyj = open(os.path.join(ep.SCRIPTS, 'dinamico.jsx'), encoding='utf-8').read()
    main = main.replace('// ---------- flash, áudio ----------', dyj + chr(10) + '// ---------- flash, áudio ----------')
js = '(function(){\nvar LOG=[];\nvar D=' + json.dumps(D, ensure_ascii=False) + ';\n' + lib + '\n' + main + '\nvar f=new File("' + HERE + N + '_log.txt");f.encoding="UTF-8";f.open("w");f.write(LOG.join("\\n"));f.close();\n})();\n'
open(HERE + N + '_build.jsx', 'w', encoding='utf-8-sig').write(js)
print(N, 'legendas', len(caps), 'dur', DUR)
if '--run' in sys.argv:
    print(ep.run_jsx(HERE + N + '_build.jsx', HERE + N + '_log.txt', 500))
