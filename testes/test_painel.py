import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import Episodio, painel

P = painel()


class LerEstado(unittest.TestCase):
    def setUp(self):
        self.e = Episodio()

    def tearDown(self):
        self.e.apaga()

    def test_resumo_le_cortes_proximo_passo_e_aguardando(self):
        r = P['resumo'](self.e.ep, True)
        self.assertEqual(r['n'], 2)
        self.assertTrue(r['aguarda'])
        self.assertIn('2 - cortes montados', r['etapa'])
        ig1, ig2 = r['cortes']
        self.assertEqual(ig1['ig'], 'IG01')
        self.assertTrue(ig1['montado'])
        self.assertFalse(ig1['aprovado'])
        self.assertEqual(ig1['proxima'], 'Aprovado')
        self.assertTrue(ig2['aprovado'])
        self.assertTrue(ig2['etapas'][7], 'comp pronta conta como Comp no After')

    def test_reprovado_aparece_como_reprovado(self):
        self.e.escreve('work/ESTADO.md', self.e.le('work/ESTADO.md').replace('montado, aguardando aprovacao', 'REPROVADO: fraco'))
        c = P['resumo'](self.e.ep, True)['cortes'][0]
        self.assertTrue(c['reprovado'])
        self.assertEqual(c['proxima'], 'Reprovado')

    def test_arquivos_avancam_etapas(self):
        self.e.escreve('Rastreados/IG01 rastreado - X.mp4', '')
        self.e.escreve('work/motion/IG01_words.json', '[]')
        c = P['resumo'](self.e.ep, True)['cortes'][0]
        self.assertTrue(c['etapas'][3] and c['etapas'][4])
        self.assertTrue(c['etapas'][2], 'etapa anterior a uma feita conta como feita')


class Decisoes(unittest.TestCase):
    def setUp(self):
        self.e = Episodio()

    def tearDown(self):
        self.e.apaga()

    def test_aprovar_escreve_no_estado_diario_e_recado(self):
        P['decidir'](self.e.ep, 'IG01', 'aprovado', '')
        est = self.e.le('work/ESTADO.md')
        self.assertRegex(est, r'\| IG01 \| Primeiro corte \| 1:00-2:00 \| 48,0 s \| APROVADO \(\d{4}-\d\d-\d\d\) \| - \|')
        self.assertIn('IG02 | Segundo "corte" (teste)', est, 'outras linhas ficam iguais')
        self.assertIn('IG01 APROVADO', self.e.le('work/DIARIO.md'))
        self.assertIn('- [ ]', self.e.le('work/RECADOS.md'))
        self.assertTrue(P['resumo'](self.e.ep, True)['cortes'][0]['aprovado'])

    def test_reprovar_guarda_motivo_sem_quebrar_tabela(self):
        P['decidir'](self.e.ep, 'IG01', 'reprovado', 'começo fraco | sem gancho')
        linha = [l for l in self.e.le('work/ESTADO.md').splitlines() if l.startswith('| IG01')][0]
        self.assertEqual(linha.count('|'), 10)
        self.assertIn('REPROVADO', linha)
        self.assertIn('começo fraco / sem gancho', linha)

    def test_corte_inexistente_da_erro_claro(self):
        with self.assertRaises(ValueError):
            P['decidir'](self.e.ep, 'IG09', 'aprovado', '')

    def test_recados_lista_abertos_e_cumpridos(self):
        P['recado_add'](self.e.ep, 'primeiro')
        with open(os.path.join(self.e.work, 'RECADOS.md'), 'a', encoding='utf-8') as f:
            f.write('- [x] 2026-12-01 — feito\n')
        r = P['recados'](self.e.ep)
        self.assertEqual(len(r), 2)
        self.assertTrue(r[0].startswith('[ ]') and r[1].startswith('[x]'))


