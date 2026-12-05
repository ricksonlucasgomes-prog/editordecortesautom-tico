"""PASSO 1a — transcrever_ep.py : transcreve o episódio inteiro (por palavra) para escolher os cortes.
Saídas em work/: ep_words.json (palavras com tempo) e ep_t20.txt (texto em blocos de 20 s, para ler).
Demora (~1/5 da duração do episódio). Rode em segundo plano."""
import subprocess, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep
E = ep.load()
wav = E['work'] + 'ep_16k.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', E['src'], *ep.faixa_audio(E), '-vn', '-ac', '1', '-ar', '16000', '-af', 'apad=pad_dur=2', wav], check=True)
ep.whisper('ep_16k.wav', 'ep_words.json', E['whisperModel'])
print("transcricao normalizada:", ep.normalizar(E["work"] + "ep_words.json"))  # bruto fica; _ok.json abre em qualquer leitor
W = ep.read_words(E['work'] + 'ep_words.json')
blocks = {}
for w in W: blocks.setdefault(int(w['t'] // 20), []).append(w['w'])
with open(E['work'] + 'ep_t20.txt', 'w', encoding='utf-8') as f:
    for k in sorted(blocks):
        f.write(f"[{k*20//60:02d}:{k*20%60:02d} = {k*20}s] " + ' '.join(blocks[k]) + '\n')
print('ok', len(W), 'palavras')
