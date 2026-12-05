"""Conferencia da montagem lida de volta do Premiere (scripts/montar_ponte.py: conferir)."""
import contextlib, io, json, os, sys, unittest
from pathlib import Path
from unittest.mock import Mock, patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import KIT, Episodio
sys.path.insert(0, os.path.join(KIT, 'scripts'))
import montar_ponte, preparar, versao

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


class RetomarMontagem(unittest.TestCase):
    def setUp(self):
        episodio = Episodio()
        self.addCleanup(episodio.apaga)
        anterior = os.getcwd()
        self.addCleanup(os.chdir, anterior)
        os.chdir(episodio.work)
        self.projeto = str(Path(episodio.ep) / 'Teste.prproj')
        self.source = str(Path(episodio.ep) / 'video.mp4')
        self.nome = 'IG01 - Primeiro'
        self.seq = {'id': 'seq-1', 'nome': self.nome, 'nova': False, 'clipes': 4}
        self.leitura = lido()
        self.info = {'sequencias': [dict(self.seq, fps=30, largura=1080, altura=1920, clipes_v1=2)]}
        plano = [{'in': fi / 30, 'out': fo / 30, 'x': pc['x']} for fi, fo, pc in PCS]
        Path('pr_plan.json').write_text(json.dumps({'IG01': plano}), encoding='utf-8')
        Path('seqs.json').write_text(json.dumps({'IG02': 'seq-2'}), encoding='utf-8')
        versao.marcar('IG01', 'plano')

        self.chamadas = []
        self.enterContext(patch.object(montar_ponte.ep, 'load', return_value={
            'src': self.source, 'epDir': episodio.ep + os.sep, 'prproj': 'Teste.prproj'}))
        self.enterContext(patch.object(montar_ponte.midia, 'sondar', return_value={
            'largura': 1920, 'altura': 1080, 'fps': '30/1', 'fps_variavel': False}))
        self.enterContext(patch.object(montar_ponte.ponte, 'recarregar'))
        self.enterContext(patch.object(montar_ponte.ponte, 'chamar', side_effect=self.ponte_falsa))

    def ponte_falsa(self, app, funcao, *args, **kwargs):
        self.chamadas.append(funcao)
        if funcao == 'kit_sequencia' and self.seq['clipes'] and not (len(args) == 4 and args[3]):
            raise montar_ponte.ponte.PonteErro('a sequencia ja existe e tem clipes')
        return {
            'kit_info': self.info, 'kit_sequencia': self.seq,
            'kit_montagem': self.leitura, 'kit_salvar': {'salvo': self.projeto},
            'kit_importar': {'id': 'video-1'}, 'kit_montar': {'clipes': 2, 'quadros': 90},
        }[funcao]

    def test_retoma_sem_montar_de_novo_e_registra_a_mesma_sequencia(self):
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            self.assertEqual(montar_ponte.main(['IG01']), 0)
        self.assertIn('retomada', saida.getvalue())
        self.assertEqual(self.chamadas, ['kit_info', 'kit_sequencia', 'kit_info', 'kit_montagem', 'kit_salvar'])
        self.assertEqual(json.loads(Path('seqs.json').read_text(encoding='utf-8')), {'IG01': 'seq-1', 'IG02': 'seq-2'})
        self.assertEqual(versao.situacao('IG01'), dict(plano='ok', lote='ok', montado='ok', conferido='-', salvo='ok'))

    def test_sequencia_incompleta_para_sem_salvar_nem_seguir_para_outro_corte(self):
        self.leitura['audio'].pop()
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(SystemExit, 'IG01.*PAREI.*clipes de audio'):
            montar_ponte.main(['IG01', 'IG02'])
        self.assertEqual(self.chamadas, ['kit_info', 'kit_sequencia', 'kit_info', 'kit_montagem'])
        self.assertEqual(json.loads(Path('seqs.json').read_text(encoding='utf-8')), {'IG02': 'seq-2'})
        self.assertFalse(versao.ok('IG01', 'montado'))

    def test_sequencia_ja_marcada_continua_protegida(self):
        versao.marcar('IG01', 'montado')
        with self.assertRaisesRegex(montar_ponte.ponte.PonteErro, 'ja existe e tem clipes'):
            montar_ponte.main(['IG01'])
        self.assertEqual(self.chamadas, ['kit_info', 'kit_sequencia'])

    def test_sequencia_vazia_e_montada_e_conferida_antes_de_salvar(self):
        self.seq['clipes'] = 0
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(montar_ponte.main(['IG01']), 0)
        self.assertEqual(self.chamadas, ['kit_info', 'kit_sequencia', 'kit_info', 'kit_importar', 'kit_montar',
                                         'kit_montagem', 'kit_salvar'])

    def test_preparar_para_o_lote_ao_encontrar_uma_sequencia_divergente(self):
        versao.marcar('IG02', 'plano')
        andamento = Mock(d={'cortes': {}})
        msg = 'IG01: a sequencia nao bate com o plano'
        with patch.object(preparar, 'rodar', return_value=(1, msg)) as rodar:
            with self.assertRaisesRegex(RuntimeError, 'sequencia nao bate com o plano'):
                preparar.e_montar(andamento, '', os.getcwd(), {}, ['IG01', 'IG02'], {})
        self.assertEqual(rodar.call_count, 1)
        self.assertEqual(andamento.d['cortes'], {'IG01': {'erro': msg}})


if __name__ == '__main__':
    unittest.main()
