"""PASSO 3c — transcrever.py IG01 : transcreve o vídeo rastreado por palavra -> motion/IG01_words.json e mostra
as palavras com tempo (use esses tempos na cfg). Também mostra onde a fala termina de verdade (silêncio no fim).
ATENÇÃO: o whisper às vezes INVENTA 1–2 palavras no fim (ex.: "e nós."). Confira com o silêncio e apague essas linhas
do IG01_words.json, e ponha "speechEnd" na cfg."""
import subprocess, sys, os, glob, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep
E = ep.load(); n = sys.argv[1]
V = (sys.argv[2] if len(sys.argv) > 2 else sorted(glob.glob(E['epDir'] + f'Rastreados/{n} rastreado - *.mp4'))[-1]).replace(chr(92), '/')  # 2º argumento opcional: caminho do vídeo
os.chdir(E['motion'])
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', V, '-af', 'apad=pad_dur=2', '-ar', '16000', '-ac', '1', f'{n}_16k.wav'], check=True)
ep.whisper(f'{n}_16k.wav', f'{n}_words.json', E['whisperModel'])
W = ep.read_words(f'{n}_words.json')
print('VIDEO:', V)
print(' '.join(f"{w['t']:.2f} {w['w']} |" for w in W))
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', V], capture_output=True, text=True, encoding='utf-8', errors='ignore').stdout)
err = subprocess.run(['ffmpeg', '-hide_banner', '-ss', str(max(0, dur - 3)), '-i', V, '-af', 'silencedetect=n=-32dB:d=0.15', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='ignore').stderr
print(f'\nduração do vídeo {dur:.2f} s; silêncios nos últimos 3 s (tempo relativo a {dur-3:.2f}):', re.findall(r'silence_(?:start|end): [\d.]+', err))
