"""PASSO 1c — refina.py : lê work/cortes_bruto.json e move cada borda de trecho para o ponto de MENOR VOLUME (RMS 10 ms)
a até ±0,35 s. Nunca cortar pelo tempo da palavra do whisper — sempre no silêncio real. Saída: work/cortes.json.
Formato de cortes_bruto.json: [["IG01", "Título do corte", [[t0, t1], [t0, t1], ...]], ...] (segundos do episódio)."""
import json, subprocess, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep
E = ep.load(); SRC = E['src']
def rms(a, b):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-t', f'{b-a:.3f}', '-i', SRC, '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(float); h = 160
    return np.sqrt((x[:len(x)//h*h].reshape(-1, h)**2).mean(1))
def best(t):
    a = t - 0.35; r = rms(a, t + 0.35); i = int(np.argmin(np.convolve(r, np.ones(5)/5, 'same'))); return round(a + i*0.01, 3)
C = json.load(open('cortes_bruto.json', encoding='utf-8'))
for c in C: c[2] = [[best(a), best(b)] for a, b in c[2]]
json.dump(C, open('cortes.json', 'w', encoding='utf-8'), ensure_ascii=False)
for c in C: print(c[0], round(sum(b-a for a, b in c[2]), 1), 's', c[2])
