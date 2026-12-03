"""gen_audio.py cfg.json -> music.wav, sfx.wav, voz.wav, mix.wav (48k estéreo). Síntese própria, sem samples de terceiros."""
import json, sys, os, wave, subprocess
import numpy as np
C = json.load(open(sys.argv[1], encoding='utf-8')); OD = C['out']; SR = 48000; DUR = C['dur']; N = int(SR * DUR)
rng = np.random.default_rng(11)
def T(d): return np.arange(int(SR * d)) / SR
def lp(x, fc):  # passa-baixa 2 polos via FFT (rápido)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); fc = np.maximum(fc, 1)
    return np.fft.irfft(X / (1 + (f / fc) ** 4), len(x))
def hp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X * (1 / (1 + (fc / np.maximum(f, 1)) ** 4)), len(x))
def bp(x, lo, hi): return hp(lp(x, hi), lo)
def put(buf, x, t, g=1.0):
    i = int(t * SR); 
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), len(buf) - i)
    if n > 0: buf[i:i + n] += x[:n] * g
def norm(x, pk=0.9): return x / (np.max(np.abs(x)) + 1e-9) * pk
# ---------- SFX ----------
def whoosh(d=0.5, peak=0.32):
    t = T(d); env = np.where(t < peak, (t / peak) ** 2.2, np.exp(-(t - peak) / 0.07))
    x = rng.standard_normal(len(t)); y = np.zeros_like(x); seg = 2048
    for i in range(0, len(x), seg):
        tc = (i + seg / 2) / SR; fc = 400 + 5000 * (np.exp(-((tc - peak) / 0.12) ** 2))
        y[i:i + seg] = bp(x[i:i + seg], fc * 0.4, fc)
    return norm(y * env, 0.8)
def impact(d=1.2):
    t = T(d); f = 38 + 60 * np.exp(-t / 0.04); body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.28)
    crack = bp(rng.standard_normal(len(t)), 900, 7000) * np.exp(-t / 0.02)
    return norm(body + 0.5 * crack, 0.95)
def boom(d=2.4):
    t = T(d); f = 30 + 45 * np.exp(-t / 0.08); body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.7)
    tail = lp(rng.standard_normal(len(t)), 300) * np.exp(-t / 0.6); crack = bp(rng.standard_normal(len(t)), 1200, 9000) * np.exp(-t / 0.03)
    return norm(body + 0.6 * norm(tail, 1) + 0.4 * crack, 0.95)
def pop(d=0.12, f0=900):
    t = T(d); return norm(np.sin(2 * np.pi * (f0 + 600 * np.exp(-t / 0.01)) * t) * np.exp(-t / 0.03), 0.7)
def tick(f0=1800, d=0.07):
    t = T(d); return norm(np.sin(2 * np.pi * f0 * t) * np.exp(-t / 0.012), 0.5)
def ding(f0=1320, d=1.2):
    t = T(d); return norm((np.sin(2 * np.pi * f0 * t) + 0.4 * np.sin(2 * np.pi * f0 * 2.76 * t)) * np.exp(-t / 0.35), 0.6)
def riser(d=3.8):
    t = T(d); x = rng.standard_normal(len(t)); y = np.zeros_like(x); seg = 4096
    for i in range(0, len(x), seg):
        tc = (i + seg / 2) / SR; fc = 300 + 7000 * (tc / d) ** 2; y[i:i + seg] = bp(x[i:i + seg], fc * 0.5, fc)
    tone = np.sin(2 * np.pi * np.cumsum(110 + 330 * (t / d) ** 2) / SR) * 0.25
    return norm((y + tone) * (t / d) ** 1.8, 0.7)
def swell(d=2.2):  # água: ruído grave com envelope lento + borbulha
    t = T(d); x = lp(rng.standard_normal(len(t)), 700) + 0.3 * bp(rng.standard_normal(len(t)), 1500, 4000)
    env = np.minimum(1, t / 0.35) * np.exp(-np.maximum(0, t - 0.6) / 0.6); return norm(x * env, 0.8)
def scratch(d=0.28):
    t = T(d); x = bp(rng.standard_normal(len(t)), 2000, 8000) * np.exp(-t / 0.08) * (1 + 0.5 * np.sin(2 * np.pi * 38 * t)); return norm(x, 0.6)
def click(d=0.25):  # clique metálico (cadeado): 2 transientes agudos + ressonância curta
    t = T(d); r = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / 0.03) for f in (2900, 4700, 6900))
    x = norm(r, 0.6); put(x, norm(bp(rng.standard_normal(len(T(0.01))), 3000, 10000), 0.8), 0); put(x, norm(bp(rng.standard_normal(len(T(0.01))), 2500, 9000), 0.6), 0.055); return norm(x, 0.8)
def coin(d=1.4):  # moeda tilintando (parciais inarmônicos)
    t = T(d); return norm(sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / dd) for f, a, dd in ((2093, 1, .5), (5320, .5, .3), (7760, .35, .2), (3410, .4, .4))), 0.6)
def crack(d=0.6):  # rachar/quebrar: estalo + crepitar
    t = T(d); x = bp(rng.standard_normal(len(t)), 1500, 9000) * np.exp(-t / 0.05)
    for k in range(9): put(x, bp(rng.standard_normal(len(T(0.008))), 2000, 9000) * 0.6, 0.03 + rng.random() * 0.35)
    return norm(x + 0.5 * impact()[:len(t)], 0.9)
