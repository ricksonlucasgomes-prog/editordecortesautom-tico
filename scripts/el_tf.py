"""el_tf.py [--escala 178] IG01=id1,id2,... [IG02=...] : enquadramento de todos os clipes para o Edit Link set_clip_properties_batch.
Os ids sao os clipes de VIDEO que o add_to_timeline_batch devolveu, na ordem. x do rosto vem do pr_plan.json (calculado a 178%).
Escala padrao 178 (video 16:9 enchendo a tela 9:16). Outra escala E (ex.: 240 para esconder faixa de propaganda):
x = 540 - (540 - x178) * E/178, limitado a +-(1920*E/200); y = 1080*E/200 (topo do video no topo da tela).
Saida: work/el_tf.json. Rode de dentro de <episodio>/work."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep
from el_montar import fps_do_video, pedacos

def enquadra(pcs, ids, escala):
    half = 1920 * escala / 200; y = 960 if escala == 178 else round(1080 * escala / 200, 1); out = []
    for cid, (_, _, pc) in zip(ids, pcs):
        x = 540 - (540 - pc['x']) * escala / 178.0
        x = max(1080 - half, min(half, x))
        out.append({'clipId': cid, 'properties': {'scale': escala, 'position': {'x': round(x, 1), 'y': y}}})
    return out

if __name__ == '__main__':
    args = sys.argv[1:]; escala = 178.0
    if '--escala' in args:
        i = args.index('--escala'); escala = float(args[i + 1]); del args[i:i + 2]
    fps = fps_do_video(ep.load()['src'])
    P = json.load(open('pr_plan.json', encoding='utf-8')); items = []
    for arg in args:
        n, ids = arg.split('='); ids = ids.split(',')
        pcs = pedacos(P[n], fps)
        assert len(ids) == len(pcs), f'{n}: {len(ids)} ids para {len(pcs)} pedacos'
        items += enquadra(pcs, ids, escala)
    json.dump({'items': items}, open('el_tf.json', 'w'))
    print(len(items), 'clipes -> el_tf.json', f'(escala {escala:g})')
