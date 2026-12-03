"""PASSO 5 — qa.py IG01 [t1,t2,...] : exporta quadros da comp (padrão: a cada 1,5 s do início ao fim) e monta folhas
de conferência em motion/qa/IG01_folhaN.jpg (10 quadros por folha, com o tempo em amarelo). OLHE TODAS as folhas:
rosto cortado, texto duplicado (neon + legenda iguais), legenda escondida, foto pixelada, objeto saindo da tela,
máscara errada nas letras atrás, B-roll com pessoa identificável fora de contexto."""
import json, sys, os, glob, time, re, subprocess
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep
E = ep.load(); n = sys.argv[1]; M = E['motion']
cfg = json.load(open(M + n + '_cfg.json', encoding='utf-8'))
comp = n + '_' + cfg['slug'] + '_9x16'
tag = str(int(time.time())); od = M + f'qa/{n}_{tag}/'; os.makedirs(od, exist_ok=True)
T = [float(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else None
js = ('(function(){var P=app.project;var c=null;for(var i=1;i<=P.numItems;i++){var it=P.item(i);if(it instanceof CompItem&&it.name=="' + comp + '")c=it;}'
      + ('var T=' + json.dumps(T) + ';' if T else 'var T=[];for(var t=0.6;t<c.duration;t+=1.5)T.push(t);')
      + 'for(var k=0;k<T.length;k++){var s=("0"+k).slice(-2);c.saveFrameToPng(T[k],new File("' + od + 'f"+s+"_"+T[k].toFixed(1)+".png"));}'
      + 'var f=new File("' + M + 'qa_log.txt");f.encoding="UTF-8";f.open("w");f.write(""+T.length);f.close();})();')
loc = M + 'qa_' + n + '.jsx'; open(loc, 'w', encoding='utf-8').write(js)
out = ep.run_jsx(loc, M + 'qa_log.txt', 600)
total = int(re.findall(r'\d+', out)[0])
for _ in range(600):                       # o After grava os PNG em segundo plano: espera todos
    if len(glob.glob(od + 'f*.png')) >= total: break
    time.sleep(1)
time.sleep(3)
fs = sorted(glob.glob(od + 'f*.png')); w, h = 270, 480
for part in range((len(fs) + 9) // 10):
    sub = fs[part*10:(part+1)*10]; S = Image.new('RGB', (w*5, h*2), 'black')
    for i, f in enumerate(sub):
        S.paste(Image.open(f).convert('RGB').resize((w, h)), ((i % 5)*w, (i // 5)*h))
        ImageDraw.Draw(S).text(((i % 5)*w + 4, (i // 5)*h + 4), f.split('_')[-1][:-4], fill='yellow')
    out = M + f'qa/{n}_folha{part}.jpg'; S.save(out, quality=85); print(out)