class Ferramentas(unittest.TestCase):
    def setUp(self):
        self.e = Episodio()

    def tearDown(self):
        self.e.apaga()

    def cmd(self, chave, ig='IG01', args=None):
        return P['comando'](self.e.ep, chave, ig, args or {})

    def test_conferir_usa_todos_os_cortes(self):
        self.assertEqual(self.cmd('conferir')[-1], 'IG01,IG02')

    def test_bloqueia_quando_falta_passo_anterior(self):
        for chave, msg in (('rastrear', 'corte aprovado'), ('transcrever', 'rastrear'), ('gen', 'roteiro'),
                           ('qa', 'comp'), ('xml_reframe', 'XML'), ('mascaras', 'behind')):
            with self.subTest(chave=chave):
                with self.assertRaisesRegex(ValueError, msg):
                    self.cmd(chave)

    def test_sem_ep_json_bloqueia_tudo(self):
        os.remove(os.path.join(self.e.work, 'ep.json'))
        with self.assertRaisesRegex(ValueError, 'ep.json'):
            self.cmd('conferir')

    def test_mascaras_usa_trechos_do_behind_com_2_casas(self):
        self.e.escreve('work/motion/IG01_cfg.json', '{"behind": [[8.95, 10.5], [22.6, 24.9]]}')
        self.assertEqual(self.cmd('mascaras')[-2:], ['8.95:10.50', '22.60:24.90'])

    def test_rastrear_tira_acentos_e_aspas_do_titulo(self):
        self.e.escreve('work/reframe_IG01.json', '[]')
        c = self.cmd('rastrear', args={'titulo': 'IA vai acabar com profissões ("o morro desce")'})
        self.assertEqual(c[-1], 'IA vai acabar com profissoes')

    def test_ouvir_valida_trecho(self):
        self.assertEqual(self.cmd('ouvir', '', {'trecho': '12.5:20'})[-1], '12.5:20')
        with self.assertRaises(ValueError):
            self.cmd('ouvir', '', {'trecho': 'abc'})

    def test_corte_invalido(self):
        with self.assertRaisesRegex(ValueError, 'corte'):
            self.cmd('rastrear', 'XX')


class Progresso(unittest.TestCase):
    def test_le_porcentagem_e_x_de_y(self):
        f = P['progresso_log']
        self.assertAlmostEqual(f('a\nfolha 2 de 5 (40%) -> x.jpg\n')[0], 0.4)
        self.assertAlmostEqual(f('quadro 30/120\n')[0], 0.25)
        self.assertIsNone(f('rodando sem numero\n')[0])

    def test_tabela_ignora_linha_separadora(self):
        cab, rows = P['tabela']('| A | B |\n|---|---|\n| 1 | 2 |\n')
        self.assertEqual(cab, ['A', 'B'])
        self.assertEqual(rows, [['1', '2']])


PROPOSTA = """| IG01 | Primeiro corte | 1:00-2:00 | 48,0 s | proposto (~53 s) | - | - | - | - |"""


class ListaProposta(unittest.TestCase):
    """Fase da lista: o usuario assiste no player do painel e aprova/tira cada corte antes da montagem."""
    def setUp(self):
        self.e = Episodio()
        est = self.e.le('work/ESTADO.md').replace('| IG01 | Primeiro corte | 1:00-2:00 | 48,0 s | montado, aguardando aprovacao | - | - | - | - |', PROPOSTA)
        self.e.escreve('work/ESTADO.md', est)
        os.remove(os.path.join(self.e.work, 'cortes.json'))
        self.e.escreve('work/cortes_bruto.json', '[["IG01", "Primeiro", [[1.0, 2.5], [10.0, 11.0]]], ["IG02", "Segundo", [[20.0, 21.0]]]]')
        self.e.escreve('work/ep_words.json', '{"start":1100,"end":1400,"text":"Ola"}\n{"start":1500,"end":2000,"text":"pessoal."}\n'
                                             '{"start":5000,"end":5500,"text":"fora"}\n{"start":10200,"end":10800,"text":"Fim."}\n')

    def tearDown(self):
        self.e.apaga()

    def test_proposto_nao_conta_como_montado(self):
        c = P['resumo'](self.e.ep, True)['cortes'][0]
        self.assertFalse(c['montado'])
        self.assertEqual(c['proxima'], 'Montado no Premiere')
        self.assertTrue(c['na_lista'])

    def test_proposta_traz_trechos_texto_e_duracao(self):
        p = P['proposta'](self.e.ep)
        self.assertEqual(p['arquivo'], 'cortes_bruto.json')
        c = p['cortes'][0]
        self.assertEqual((c['ig'], c['titulo'], c['dur']), ('IG01', 'Primeiro', 2.5))
        self.assertEqual(c['trechos'], [{'a': 1.0, 'b': 2.5, 'txt': 'Ola pessoal.'}, {'a': 10.0, 'b': 11.0, 'txt': 'Fim.'}])

    def test_vale_o_arquivo_mais_recente(self):
        p = self.e.escreve('work/cortes.json', '[["IG01", "Refinado", [[1.1, 2.4]]]]')
        os.utime(p, (os.path.getmtime(p) + 60,) * 2)
        p = P['proposta'](self.e.ep)
        self.assertEqual((p['arquivo'], p['cortes'][0]['titulo']), ('cortes.json', 'Refinado'))

    def test_aprovar_da_lista_nao_marca_como_montado(self):
        P['decidir'](self.e.ep, 'IG01', 'aprovado', '', lista=True)
        self.assertIn('LISTA APROVADA', self.e.le('work/ESTADO.md'))
        c = P['resumo'](self.e.ep, True)['cortes'][0]
        self.assertFalse(c['montado'] or c['aprovado'] or c['reprovado'])
        self.assertEqual(c['proxima'], 'Montado no Premiere')
        self.assertIn('IG01 aprovado NA LISTA', self.e.le('work/DIARIO.md'))

    def test_tirar_da_lista_guarda_motivo(self):
        P['decidir'](self.e.ep, 'IG01', 'reprovado', 'trocar pela reserva R2', lista=True)
        self.assertIn('FORA DA LISTA', self.e.le('work/ESTADO.md'))
        self.assertTrue(P['resumo'](self.e.ep, True)['cortes'][0]['reprovado'])
        self.assertIn('trocar pela reserva R2', self.e.le('work/RECADOS.md'))


