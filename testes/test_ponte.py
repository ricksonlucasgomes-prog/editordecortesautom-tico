"""Ponte Kit: servidor (ponte/client/servidor.js) + biblioteca (ponte/host/kit.jsx) + cliente (scripts/ponte.py),
testados com um Premiere falso no Node (testes/ponte_falsa.js)."""
import json, os, shutil, subprocess, sys, tempfile, time, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import KIT
sys.path.insert(0, os.path.join(KIT, 'scripts'))
import ponte

PORTA = 8790


@unittest.skipUnless(shutil.which('node'), 'sem Node')
class Ponte(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='kit_ponte_')
        cls.env_antes = {k: os.environ.get(k) for k in ('LOCALAPPDATA', 'KIT_PONTE_PORTA_PR', 'KIT_PONTE_PORTA_AE')}
        os.environ.update(LOCALAPPDATA=cls.tmp, KIT_PONTE_PORTA_PR=str(PORTA), KIT_PONTE_PORTA_AE=str(PORTA + 1))
        cls.node = subprocess.Popen(['node', os.path.join(KIT, 'testes', 'ponte_falsa.js')], env=dict(os.environ, KIT_PONTE_PORTA=str(PORTA)),
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=0x08000000)
        for _ in range(100):
            if ponte.ligada('pr'):
                break
            time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.node.kill(); cls.node.wait()
        for k, v in cls.env_antes.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_ping_diz_programa_e_versao(self):
        r = ponte.ping('pr')
        self.assertEqual((r['app'], r['versao'], r['ponte']), ('PPRO', '27.0.0', 'kit.ponte'))

    def test_token_criado_na_pasta_do_painel(self):
        tok = open(os.path.join(self.tmp, 'PainelCortes', 'ponte_token.txt')).read().strip()
        self.assertEqual(len(tok), 32)

    def test_info_lista_sequencias(self):
        d = ponte.chamar('pr', 'kit_info')
        self.assertEqual(d['projeto'], '#11.prproj')
        s = d['sequencias'][0]
        self.assertEqual((s['nome'], s['fps'], s['largura'], s['altura'], s['duracao'], s['clipes_v1']), ('IG01', 30, 1080, 1920, 48, 2))

    def test_clipes_com_enquadramento_em_pixels(self):
        c = ponte.chamar('pr', 'kit_clipes', 'IG01')['clipes']
        self.assertEqual(len(c), 2)
        self.assertEqual(c[0]['movimento'], {'x': 540, 'y': 1296, 'escala': 240})
        self.assertAlmostEqual(c[1]['entrada'], 7637.13)

    def test_sequencia_ocupada_so_e_devolvida_quando_pede_retomada(self):
        projeto = r'D:\ep\#11.prproj'
        with self.assertRaisesRegex(ponte.PonteErro, 'ja existe e tem 2 clipes'):
            ponte.chamar('pr', 'kit_sequencia', projeto, 'BASE 9x16', 'IG01')
        s = ponte.chamar('pr', 'kit_sequencia', projeto, 'BASE 9x16', 'IG01', True)
        self.assertEqual(s, {'id': 'seq-ig01', 'nome': 'IG01', 'nova': False, 'clipes': 2})
        self.assertEqual(len(ponte.chamar('pr', 'kit_clipes', 'IG01')['clipes']), 2)

    def test_erro_da_biblioteca_vira_excecao_clara(self):
        with self.assertRaisesRegex(ponte.PonteErro, 'sequencia nao encontrada'):
            ponte.chamar('pr', 'kit_clipes', 'IG99')

    def test_eval_livre_e_erro_com_mensagem(self):
        self.assertEqual(ponte.eval_script('pr', '1 + 2'), '3')
        with self.assertRaisesRegex(ponte.PonteErro, 'quebrou'):
            ponte.eval_script('pr', 'throw new Error("quebrou")')

    def test_texto_com_acento_aspas_e_controle_volta_intacto(self):
        r = ponte.eval_script('pr', 'kit_json({t: "Açaí \\"x\\"\\n\\u0001"})')
        self.assertEqual(json.loads(r), {'t': 'Açaí "x"\n\u0001'})

    def test_so_aceita_funcoes_kit(self):
        with self.assertRaisesRegex(ponte.PonteErro, 'funcao invalida'):
            ponte.chamar('pr', 'alert', 'oi')

    def test_token_errado_e_recusado(self):
        p = os.path.join(self.tmp, 'PainelCortes', 'ponte_token.txt'); bom = open(p).read()
        try:
            open(p, 'w').write('x' * 32)
            with self.assertRaisesRegex(ponte.PonteErro, 'token'):
                ponte.eval_script('pr', '1')
        finally:
            open(p, 'w').write(bom)

    def test_programa_travado_da_tempo_esgotado(self):
        with self.assertRaisesRegex(ponte.PonteErro, 'tempo esgotado'):
            ponte.eval_script('pr', 'DEMORA', tempo_s=0.3)

    def test_recarregar_carrega_a_biblioteca_do_kit(self):
        self.assertRegex(ponte.recarregar('pr'), r'^ok: \d+ funcoes$')
        self.assertTrue(ponte.eval_script('pr', 'CARREGADOS[CARREGADOS.length - 1]').endswith('ponte/host/kit.jsx'))
        self.assertEqual(ponte.eval_script('pr', 'typeof kit_montagem + " " + typeof kit_sequencia'), 'function function')

    def test_programa_sem_ponte_responde_desligado(self):
        self.assertFalse(ponte.ligada('ae'))
        with self.assertRaisesRegex(ponte.PonteErro, 'nao respondeu'):
            ponte.chamar('ae', 'kit_info')


if __name__ == '__main__':
    unittest.main()
