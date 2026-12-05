"""conferencia.py — ferramenta UNICA para escolher e conferir bordas. Rode de dentro de <episodio>/work.
Tempos em segundos do episodio. O volume e medido em blocos de 20 ms (silencio real: abaixo de ~500-600).

  conferencia.py medir a:b [a:b ...]        volume a cada 20 ms no trecho
  conferencia.py silencios a:b [...]        pausas (volume < 600 por >= 40 ms): inicio, fim, duracao, meio e volume minimo
  conferencia.py palavras a:b [...]         palavras do trecho (inclui a que comecou antes e ainda esta sendo falada: marcada com <)
  conferencia.py emendas [IG01 ...] [--plano] [--salvar]
        cada entrada/saida dos cortes: volume ANTES e DEPOIS da borda separados, tempo no episodio e no corte, palavras vizinhas.
        --plano  confere as emendas do pr_plan.json (o que vai de fato para a sequencia, ja sem as pausas)
        --salvar grava work/conferencia/IGxx_emendas_<marca>.txt (a marca e a dos tempos atuais: ver versao.py)
        Marcas: !! borda em voz (> 900); ! borda em som baixo (600-900, colada no comeco/fim da fala); ~ palavra atravessa a borda com som.
O volume so diz ONDE ouvir: uma consoante fraca ou uma respiracao passa pelo mesmo limite. Confirme cada emenda com ouvir.py.
Le work/ep_16k.wav se existir (rapido); se ele ja foi apagado, extrai o trecho do video do episodio."""
import json, os, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep

SR, BLOCO = 16000, 0.02
SILENCIO, VOZ = 600, 900
_dur = None


def duracao():
    global _dur
    if _dur is None:
        if os.path.exists('ep_16k.wav'):
            with wave.open('ep_16k.wav', 'rb') as w:
                _dur = w.getnframes() / w.getframerate()
        else:
            r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', ep.load()['src']],
                               capture_output=True, text=True, encoding='utf-8', errors='ignore')
            _dur = float(r.stdout.strip())
    return _dur


def janela(a, b):
    """Valida e ajusta o trecho. Erro claro em vez de resultado vazio ou queda do programa."""
    if b <= a:
        raise SystemExit(f'trecho invalido {a}:{b} (o fim precisa ser maior que o inicio)')
    if a < 0:
        raise SystemExit(f'trecho invalido {a}:{b} (inicio negativo)')
    d = duracao()
    if a >= d:
        raise SystemExit(f'trecho invalido {a}:{b} (o episodio tem {d:.2f} s)')
    return a, min(b, d)


def amostras(a, b):
    a, b = janela(a, b)
    if os.path.exists('ep_16k.wav'):
        with wave.open('ep_16k.wav', 'rb') as w:
            w.setpos(int(round(a * SR))); raw = w.readframes(int(round((b - a) * SR)))
    else:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i', ep.load()['src'], *ep.faixa_audio(ep.load()), '-vn',
                              '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True).stdout
    return a, np.frombuffer(raw, np.int16).astype(float)


def volumes(a, b):
    """[(inicio do bloco, volume)] a cada 20 ms. Mesmo calculo para medir, silencios e emendas."""
    a, x = amostras(a, b); n = int(SR * BLOCO); k = len(x) // n
    v = np.sqrt((x[:k * n].reshape(k, n) ** 2).mean(1)) if k else np.array([])
    return [(round(a + i * BLOCO, 3), int(e)) for i, e in enumerate(v)]


def silencios(a, b, limite=SILENCIO, minimo=0.04):
    V = volumes(a, b); out, s = [], None
    for i, (t, e) in enumerate(V + [(None, 10 ** 9)]):
        if e < limite and s is None:
            s = i
        elif e >= limite and s is not None:
            if (i - s) * BLOCO >= minimo - 1e-9:
                t0 = V[s][0]; t1 = V[i - 1][0] + BLOCO
                out.append({'inicio': t0, 'fim': round(t1, 3), 'dur': round(t1 - t0, 3), 'meio': round((t0 + t1) / 2, 3),
                            'min': min(e2 for _, e2 in V[s:i])})
            s = None
    return out


_W = None


def palavras_trecho(a, b):
    global _W
    if _W is None:
        p = 'ep_words_ok.json' if os.path.exists('ep_words_ok.json') else 'ep_words.json'
        _W = ep.read_words(p) if os.path.exists(p) else []
    return [dict(w, antes=w['t'] < a) for w in _W if w['e'] > a and w['t'] < b]


def fmt_palavras(ws):
    return ' '.join(f"{'<' if w['antes'] else ''}{w['w']}({w['t']:.2f}-{w['e']:.2f})" for w in ws)


