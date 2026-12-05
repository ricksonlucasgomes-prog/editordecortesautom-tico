"""PASSO 1e — plan_pr.py IG01,IG02 -> work/pr_plan.json: pedaços sem pausas (tempo do episódio), quebrados nas trocas de câmera,
com posição X (pixels, sequência 1080x1920, escala 178%) para o rosto do plano.
Pedaço com "conf": "baixa" = a pessoa NÃO foi achada em pelo menos 2 dos 3 quadros do plano (x centralizado ou incerto):
o script lista esses planos no fim; confira-os com see_frames depois de montar. Marca a etapa "plano" no versao.py."""
import json, subprocess, os, sys, re
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep, versao
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
from PIL import Image
from rembg import new_session, remove
E = ep.load(); SRC = E['src']; W = E['work']
C = {c[0]: c for c in json.load(open(os.path.join(W, 'cortes.json'), encoding='utf-8'))}
S = new_session('u2net_human_seg'); SC = 178.0
def speech(a, b):   # trechos com fala dentro de [a,b] (tempo do episódio)
    err = subprocess.run(['ffmpeg', '-hide_banner', '-ss', f'{a:.3f}', '-t', f'{b-a:.3f}', '-i', SRC, '-vn', '-af', 'silencedetect=n=-32dB:d=0.32', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='ignore').stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', err)]; en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]
    keep, cur, tot = [], 0.0, b - a
    for s0, s1 in zip(st, en + [tot] * (len(st) - len(en))):
        if s0 + 0.10 > cur + 0.12: keep.append([cur, s0 + 0.10])
        cur = max(cur, s1 - 0.10)
    if tot - cur > 0.12: keep.append([cur, tot])
    return [[a + x, a + y] for x, y in keep]
def scenes(a, b):
    sc = subprocess.run(['ffmpeg', '-hide_banner', '-ss', f'{a:.3f}', '-t', f'{b-a:.3f}', '-i', SRC, '-vf', 'scale=320:-2,scdet=threshold=8', '-an', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='ignore').stderr
    return [a + float(x.split()[0]) for x in sc.split('lavfi.scd.time:')[1:]]
def frame(t):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', SRC, '-frames:v', '1', '-vf', 'scale=480:270', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
    return Image.frombuffer('RGB', (480, 270), p.stdout, 'raw', 'RGB', 0, 1) if len(p.stdout) == 480*270*3 else None
SIDE = {}
def head_x(im, side='L'):
    m = np.asarray(remove(im, session=S, only_mask=True).convert('L')) > 128
    colsum = m[:160].sum(0); on = colsum > 3
    runs, i = [], 0
    while i < 480:
        if on[i]:
            j = i
            while j < 480 and (on[j] or (j + 12 < 480 and on[j:j + 12].any())): j += 1
            if j - i > 30: runs.append((i, j))
            i = j
        else: i += 1
    if not runs: return None
    a, b = runs[0] if side == 'L' else runs[-1]
    sub = m[:, a:b]; rows = np.where(sub.any(1))[0]
    if not len(rows): return None
    cols = np.nonzero(sub[rows[0] + 10:rows[0] + 60])[1]
    return (a + cols.mean()) / 480 * 1920 if len(cols) else None
out = json.load(open(os.path.join(W, 'pr_plan.json'))) if os.path.exists(os.path.join(W, 'pr_plan.json')) else {}
SIDE.update(E.get('sides', {}))   # no ep.json: "sides": {"IG05": "R"} = no plano aberto, pegar a pessoa da DIREITA (padrão: esquerda)
for n in sys.argv[1].split(','):
    pieces, at = [], 0.0
    for a, b in C[n][2]:
        cuts = scenes(a, b); bounds = [a] + cuts + [b]
        pos, conf = {}, {}
        for s0, s1 in zip(bounds[:-1], bounds[1:]):
            xs = [h for t in np.linspace(s0 + 0.1, max(s0 + 0.15, s1 - 0.1), 3) for f in [frame(t)] if f is not None for h in [head_x(f, SIDE.get(n, 'L'))] if h is not None]
            hx = float(np.median(xs)) if xs else 960.0
            pos[round(s0, 3)] = round(max(1080 - 1708.8, min(1708.8, 540 - (hx - 960) * SC / 100)), 1)
            conf[round(s0, 3)] = len(xs) >= 2
        for x, y in speech(a, b):
            cs = [x] + [c for c in cuts if x + 0.05 < c < y - 0.05] + [y]
            for p0, p1 in zip(cs[:-1], cs[1:]):
                if p1 - p0 < 0.1: continue
                key = max(k for k in pos if k <= p0 + 1e-3)
                pc = {'in': round(p0, 3), 'out': round(p1, 3), 'at': round(at, 3), 'x': pos[key]}
                if not conf[key]: pc['conf'] = 'baixa'
                pieces.append(pc); at += p1 - p0
    out[n] = pieces; print(n, len(pieces), 'pedaços', round(at, 1), 's', flush=True)
    baixa = [f"{pc['at']:.1f}-{pc['at'] + pc['out'] - pc['in']:.1f}s" for pc in pieces if pc.get('conf') == 'baixa']
    if baixa: print(f'   {n}: rosto NAO achado com certeza (x centralizado) nos trechos do corte {", ".join(baixa)} -> conferir com see_frames', flush=True)
json.dump(out, open(os.path.join(W, 'pr_plan.json'), 'w'))
for n in sys.argv[1].split(','):
    versao.marcar(n, 'plano')
