"""PASSO 1c — refina.py : lê work/cortes_bruto.json e move cada borda de trecho para o ponto de MENOR VOLUME (RMS 10 ms)
a até ±0,35 s. Nunca cortar pelo tempo da palavra do whisper — sempre no silêncio real. Saída: work/cortes.json.
Formato de cortes_bruto.json: [["IG01", "Título do corte", [[t0, t1], [t0, t1], ...]], ...] (segundos do episódio).
TRAVAS: borda que NÃO pode mexer (ex.: entrada escolhida no quadro exato em que some um QR/propaganda, ou numa troca de
câmera) vai no ep.json: "travas": [936.19, ...] (segundos do episódio; vale a borda a até 0,01 s). Ela fica como está.
Cada borda movida é registrada em work/refina.log (de quanto andou) — confira as que andaram mais de 0,2 s com
conferencia.py emendas e ouvir.py."""
import argparse
import json, subprocess, sys, os, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep
E = ep.load(); SRC = E['src']; TRAVAS = [float(t) for t in E.get('travas', [])]
JAN = 0.35


def rms(a, b):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-t', f'{b-a:.3f}', '-i', SRC, '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(float); h = 160
    return np.sqrt((x[:len(x)//h*h].reshape(-1, h)**2).mean(1))


def best(t):
    if any(abs(t - tv) <= 0.01 for tv in TRAVAS):
        return t, 'travada'
    a = max(0.0, t - JAN); r = rms(a, t + JAN)                 # janela valida mesmo perto do inicio do video
    if not len(r):
        return t, 'sem audio'
    i = int(np.argmin(np.convolve(r, np.ones(5)/5, 'same')))
    return round(a + i*0.01, 3), ''


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    parser = argparse.ArgumentParser()
    parser.add_argument('--saida', default='cortes.json')
    args = parser.parse_args()
    with open('cortes_bruto.json', encoding='utf-8') as f:
        C = json.load(f)
    log = [f'== refina {time.strftime("%Y-%m-%d %H:%M")}']
    for c in C:
        novos = []
        for a, b in c[2]:
            par = []
            for t, tipo in ((a, 'entrada'), (b, 'saida')):
                n, obs = best(float(t)); par.append(n)
                log.append(f'{c[0]} {tipo:7} {float(t):10.3f} -> {n:10.3f}  ({n - float(t):+.3f} s){"  " + obs if obs else ""}'
                           f'{"  <- andou muito: conferir" if abs(n - float(t)) > 0.2 else ""}')
            novos.append(par)
        c[2] = novos
    with open(args.saida, 'w', encoding='utf-8') as f:
        json.dump(C, f, ensure_ascii=False)
    open('refina.log', 'a', encoding='utf-8').write('\n'.join(log) + '\n')
    for c in C: print(c[0], round(sum(b-a for a, b in c[2]), 1), 's', c[2])
    print('bordas movidas: work/refina.log')