def borda(t, tipo):
    """Volume na borda e dos dois lados (100 ms cada), separados. tipo 'in' (entrada) ou 'out' (saida)."""
    a0 = max(0.0, t - 0.10)
    V = volumes(a0, min(duracao(), t + 0.10))
    antes = [e for s, e in V if s + BLOCO <= t + 1e-6]
    depois = [e for s, e in V if s >= t - 1e-6]
    na = volumes(max(0.0, t - BLOCO / 2), t + BLOCO / 2)            # 20 ms centrados na borda
    na = na[0][1] if na else 0
    flag = '!!' if na > VOZ else ('!' if na > SILENCIO else '')
    ws = palavras_trecho(t - 0.6, t + 0.6)
    # o whisper "espreme" os tempos: palavra atravessando borda em silencio e so erro de tempo; so avisa se a borda tem som
    corta = [w['w'] for w in ws if w['t'] + 0.03 < t < w['e'] - 0.03] if na > SILENCIO else []
    return {'t': t, 'tipo': tipo, 'na': na, 'antes': antes, 'depois': depois, 'flag': flag + ('~' if corta else ''),
            'palavras_antes': [w['w'] for w in ws if w['e'] <= t + 0.03][-3:],
            'palavras_depois': [w['w'] for w in ws if w['t'] >= t - 0.03][:3], 'atravessa': corta}


def bordas_do_corte(n, plano=False):
    """[(tempo no episodio, tipo, tempo no corte)] das emendas do corte."""
    if plano:
        P = json.load(open('pr_plan.json', encoding='utf-8'))[n]; out = []
        for i, pc in enumerate(P):
            if i == 0 or abs(P[i - 1]['out'] - pc['in']) > 0.02:   # pula as trocas de camera (audio continuo)
                if i: out.append((P[i - 1]['out'], 'out', round(pc['at'], 3)))
                out.append((pc['in'], 'in', round(pc['at'], 3)))
        out.append((P[-1]['out'], 'out', round(P[-1]['at'] + P[-1]['out'] - P[-1]['in'], 3)))
        return out
    C = {c[0]: c for c in json.load(open('cortes.json', encoding='utf-8'))}; out, at = [], 0.0
    for a, b in C[n][2]:
        out.append((a, 'in', round(at, 3))); at += b - a; out.append((b, 'out', round(at, 3)))
    return out


def emendas(cortes, plano=False, gravar=False):
    import versao
    C = {c[0]: c for c in json.load(open('cortes.json', encoding='utf-8'))}
    for n in cortes or list(C):
        m = versao.marca_atual(n)
        linhas = [f'== {n} ({"plano montado" if plano else "tempos do cortes.json"}; marca dos tempos {m}) {C[n][1]}']
        for t, tipo, tc in bordas_do_corte(n, plano):
            b = borda(t, tipo)
            linhas.append(f"{b['flag']:3} {'entrada' if tipo == 'in' else 'saida  '} ep {t:9.3f}  corte {tc:6.2f}s  borda {b['na']:5}"
                          f"  antes [{' '.join(map(str, b['antes']))}]  depois [{' '.join(map(str, b['depois']))}]"
                          f"  | ...{' '.join(b['palavras_antes'])} ‖ {' '.join(b['palavras_depois'])}..."
                          + (f"  (atravessa: {' '.join(b['atravessa'])})" if b['atravessa'] else ''))
        txt = '\n'.join(linhas); print(txt + '\n')
        if gravar:
            os.makedirs('conferencia', exist_ok=True)
            arq = f'conferencia/{n}_emendas{"_plano" if plano else ""}_{m}.txt'
            open(arq, 'w', encoding='utf-8').write(txt + '\n'); print('gravado', arq)


def _trechos(args):
    out = []
    for r in args:
        try:
            a, b = map(float, r.split(':'))
        except ValueError:
            raise SystemExit(f'trecho invalido "{r}" (use inicio:fim em segundos, ex.: 936.2:941.0)')
        out.append((a, b))
    return out


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd, resto = a[0], a[1:]
    if cmd == 'medir':
        for x, y in _trechos(resto):
            V = volumes(x, y); print(f'== {x}-{y}'); print(' '.join(f'{t:.2f}:{e}' for t, e in V))
    elif cmd == 'silencios':
        for x, y in _trechos(resto):
            S = silencios(x, y)
            print(f'== {x}-{y}: ' + ('  '.join(f"{s['inicio']:.2f}-{s['fim']:.2f} ({s['dur']:.2f} s, meio {s['meio']:.2f}, min {s['min']})" for s in S) or 'nenhuma pausa'))
    elif cmd == 'palavras':
        for x, y in _trechos(resto):
            print(f'== {x}-{y}: ' + fmt_palavras(palavras_trecho(x, y)))
    elif cmd == 'emendas':
        emendas([r for r in resto if not r.startswith('--')], '--plano' in resto, '--salvar' in resto)
    else:
        sys.exit(__doc__)
