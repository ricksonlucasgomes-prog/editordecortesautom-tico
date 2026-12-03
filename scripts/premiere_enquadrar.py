"""PASSO 1g — premiere_enquadrar.py IG01=000f4331 IG02=000f43c3 ... : monta work/batch_tf.json para o Edit Link
set_clip_properties_batch (escala 178 % e posição X no rosto, y 960). O valor depois do = é o id do 1º clipe de VÍDEO
da sequência (Edit Link list_sequence_tracks). ATENÇÃO: os ids NÃO seguem em ordem entre sequências — leia cada uma.
Se a faixa tiver ids fora de sequência, passe a lista completa: IG01=id1,id2,id3,..."""
import json, sys
P = json.load(open('pr_plan.json')); items = []
for arg in sys.argv[1:]:
    n, ids = arg.split('=')
    ids = ids.split(',')
    if len(ids) == 1: ids = ['%08x' % (int(ids[0], 16) + i) for i in range(len(P[n]))]
    assert len(ids) == len(P[n]), f'{n}: {len(ids)} ids para {len(P[n])} pedaços'
    for cid, pc in zip(ids, P[n]):
        items.append({'clipId': cid, 'properties': {'scale': 178, 'position': {'x': round(pc['x'], 1), 'y': 960}}})
json.dump({'items': items}, open('batch_tf.json', 'w'))
print(len(items), 'clipes -> batch_tf.json')
