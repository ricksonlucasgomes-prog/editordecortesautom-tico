"""PASSO 3d — mascaras.py IG01 8.95:10.5 22.6:24.9 ... : recorta a pessoa (rembg u2net_human_seg) só nesses trechos
do vídeo rastreado, para as LETRAS ATRÁS DA PESSOA. Saída: <episódio>/Recursos/Mascaras/IG01/mask_08.95.mp4 ...
Os trechos têm que ser EXATAMENTE os mesmos [t0, t1] do campo "behind" da cfg (o nome do arquivo usa o t0 com 2 casas)."""
import sys, os, glob, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep
E = ep.load(); n = sys.argv[1]
V = sorted(glob.glob(E['epDir'] + f'Rastreados/{n} rastreado - *.mp4'))[-1]
out = E['epDir'] + f'Recursos/Mascaras/{n}'
subprocess.run([sys.executable, os.path.join(ep.SCRIPTS, 'mask.py'), V, out, *sys.argv[2:]], check=True)
