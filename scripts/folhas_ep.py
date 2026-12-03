"""folhas_ep.py [--cada 30] [--de 0] [--ate fim] [--nome ep] : folhas de quadros do episodio com a hora escrita em cada quadro
(1 quadro a cada N s, 30 por folha) -> work\\analise\\<nome>_folhaNN.jpg. Serve para achar as telas do editor original
(propaganda, mapas, janelinhas) antes de escolher os cortes. Rode de dentro de work\\ (o Painel de Cortes ja faz isso)."""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep

def arg(k, d):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d

E = ep.load(); SRC = E['src']
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', SRC],
                           capture_output=True, text=True, encoding='utf-8', errors='ignore').stdout.strip() or 0)
cada = float(arg('--cada', 30)); de = float(arg('--de', 0)); ate = float(arg('--ate', dur)); nome = arg('--nome', 'ep')
out = os.path.join(E['work'], 'analise'); os.makedirs(out, exist_ok=True)
por = 30; bloco = cada * por
folhas = max(1, int(-(-(ate - de) // bloco)))
fonte = "C\\:/Windows/Fonts/arial.ttf"
for k in range(folhas):
    a = de + k * bloco; t = min(bloco, ate - a)
    if t <= 0:
        break
    dst = os.path.join(out, f'{nome}_folha{k + 1:02d}.jpg')
    vf = (f"fps=1/{cada},scale=320:-2,drawtext=fontfile='{fonte}':text='%{{pts\\:hms\\:{a:.3f}}}':x=6:y=6:fontsize=20:"
          f"fontcolor=white:box=1:boxcolor=black@0.6,tile=6x5:padding=4:color=black")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a:.3f}', '-t', f'{t:.3f}', '-i', SRC, '-vf', vf,
                    '-frames:v', '1', '-fps_mode', 'vfr', '-q:v', '3', dst], check=True)
    print(f'folha {k + 1} de {folhas} ({(k + 1) * 100 // folhas}%) -> {os.path.basename(dst)}', flush=True)
print('fim')
