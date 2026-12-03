"""PASSO 4b — broll.py IG01 : coloca os B-rolls e o objeto do gancho na comp JÁ MONTADA (rode depois de gen.py --run).
Lê motion/IG01_broll.json e as imagens de <episódio>/Recursos/Broll/. Pode rodar de novo: apaga os BROLL/OBJETO antigos.
Formato do IG01_broll.json (ver exemplos/IG01_broll.json):
 {"items": [
   ["foto.jpg", t0, t1, "full", x_ini, x_fim, y_centro, zoom, "zoom"|"slide"|"whip", brilho],  // foto >= 1920 de altura ou bem grande
   ["foto.jpg", t0, t1, "split"]                                                              // largura >= ~1000 px
  ],
  "hook": {"file": "objeto.png", "width": 460, "y": 1600, "out": 2.95}}                        // PNG transparente em alta; out = hookEnd+0.05
x/y em PIXELS DA FOTO ORIGINAL (onde está o assunto). Foto menor que ~1000 px de largura: NÃO usar em split/full."""
import json, sys, os, re, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep
E = ep.load(); n = sys.argv[1]; M = E['motion']
cfg = json.load(open(M + n + '_cfg.json', encoding='utf-8'))
B = json.load(open(M + n + '_broll.json', encoding='utf-8'))
pal = {'blue': '#3DA5FF'}; pal.update(E.get('palette', {})); pal.update(cfg.get('palette', {})); acc = pal['blue'].lstrip('#')
rgb = '[' + ','.join(f'{int(acc[i:i+2], 16)}/255' for i in (0, 2, 4)) + ']'
s = open(os.path.join(ep.SCRIPTS, 'broll_modelo.jsx'), encoding='utf-8').read()
s = (s.replace('__COMP__', n + '_' + cfg['slug'] + '_9x16').replace('__DIR__', E['epDir'] + 'Recursos/Broll/')
      .replace('__ACCENT__', rgb).replace('__B__', json.dumps(B.get('items', []), ensure_ascii=False))
      .replace('__HOOK__', json.dumps(B.get('hook'), ensure_ascii=False)).replace('__LOG__', M + 'broll_log.txt'))
loc = M + n + '_broll.jsx'; open(loc, 'w', encoding='utf-8').write(s)
print(ep.run_jsx(loc, M + 'broll_log.txt', 300))
