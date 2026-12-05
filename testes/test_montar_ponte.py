"""Conferencia da montagem lida de volta do Premiere (scripts/montar_ponte.py: conferir)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import KIT
sys.path.insert(0, os.path.join(KIT, 'scripts'))
import montar_ponte

PCS = [(100, 130, {'x': 700.0}), (200, 260, {'x': 300.0})]


def lido(**mud):
    v = [{'ini': 0, 'fim': 30, 'ent': 100, 'sai': 130, 'mov': {'x': 700.0, 'y': 960, 'escala': 178}},
         {'ini': 30, 'fim': 90, 'ent': 200, 'sai': 260, 'mov': {'x': 300.0, 'y': 960, 'escala': 178}}]
    a = [{'ini': c['ini'], 'fim': c['fim'], 'ent': c['ent'], 'sai': c['sai']} for c in v]
    for k, f in mud.items():
        f(v, a)
    return {'video': v, 'audio': a}


class Conferir(unittest.TestCase):
    def test_montagem_certa_nao_tem_erro(self):
        self.assertEqual(montar_ponte.conferir(lido(), PCS), [])

    def test_buraco_entre_pedacos(self):
        def f(v, a): v[1]['ini'] = 31; a[1]['ini'] = 31
        self.assertTrue(any('buraco' in e for e in montar_ponte.conferir(lido(x=f), PCS)))

    def test_trecho_errado_e_enquadramento_errado(self):
        def f(v, a): v[0]['ent'] = 101; v[1]['mov']['escala'] = 100
        e = montar_ponte.conferir(lido(x=f), PCS)
        self.assertTrue(any('trecho' in x for x in e) and any('enquadramento' in x for x in e))

    def test_audio_faltando_ou_fora_do_video(self):
        def f(v, a): a.pop()
        self.assertTrue(any('audio' in e for e in montar_ponte.conferir(lido(x=f), PCS)))
        def g(v, a): a[0]['ent'] = 99
        self.assertTrue(any('audio fora' in e for e in montar_ponte.conferir(lido(x=g), PCS)))

    def test_clipe_a_mais_duplicado(self):
        def f(v, a): v.append(dict(v[-1])); a.append(dict(a[-1]))
        self.assertTrue(any('3 clipes de video para 2' in e for e in montar_ponte.conferir(lido(x=f), PCS)))


if __name__ == '__main__':
    unittest.main()
