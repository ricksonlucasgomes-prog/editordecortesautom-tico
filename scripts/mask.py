"""(usado por mascaras.py) Gera recorte (máscara branca = pessoa) do vídeo rastreado em trechos, para letras atrás da pessoa.
uso: python mask_ig03.py <video> <pasta_saida> t0:t1 t0:t1 ..."""
import sys, os, subprocess, glob, shutil
import numpy as np
from PIL import Image, ImageFilter
from rembg import new_session, remove

V, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
fps = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate', '-of', 'csv=p=0', V], capture_output=True, text=True, encoding='utf-8', errors='ignore').stdout.strip()
S = new_session('u2net_human_seg')
for rng in sys.argv[3:]:
    t0, t1 = [float(x) for x in rng.split(':')]
    tmp = os.path.join(OUT, 'tmp_%s' % t0); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', V, '-ss', str(t0), '-t', str(t1 - t0), '-an', os.path.join(tmp, 'f%05d.png')], check=True)
    fs = sorted(glob.glob(os.path.join(tmp, 'f*.png')))
    for f in fs:
        im = Image.open(f).convert('RGB')
        m = remove(im, session=S, only_mask=True, post_process_mask=True).convert('L')
        m = m.filter(ImageFilter.GaussianBlur(1.2))
        m.save(f.replace('f0', 'm0').replace('.png', '_m.png'))
    out = os.path.join(OUT, 'mask_%05.2f.mp4' % t0)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', fps, '-i', os.path.join(tmp, 'm%05d_m.png'), '-c:v', 'libx264', '-crf', '10', '-pix_fmt', 'yuv420p', out], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print('ok', out, len(fs), flush=True)
