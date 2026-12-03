"""PASSO 1d — conferir.py IG01[,IG02] : junta os trechos de cortes.json, transcreve e grava work/IGxx_chk.txt.
LEIA o texto: não pode ter palavra comida, pergunta do apresentador pela metade nem resto de outra frase.
Se tiver, ajuste cortes_bruto.json, rode refina.py e confira de novo."""
import json, subprocess, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep
E = ep.load()
C = {c[0]: c for c in json.load(open('cortes.json', encoding='utf-8'))}
for n in sys.argv[1].split(','):
    ins, cat = [], ''
    for i, (a, b) in enumerate(C[n][2]):
        ins += ['-ss', f'{a:.3f}', '-t', f'{b-a:.3f}', '-i', E['src']]; cat += f'[{i}:a]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', f'{cat}concat=n={len(C[n][2])}:v=0:a=1,apad=pad_dur=2', '-ac', '1', '-ar', '16000', f'{n}_chk.wav'], check=True)
    ep.whisper(f'{n}_chk.wav', f'{n}_chk.json', E['whisperModel'])
    W = ep.read_words(f'{n}_chk.json'); txt = ' '.join(w['w'] for w in W)
    open(f'{n}_chk.txt', 'w', encoding='utf-8').write(txt + '\n')
    dur = sum(b - a for a, b in C[n][2])
    print(f'== {n} ({dur:.1f} s) {C[n][1]}\n{txt}\n')
