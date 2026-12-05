"""Reconhecimento do episodio (scripts/midia.py) e perfis de cliente (scripts/perfil.py)."""
import json, os, shutil, subprocess, sys, tempfile, unittest
from fractions import Fraction
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import KIT
sys.path.insert(0, os.path.join(KIT, 'scripts'))
import midia, perfil, montar_ponte


def sonda(largura=1920, altura=1080, fps='30/1', media=None, audios=1, dur=3600.0):
    return lambda v: {'arquivo': os.path.basename(v), 'largura': largura, 'altura': altura, 'fps': fps,
                      'fps_variavel': bool(media and media != fps), 'duracao': dur, 'codec': 'h264',
                      'audios': [{'faixa': i, 'canais': 2, 'layout': 'stereo', 'idioma': '', 'titulo': ''} for i in range(audios)]}


class Base(unittest.TestCase):
    def setUp(self):
        self.raiz = tempfile.mkdtemp()
        self.ep = os.path.join(self.raiz, 'Podcast assego', 'TESTE-EPISÓDIO #999_001_1080p')
        os.makedirs(os.path.join(self.ep, 'Cortes'))

    def tearDown(self):
        shutil.rmtree(self.raiz, ignore_errors=True)

    def arq(self, nome, tam=10):
        with open(os.path.join(self.ep, nome), 'wb') as f:
            f.write(b'0' * tam)


class Perfil(Base):
    def test_cliente_herda_do_padrao(self):
        p = perfil.carregar('assego')
        self.assertEqual(p['palette']['blue'], '#3DA5FF')
        self.assertEqual(p['fonts']['head'], 'Anton-Regular')              # veio do padrao
        self.assertEqual(p['cortes']['maximoComTelaFinal'], 60)
        self.assertIn('AZUL', p['orientacao']['outros'])
        self.assertIn('propaganda', p['orientacao']['anuncios'])           # o padrao completa o que o cliente nao disse

    def test_todos_os_perfis_carregam(self):
        lista = perfil.listar()
        self.assertEqual(lista[0][0], 'padrao')
        for slug, _ in lista:
            p = perfil.carregar(slug)
            self.assertTrue(p['palette'] and p['fonts'] and p['cortes']['duracao'], slug)

    def test_sugerir_pelo_nome_da_pasta(self):
        self.assertEqual(perfil.sugerir('Podcast assego', '#141'), 'assego')
        self.assertEqual(perfil.sugerir('INTELIGÊNCIA ARTIFICIAL ... Além da Ciência 11'), 'alem-da-ciencia')
        self.assertEqual(perfil.sugerir('Snider Cast'), 'padrao')

    def test_aplicar_nao_apaga_o_que_o_episodio_ja_tem(self):
        E = {'brandLine': 'MEU RODAPE', 'palette': {'gold': '#000000'}}
        perfil.aplicar(E, perfil.carregar('alem-da-ciencia'), '#11')
        self.assertEqual(E['brandLine'], 'MEU RODAPE')
        self.assertEqual(E['palette']['gold'], '#000000')
        self.assertEqual(E['palette']['blue'], '#00E0A4')
        self.assertEqual(E['perfil'], 'alem-da-ciencia')
        self.assertEqual(perfil.marca(perfil.carregar('alem-da-ciencia'), '#11'), 'ALÉM DA CIÊNCIA · #11')