class FaixaDoVideo(unittest.TestCase):
    """O player pula de trecho em trecho: o servidor entrega pedacos do video (cabecalho Range)."""
    def test_faixas(self):
        f = P['faixa']
        self.assertEqual(f(None, 1000), (0, 999))
        self.assertEqual(f('bytes=100-', 1000), (100, 999))
        self.assertEqual(f('bytes=100-199', 1000), (100, 199))
        self.assertEqual(f('bytes=-200', 1000), (800, 999))
        self.assertEqual(f('bytes=900-5000', 1000), (900, 999))
        self.assertIsNone(f('bytes=2000-', 1000))


class TranscricaoDoEpisodio(unittest.TestCase):
    """A transcricao nao escreve %: o progresso vem da ultima palavra do ep_words.json / duracao do video."""
    def setUp(self):
        self.e = Episodio()
        P['DURS'][os.path.join(self.e.ep, 'video.mp4')] = 600.0

    def tearDown(self):
        self.e.apaga()

    def test_progresso_pela_ultima_palavra(self):
        self.e.escreve('work/ep_words.json', '[\n{"start":1000,"end":1200,"w":"a"},\n{"start":150000,"end":150400,"w":"b"},\n')
        p, det = P['prog_transcricao'](self.e.ep)
        self.assertAlmostEqual(p, 0.25)
        self.assertEqual(det, '2 de 10 min')

    def test_sem_palavras_ainda(self):
        self.assertEqual(P['prog_transcricao'](self.e.ep), (None, 'preparando o audio'))

    def test_tarefa_do_painel_usa_esse_progresso(self):
        self.e.escreve('work/ep_words.json', '{"start":300000,"end":300400,"w":"b"}\n')
        tars = [{'id': 'x', 'nome': 'Transcrever o episodio', 'status': 'rodando', 'prog': None, 'eta': None, 'ult': '$ python transcrever_ep.py'}]
        t = P['trabalhos'](self.e.ep, tars)
        self.assertEqual(len(t), 1, 'nao duplica a transcricao')
        self.assertAlmostEqual(t[0]['prog'], 0.5)
        self.assertEqual(t[0]['det'], '5 de 10 min')


class Roadmap(unittest.TestCase):
    def test_le_fases_e_itens(self):
        txt = '# R\n## Fase 0 — Base · meta x\n- [x] Um (~1 h)\n- [ ] Dois (~30 min)\n## Fase 1 — Ponte\n- [ ] Tres\n'
        r = P['roadmap'](txt)
        self.assertEqual(len(r['fases']), 2)
        f0 = r['fases'][0]
        self.assertEqual(f0['titulo'], 'Fase 0 — Base')
        self.assertEqual((f0['feitos'], f0['total']), (1, 2))
        self.assertEqual(f0['itens'][1], {'txt': 'Dois', 'feito': False, 'tempo': '30 min'})
        self.assertEqual(r['proximo'], {'fase': 'Fase 0 — Base', 'txt': 'Dois', 'tempo': '30 min'})


if __name__ == '__main__':
    unittest.main()
