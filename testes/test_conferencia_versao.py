"""Testes do leitor unico da transcricao (ep.read_words), da ferramenta de conferencia e do controle de versao (2026-12-05)."""
import json, os, shutil, subprocess, sys, tempfile, unittest, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import KIT, PY
sys.path.insert(0, os.path.join(KIT, 'scripts'))

NOWIN = 0x08000000

# linhas como o whisper grava: as 2 do meio sao JSON invalido (aspas de citacao sem escape)
PALAVRAS = '''{"start":1000,"end":1200,"text":"Ele"}
{"start":1200,"end":1400,"text":""eu"}
{"start":1400,"end":1700,"text":"fiz""}
{"start":1700,"end":1900,"text":"livros","}
{"start":1900,"end":2000,"text":" "}
{"start":2000,"end":2300,"text":"fim."}
'''


class Pasta(unittest.TestCase):
    """work/ falso: ep.json, ep_words.json, ep_16k.wav sintetico (fala 1,0-2,0 s e 2,5-4,0 s), cortes.json, pr_plan.json."""
    def setUp(self):
        self.velho = os.getcwd()
        self.d = tempfile.mkdtemp(prefix='kit_conf_'); os.chdir(self.d)
        json.dump({'epDir': self.d, 'source': 'nao_existe.mp4'}, open('ep.json', 'w'))
        open('ep_words.json', 'w', encoding='utf-8').write(PALAVRAS)
        sr = 16000; t = np.arange(int(5 * sr)) / sr
        x = np.where(((t >= 1.0) & (t < 2.0)) | ((t >= 2.5) & (t < 4.0)), 8000 * np.sin(2 * np.pi * 220 * t), 3)
        with wave.open('ep_16k.wav', 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(x.astype(np.int16).tobytes())
        json.dump([['IG01', 'Teste', [[0.9, 2.1], [2.4, 4.1]]]], open('cortes.json', 'w'))
        json.dump({'IG01': [{'in': 0.9, 'out': 1.5, 'at': 0, 'x': 540}, {'in': 1.5, 'out': 2.1, 'at': 0.6, 'x': 300},
                            {'in': 2.4, 'out': 4.1, 'at': 1.2, 'x': 540}]}, open('pr_plan.json', 'w'))
        for m in ('conferencia', 'versao'):
            sys.modules.pop(m, None)

    def tearDown(self):
        os.chdir(self.velho); shutil.rmtree(self.d, ignore_errors=True)


class LeitorUnico(Pasta):
    def test_recupera_linhas_invalidas_e_tira_aspas(self):
        import ep
        W = ep.read_words('ep_words.json')
        self.assertEqual([w['w'] for w in W], ['Ele', 'eu', 'fiz', 'livros,', 'fim.'])
        self.assertEqual((W[1]['t'], W[1]['e']), (1.2, 1.4))

    def test_normalizado_e_json_valido_e_igual(self):
        import ep
        out = ep.normalizar('ep_words.json')
        self.assertEqual(json.load(open(out, encoding='utf-8')), ep.read_words('ep_words.json'))
        self.assertEqual(ep.read_words(out), ep.read_words('ep_words.json'))


class Conferencia(Pasta):
    def test_silencios_com_meio_e_duracao(self):
        import conferencia
        S = conferencia.silencios(0.5, 3.0)
        self.assertEqual(len(S), 2)
        self.assertAlmostEqual(S[1]['inicio'], 2.0, places=2); self.assertAlmostEqual(S[1]['fim'], 2.5, places=2)
        self.assertAlmostEqual(S[1]['dur'], 0.5, places=2); self.assertAlmostEqual(S[1]['meio'], 2.25, places=2)

    def test_janela_invalida_da_erro_claro(self):
        import conferencia
        for a, b in ((3, 2), (-1, 2), (99, 100)):
            with self.assertRaises(SystemExit):
                conferencia.volumes(a, b)

    def test_palavra_que_comecou_antes_entra(self):
        import conferencia
        ws = conferencia.palavras_trecho(1.5, 1.8)
        self.assertEqual([(w['w'], w['antes']) for w in ws], [('fiz', True), ('livros,', False)])

    def test_borda_em_voz_e_em_silencio(self):
        import conferencia
        self.assertEqual(conferencia.borda(1.5, 'out')['flag'][:2], '!!')
        self.assertEqual(conferencia.borda(2.25, 'in')['flag'], '')

    def test_emendas_do_plano_pulam_troca_de_camera(self):
        import conferencia
        B = conferencia.bordas_do_corte('IG01', plano=True)
        self.assertEqual([(t, k) for t, k, _ in B], [(0.9, 'in'), (2.1, 'out'), (2.4, 'in'), (4.1, 'out')])


class Versao(Pasta):
    def test_etapa_fica_velha_quando_o_tempo_muda(self):
        import versao
        versao.marcar('IG01', 'plano'); versao.marcar('IG01', 'lote')
        self.assertEqual(versao.situacao('IG01')['plano'], 'ok')
        json.dump([['IG01', 'Teste', [[0.9, 2.1], [2.4, 4.0]]]], open('cortes.json', 'w'))
        self.assertEqual(versao.situacao('IG01')['plano'], 'velho')
        self.assertIn('desatualizado', versao.falta(versao.situacao('IG01')))

    def test_refazer_etapa_invalida_as_seguintes(self):
        import versao
        for e in versao.ETAPAS:
            versao.marcar('IG01', e)
        self.assertEqual(versao.falta(versao.situacao('IG01')), 'PRONTO PARA ASSISTIR')
        versao.marcar('IG01', 'lote')
        s = versao.situacao('IG01')
        self.assertEqual((s['plano'], s['lote'], s['montado'], s['salvo']), ('ok', 'ok', '-', '-'))

    def test_nova_versao_arquiva_e_muda_nome(self):
        import versao
        json.dump({'IG01': 'seq-1'}, open('seqs.json', 'w'))
        versao.marcar('IG01', 'plano')
        v, arq = versao.nova('IG01')
        self.assertEqual(v, 2)
        guardado = json.load(open(arq, encoding='utf-8'))
        self.assertEqual((guardado['versao'], guardado['sequencia']), (1, 'seq-1'))
        self.assertEqual(versao.nome_sequencia('IG01', 'Teste'), 'IG01 v2 - Teste')
        self.assertEqual(versao.situacao('IG01')['plano'], '-')

    def test_el_montar_para_com_plano_velho_e_com_corte_ja_montado(self):
        import versao
        sys.modules.pop('el_montar', None); import el_montar
        versao.marcar('IG01', 'plano'); versao.marcar('IG01', 'lote'); versao.marcar('IG01', 'montado')
        self.assertIn('ja foi montado', el_montar.checar('IG01'))
        self.assertEqual(el_montar.checar('IG01', forcar=True), '')
        json.dump([['IG01', 'Teste', [[0.9, 2.0], [2.4, 4.1]]]], open('cortes.json', 'w'))
        self.assertIn('OUTROS tempos', el_montar.checar('IG01', forcar=True))


class AbrirProjeto(unittest.TestCase):
    def setUp(self):
        self.velho = os.getcwd(); self.d = tempfile.mkdtemp(prefix='kit_abrir_'); os.chdir(self.d)
        sys.modules.pop('abrir_projeto', None)

    def tearDown(self):
        os.chdir(self.velho); shutil.rmtree(self.d, ignore_errors=True)

    def test_varios_prproj_sem_chave_para(self):
        import abrir_projeto
        for n in ('A.prproj', 'B.prproj'):
            open(n, 'w').close()
        with self.assertRaises(SystemExit):
            abrir_projeto.projeto('pr', {'epDir': self.d})

    def test_um_prproj_e_fixado_no_ep_json(self):
        import abrir_projeto
        open('Ep.prproj', 'w').close(); json.dump({'epDir': self.d}, open('ep.json', 'w'))
        p = abrir_projeto.projeto('pr', {'epDir': self.d})
        self.assertTrue(p.endswith('Ep.prproj'))
        self.assertEqual(json.load(open('ep.json'))['prproj'], 'Ep.prproj')
        open('Copia.prproj', 'w').close()                       # copia guardada depois nao troca o projeto
        self.assertTrue(abrir_projeto.projeto('pr', json.load(open('ep.json'))).endswith('Ep.prproj'))


if __name__ == '__main__':
    unittest.main()