class Midia(Base):
    def test_um_video_um_projeto_tudo_certo(self):
        self.arq('ep.mp4'); self.arq('ep.prproj')
        R = midia.detectar(self.ep, sonda=sonda())
        self.assertEqual((R['video'], R['projeto'], R['duvidas'], R['faltando'], R['avisos']), ('ep.mp4', 'ep.prproj', [], [], []))

    def test_dois_videos_pergunta_e_guarda_a_resposta(self):
        self.arq('a.mp4', 50); self.arq('b.mov', 10); self.arq('ep.prproj')
        R = midia.detectar(self.ep, sonda=sonda())
        self.assertEqual([d['chave'] for d in R['duvidas']], ['source'])
        self.assertEqual([o['valor'] for o in R['duvidas'][0]['opcoes']], ['a.mp4', 'b.mov'])   # maior primeiro
        with self.assertRaises(ValueError):
            midia.responder(R, 'source', 'outro.mp4')
        R['escolhas']['source'] = 'b.mov'
        R = midia.detectar(self.ep, R['escolhas'], sonda=sonda())
        self.assertEqual((R['video'], R['duvidas']), ('b.mov', []))
        midia.gravar(R)
        R2 = midia.detectar(self.ep, sonda=sonda())                       # da segunda vez nao pergunta
        self.assertEqual((R2['video'], R2['duvidas']), ('b.mov', []))

    def test_sem_video_e_sem_projeto_falta(self):
        R = midia.detectar(self.ep, sonda=sonda())
        self.assertEqual(len(R['faltando']), 2)

    def test_dois_projetos_e_duas_faixas_de_audio(self):
        self.arq('ep.mp4'); self.arq('a.prproj'); self.arq('b.prproj')
        R = midia.detectar(self.ep, sonda=sonda(audios=2))
        self.assertEqual(sorted(d['chave'] for d in R['duvidas']), ['audio', 'prproj'])
        R = midia.detectar(self.ep, {'prproj': 'b.prproj', 'audio': 1}, sonda=sonda(audios=2))
        self.assertEqual((R['projeto'], R['duvidas']), ('b.prproj', []))

    def test_avisos_de_fps_variavel_e_resolucao(self):
        self.arq('ep.mp4'); self.arq('ep.prproj')
        R = midia.detectar(self.ep, sonda=sonda(largura=3840, altura=2160, fps='30/1', media='2997/100'))
        self.assertEqual(len(R['avisos']), 2)
        self.assertTrue(any('VARIAVEIS' in a for a in R['avisos']) and any('3840x2160' in a for a in R['avisos']))

    def test_gravar_cria_ep_json_com_perfil_sugerido(self):
        self.arq('ep.mp4'); self.arq('ep.prproj')
        E = midia.gravar(midia.detectar(self.ep, sonda=sonda(fps='30000/1001')))
        self.assertEqual((E['source'], E['prproj'], E['perfil'], E['ep']), ('ep.mp4', 'ep.prproj', 'assego', '#999'))
        self.assertEqual(E['midia']['fps'], '30000/1001')
        self.assertEqual(E['brandLine'], 'PAUTAS MILITARES · ASSEGO')
        self.assertEqual(E['legenda']['capSize'], 150)
        with open(os.path.join(self.ep, 'work', 'ep.json'), encoding='utf-8') as f:
            self.assertEqual(json.load(f)['perfil'], 'assego')

    def test_gravar_mantem_travas_e_cores_do_episodio(self):
        self.arq('ep.mp4'); self.arq('ep.prproj')
        os.makedirs(os.path.join(self.ep, 'work'))
        with open(os.path.join(self.ep, 'work', 'ep.json'), 'w', encoding='utf-8') as f:
            json.dump({'source': 'ep.mp4', 'travas': [936.19], 'palette': {'gold': '#123456'}, 'perfil': 'sem-groselha'}, f)
        E = midia.gravar(midia.detectar(self.ep, sonda=sonda()))
        self.assertEqual((E['travas'], E['palette'], E['perfil']), ([936.19], {'gold': '#123456'}, 'sem-groselha'))

    def test_video_real_2997_com_duas_faixas(self):
        v = os.path.join(self.ep, 'ep.mp4')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=size=1920x1080:rate=30000/1001:duration=1',
                        '-f', 'lavfi', '-i', 'sine=duration=1', '-f', 'lavfi', '-i', 'sine=frequency=880:duration=1',
                        '-map', '0', '-map', '1', '-map', '2', '-c:v', 'libx264', '-preset', 'ultrafast', '-c:a', 'aac', v], check=True)
        m = midia.sondar(v)
        self.assertEqual((m['largura'], m['altura'], m['fps'], m['fps_variavel'], len(m['audios'])), (1920, 1080, '30000/1001', False, 2))
        self.assertAlmostEqual(m['duracao'], 1.0, delta=0.1)


class Montagem(unittest.TestCase):
    def test_sequencia_com_fps_diferente_do_video_para(self):
        f = Fraction(30000, 1001)
        self.assertEqual(montar_ponte.checar_sequencia({'fps': 29.97, 'largura': 1080, 'altura': 1920}, f), [])
        e = montar_ponte.checar_sequencia({'fps': 30, 'largura': 1080, 'altura': 1920}, f)
        self.assertTrue(e and '29,97' in e[0])
        self.assertTrue(montar_ponte.checar_sequencia({'fps': 30, 'largura': 1920, 'altura': 1080}, Fraction(30)))

    def test_video_fora_do_padrao_para(self):
        ok = {'largura': 1920, 'altura': 1080, 'fps_variavel': False}
        self.assertEqual(montar_ponte.checar_video(ok), [])
        self.assertEqual(len(montar_ponte.checar_video(dict(ok, altura=2160, largura=3840, fps_variavel=True))), 2)


if __name__ == '__main__':
    unittest.main()
