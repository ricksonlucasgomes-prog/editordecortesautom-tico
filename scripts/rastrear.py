"""PASSO 3b — rastrear.py IG01 "Titulo" -> <episódio>/Rastreados/IG01 rastreado - Titulo.mp4: segue o rosto quadro a quadro (suave),
com cada plano limitado à região da pessoa escolhida no Premiere (reframe_IGxx.json) para não pular para outra pessoa."""
import json, subprocess, sys, tempfile, os
import numpy as np
from PIL import Image
from rembg import new_session, remove
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep
E = ep.load()
n, title = sys.argv[1], sys.argv[2]
SRC = E['src']; S = new_session('u2net_human_seg')
CW, FPS, TF = 607, 30000 / 1001, 5
R = json.load(open(f'reframe_{n}.json'))
tmp = tempfile.mkdtemp(); base = os.path.join(tmp, 'base.mp4'); ins, cat = [], ''
for i, p in enumerate(R):
    ins += ['-ss', f"{p['src']:.3f}", '-t', f"{p['srcEnd'] - p['src']:.3f}", '-i', SRC]; cat += f'[{i}:v][{i}:a]'
subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', f'{cat}concat=n={len(R)}:v=1:a=1[v][a]', '-map', '[v]', '-map', '[a]',
                '-r', '30000/1001', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '12', '-c:a', 'aac', '-b:a', '256k', base], check=True)
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', base], capture_output=True, text=True, encoding='utf-8', errors='ignore').stdout)
# planos no tempo do vídeo novo + centro aprovado (px na imagem 1920)
shots, t = [], 0.0
for p in R:
    d = p['srcEnd'] - p['src']; shots.append((t, t + d, 960 + (540 - p['x']) / 1.78)); t += d
def shot_at(tt):
    for s in shots:
        if s[0] <= tt < s[1]: return s
    return shots[-1]
p = subprocess.run(['ffmpeg', '-v', 'error', '-i', base, '-vf', f'fps={TF},scale=480:270', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
fr = np.frombuffer(p.stdout, np.uint8).reshape(-1, 270, 480, 3)
ts = (np.arange(len(fr)) + 0.5) / TF
xs = []
for f, tt in zip(fr, ts):
    c0 = shot_at(tt)[2] / 4; m = np.asarray(remove(Image.fromarray(f), session=S, only_mask=True).convert('L')) > 128
    m[:, :max(0, int(c0 - 85))] = False; m[:, int(c0 + 85):] = False          # só a pessoa escolhida
    rows = np.where(m.any(1))[0]
    if not len(rows): xs.append(np.nan); continue
    cols = np.nonzero(m[rows[0] + 18:rows[0] + 85])[1]; xs.append(float(np.median(cols)) * 4 if len(cols) else np.nan)
xs = np.array(xs)
def gauss(v, sig):
    if len(v) < 3: return v
    r = int(sig * 3); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2); k /= k.sum()
    return np.convolve(np.pad(v, r, mode='edge'), k, 'valid')
xs_s = np.full_like(xs, 960.0)
for a, b, c in shots:
    i = np.where((ts >= a) & (ts < b))[0]
    if not len(i): continue
    v = xs[i]; ok = ~np.isnan(v)
    v = np.interp(np.arange(len(v)), np.where(ok)[0], v[ok]) if ok.any() else np.full(len(v), c)
    if len(v) >= 5: v = np.array([np.median(v[max(0, j - 2):j + 3]) for j in range(len(v))])
    xs_s[i] = gauss(v, 3.0)
left = np.clip(xs_s - CW / 2, 0, 1920 - CW)
os.makedirs(E['epDir'] + 'Rastreados', exist_ok=True); out = E['epDir'] + f'Rastreados/{n} rastreado - {title}.mp4'
rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', base, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{CW}x1080', '-r', '30000/1001', '-i', '-', '-i', base,
                       '-map', '0:v', '-map', '1:a', '-vf', 'scale=1080:1920:flags=lanczos,setsar=1', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                       '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-shortest', out], stdin=subprocess.PIPE)
fs = 1920 * 1080 * 3; k = 0
def read_exact(stream, size):
    parts = []
    left = size
    while left:
        part = stream.read(left)
        if not part:
            break
        parts.append(part)
        left -= len(part)
    return b''.join(parts)
while True:
    b = read_exact(rd.stdout, fs)
    if len(b) < fs: break
    tt = k / FPS; a, bb, c = shot_at(tt); msk = (ts >= a) & (ts < bb)
    x = int(round(np.interp(tt, ts[msk], left[msk]))) if msk.any() else int(round(c - CW / 2))
    f = np.frombuffer(b, np.uint8).reshape(1080, 1920, 3); wr.stdin.write(np.ascontiguousarray(f[:, x:x + CW]).tobytes()); k += 1
rd.kill(); wr.stdin.close(); wr.wait()
od = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out], capture_output=True, text=True, encoding='utf-8', errors='ignore').stdout or 0)
if od < dur - 0.5:
    raise SystemExit(f'ERRO: o rastreado ficou com {od:.1f} s, mas o corte tem {dur:.1f} s (o processo foi interrompido?). Rode de novo, em segundo plano e sem limite de tempo.')
print('ok', round(od, 1), 's', out)