def static(d=0.4):  # estática digital (glitch): ruído picotado
    t = T(d); g = (np.sin(2 * np.pi * 37 * t) > 0.2).astype(float) * (rng.random(len(t)) > 0.002)
    return norm(bp(rng.standard_normal(len(t)), 800, 9000) * g * np.minimum(1, (d - t) / 0.05), 0.55)
def sub(d=1.6):  # grave descendo (clímax)
    t = T(d); f = 70 * np.exp(-t / 0.9) + 28; return norm(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / 0.02) * np.exp(-t / 0.8), 0.95)
LIB = {'whoosh': whoosh(), 'impact': impact(), 'boom': boom(), 'pop': pop(), 'riser': riser(), 'swell': swell(), 'scratch': scratch(), 'ding': ding(), 'click': click(), 'coin': coin(), 'crack': crack(), 'static': static(), 'sub': sub(), 'pen': scratch(0.35)}
sfx = np.zeros(N)
for ev in C['sfx']:
    kind, t, g = ev[0], ev[1], ev[2] if len(ev) > 2 else 1.0
    if kind == 'whoosh': put(sfx, LIB['whoosh'], t - 0.32, g)
    elif kind == 'riser': put(sfx, LIB['riser'], t - len(LIB['riser']) / SR, g)
    elif kind.startswith('tick'): put(sfx, tick(float(kind[4:] or 1800)), t, g)
    else: put(sfx, LIB[kind], t, g)
# ---------- MÚSICA (100 BPM, Lá menor) ----------
BPM = C.get('bpm', 100); B = 60 / BPM; mus = np.zeros(N); t_all = np.arange(N) / SR
chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Am F C G
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
bar = 4 * B; pad = np.zeros(N); bass = np.zeros(N)
for k in range(int(DUR / bar) + 1):
    ch = chords[k % 4]; t0 = k * bar; seg = T(bar); env = np.minimum(1, seg / 0.4) * np.minimum(1, (bar - seg) / 0.3)
    s = sum(np.sin(2 * np.pi * mtof(m) * seg) + 0.5 * np.sin(2 * np.pi * mtof(m) * 1.003 * seg + 1) for m in ch)
    put(pad, s * env, t0)
    for q in range(8):
        bt = T(B / 2); put(bass, np.sin(2 * np.pi * mtof(ch[0] - 24) * bt) * np.exp(-bt / 0.18), t0 + q * B / 2)
pad = lp(pad, 1800)
kick = np.zeros(N); hat = np.zeros(N); clap = np.zeros(N)
kt = T(0.35); kk = np.sin(2 * np.pi * np.cumsum(45 + 90 * np.exp(-kt / 0.03)) / SR) * np.exp(-kt / 0.12)
ht = T(0.05); hh = hp(rng.standard_normal(len(ht)), 7000) * np.exp(-ht / 0.012)
ct = T(0.2); cc = bp(rng.standard_normal(len(ct)), 900, 3500) * np.exp(-ct / 0.05)
def drums_on(t): return any(a <= t < b for a, b in C['drums'])
nb = int(DUR / B) + 1
for i in range(nb):
    t = i * B
    if not drums_on(t): continue
    if i % 2 == 0: put(kick, kk, t)
    if i % 4 == 2: put(clap, cc, t)
    put(hat, hh, t + B / 2, 0.6); put(hat, hh, t, 0.3)
mus = 0.30 * norm(pad) + 0.35 * norm(bass) + 0.55 * norm(kick) + 0.18 * norm(hat) + 0.25 * norm(clap)
if C.get('duck', True) and C.get('music_db', -120) > -100:  # ducking: trilha abaixa onde há voz
    try:
        vr = subprocess.run(['ffmpeg', '-v', 'error', '-i', C['voice_src'], '-vn', '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True).stdout
        vv = np.frombuffer(vr, np.int16).astype(float)[:N] / 32768; vv = np.pad(vv, (0, max(0, N - len(vv))))
        w = int(SR * 0.25); env = np.sqrt(np.convolve(vv ** 2, np.ones(w) / w, 'same')); env = env / (np.percentile(env, 95) + 1e-9)
        mus *= 1 - 0.75 * np.clip(env, 0, 1)
    except Exception as e: print('ducking falhou', e)
fade = np.ones(N); fo = C.get('fade_out', 1.2); fade[-int(fo * SR):] = np.linspace(1, 0, int(fo * SR)); mus *= fade
fi = int(0.05 * SR); mus[:fi] *= np.linspace(0, 1, fi)
def wr(name, x):
    x = np.clip(x, -1, 1); st = (np.stack([x, x], 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(OD, name), 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
wr('musica.wav', norm(mus, 0.8)); wr('sfx.wav', norm(sfx, 0.8))
# voz extraída do intermediário
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', C['voice_src'], '-vn', '-ac', '2', '-ar', '48000', '-af', f"apad=whole_dur={DUR}", '-t', str(DUR), os.path.join(OD, 'voz.wav')], check=True)
fc = ("[0:a]highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=8:release=120,loudnorm=I=-15:TP=-2:LRA=9[v];"
      f"[1:a]volume={C.get('music_db', -21)}dB[m];[2:a]volume={C.get('sfx_db', -8)}dB[s];"
      "[v][m][s]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[o]")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(OD, 'voz.wav'), '-i', os.path.join(OD, 'musica.wav'), '-i', os.path.join(OD, 'sfx.wav'),
                '-filter_complex', fc, '-map', '[o]', '-ar', '48000', '-c:a', 'pcm_s16le', os.path.join(OD, 'mix.wav')], check=True)
print('audio ok')
