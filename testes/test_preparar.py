"""Etapas do Preparar Cortes em um episódio temporário, sem Premiere."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from base import KIT, Episodio

sys.path.insert(0, os.path.join(KIT, 'scripts'))
import preparar
import ponte
import versao


class PastaDoEpisodio(unittest.TestCase):
    """Sondagem 2026-12-05: o vídeo arrastado era recusado; work, disco e kit eram aceitos e ganhavam outra pasta work."""
    def setUp(self):
        self.ep = Episodio()
        self.addCleanup(self.ep.apaga)
        self.pasta = Path(self.ep.ep)

    def test_video_projeto_ou_pasta_work_levam_a_pasta_do_episodio(self):
        for nome in ('Episódio 141.MP4', 'Episódio.prproj'):
            (self.pasta / nome).write_bytes(b'')
            self.assertEqual(preparar.pasta_do_episodio(self.pasta / nome), (self.pasta, ''), nome)
        self.assertEqual(preparar.pasta_do_episodio(self.ep.work), (self.pasta, ''))
        self.assertEqual(preparar.pasta_do_episodio(self.pasta), (self.pasta, ''))

    def test_recusa_disco_kit_arquivo_comum_e_pasta_ausente(self):
        (self.pasta / 'notas.txt').write_text('', encoding='utf-8')
        for caminho, trecho in [('D:\\', 'disco inteiro'), (KIT, 'pasta do Kit Cortes'),
                                (self.pasta / 'notas.txt', 'pasta do episódio'), (self.pasta / 'sumiu', 'pasta do episódio')]:
            pasta, aviso = preparar.pasta_do_episodio(caminho)
            self.assertIsNone(pasta, caminho)
            self.assertIn(trecho, aviso)

    def test_linha_de_comando_nao_cria_work_no_disco_nem_no_kit(self):
        if not os.path.exists(os.path.join(KIT, 'work')):  # se a proteção quebrar, não deixa sujeira no kit
            self.addCleanup(lambda: shutil.rmtree(os.path.join(KIT, 'work'), ignore_errors=True))
        with contextlib.redirect_stdout(io.StringIO()) as saida:
            self.assertEqual(preparar.preparar(KIT, {}), 1)
        self.assertIn('pasta do Kit Cortes', saida.getvalue())
        self.assertFalse(os.path.exists(os.path.join(KIT, 'work')))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(preparar.preparar(self.ep.work, {'sem_premiere': True}), 3)
        self.assertFalse(os.path.exists(os.path.join(self.ep.work, 'work')))


class ListaDaIA(unittest.TestCase):
    """Sondagem 2026-12-05: lista quebrada ficava em 'Aguardando seleção' para sempre e lista errada ia para aprovação."""
    def setUp(self):
        self.ep = Episodio()
        self.addCleanup(self.ep.apaga)
        self.work = Path(self.ep.work)
        (self.work / 'ep_words_ok.json').write_text('[]', encoding='utf-8')

    def rodar(self, conteudo):
        texto = conteudo if isinstance(conteudo, str) else json.dumps(conteudo)
        (self.work / 'cortes_bruto.json').write_text(texto, encoding='utf-8')
        def reconhecer(and_, *a):
            and_.d['duracao'] = 100.0
            return {}
        with patch.object(preparar, 'e_reconhecer', side_effect=reconhecer), contextlib.redirect_stdout(io.StringIO()):
            cod = preparar.preparar(self.ep.ep, {'sem_premiere': True})
        return cod, json.loads((self.work / 'preparar.json').read_text(encoding='utf-8'))

    def test_lista_com_problema_volta_para_a_ia_dizendo_o_que_corrigir(self):
        casos = [('[["IG01", "A", [[10, 40]]],]', 'não abre (linha 1'),
                 ([], 'está vazia'),
                 ([['IG01', 'A', [[10, 40]]], ['IG01', 'B', [[50, 90]]]], 'IG01 aparece 2 vezes'),
                 ([['IG01', 'A', [[40, 10]]]], 'IG01: trecho 40-10 termina antes de começar'),
                 ([['IG01', 'A', [[-5, 30]]]], 'IG01: trecho -5-30 começa antes do 0'),
                 ([['IG01', 'A', [[90, 160]]]], 'IG01: trecho 90-160 passa do fim do episódio (100 s)'),
                 ([['IG01', 'A', [['10', '40']]]], 'IG01: os tempos precisam ser números'),
                 ([['corte1', 'A', [[10, 40]]]], 'corte1: o nome precisa ser IG01, IG02...'),
                 ([['IG01', [[10, 40]]]], 'item 1: use ["IG01", "Título", [[início, fim], ...]]')]
        for conteudo, trecho in casos:
            with self.subTest(trecho=trecho):
                cod, d = self.rodar(conteudo)
                self.assertEqual((cod, d['status']), (3, 'aguardando_ia'))
                self.assertIn('A lista de cortes gravada pela IA tem problema', d['mensagem'])
                self.assertIn(trecho, d['mensagem'])
                self.assertIsNone(preparar.bruto(self.ep.work))

    def test_chamada_repetida_no_comeco_e_valida(self):
        # Método Opus Clip (aprovado): a frase-gancho entra no começo e de novo no lugar dela.
        cod, d = self.rodar([['IG01', 'Gancho', [[52, 56], [40, 70]]], ['IG02', 'Outro', [[80.5, 99.9]]]])
        self.assertEqual((cod, d['status']), (3, 'aguardando_aprovacao'))


class Preparar(unittest.TestCase):
    def setUp(self):
        self.ep = Episodio()
        self.addCleanup(self.ep.apaga)
        self.work = Path(self.ep.work)
        self.bruto = [['IG01', 'Primeiro', [[1, 2]]], ['IG02', 'Segundo', [[3, 4]]], ['IG03', 'Terceiro', [[5, 6]]]]

    def gravar(self, nome, dados):
        (self.work / nome).write_text(json.dumps(dados, ensure_ascii=False), encoding='utf-8')

    def ler(self, nome):
        return json.loads((self.work / nome).read_text(encoding='utf-8'))

    def rodar(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return preparar.preparar(self.ep.ep, {})

    def test_lista_decisoes_combina_estado_e_lista_dando_prioridade_a_lista(self):
        (self.work / 'ESTADO.md').write_text('| IG01 | LISTA APROVADA |\n| IG02 | FORA DA LISTA |', encoding='utf-8-sig')
        self.gravar('lista.json', {'IG02': {'decisao': 'aprovado'}, 'IG03': 'fora'})
        self.assertEqual(preparar.lista_decisoes(self.ep.work), {'IG01': 'aprovado', 'IG02': 'aprovado', 'IG03': 'fora'})

    def test_aprovados_conta_corte_em_producao_e_respeita_os_excluidos(self):
        self.gravar('lista.json', {'IG03': 'fora'})
        self.gravar('versoes.json', {'IG01': {'etapas': {'plano': {}}}, 'IG03': {'etapas': {'montado': {}}}})
        anterior = os.getcwd()
        os.chdir(self.work)
        try:
            self.assertEqual(preparar.aprovados(self.ep.work, self.bruto), (['IG01'], ['IG02']))
        finally:
            os.chdir(anterior)

    def test_refina_so_substitui_a_proposta_que_mudou(self):
        proposta = self.bruto[:2]
        ajustado = ['IG01', 'Primeiro', [[1.12, 1.90]]]
        alterado = ['IG02', 'Segundo', [[3, 4.5]]]
        refinado = ['IG02', 'Segundo', [[3.1, 4.45]]]
        andamento = preparar.Andamento(self.ep.work)
        andamento.d['bruto'] = {n: versao.marca(t) for n, _, t in proposta}
        self.gravar('cortes_bruto.json', [proposta[0], alterado])
        self.gravar('cortes.json', [ajustado, proposta[1]])
        os.utime(self.work / 'cortes_bruto.json', (1000, 1000))

        def refina_falso(and_, cmd, nome):
            self.assertEqual(self.ler('cortes.json'), [ajustado, proposta[1]])
            Path(cmd[cmd.index('--saida') + 1]).write_text(json.dumps([proposta[0], refinado]), encoding='utf-8')
            return 0, ''

        with patch.object(preparar, 'rodar', side_effect=refina_falso) as refina, contextlib.redirect_stdout(io.StringIO()):
            preparar.e_refina(andamento, self.ep.ep, self.ep.work, {}, [proposta[0], alterado])
            preparar.e_refina(andamento, self.ep.ep, self.ep.work, {}, [proposta[0], alterado])
        self.assertEqual(self.ler('cortes.json'), [ajustado, refinado])
        refina.assert_called_once()

    def test_secao_estado_cria_e_troca_sem_perder_bom_crlf_nem_outras_secoes(self):
        p = self.work / 'ESTADO.md'
        p.unlink()
        preparar.secao_estado(self.ep.work, 'Programa', 'começou')
        self.assertIn(b'## Programa\n', p.read_bytes())

        antes = '# Estado\r\n\r\n## Programa anterior\r\nHistórico\r\n\r\n'
        depois = '## PROXIMO PASSO\r\nAguardar\r\n'
        p.write_bytes((antes + depois).encode('utf-8-sig'))
        preparar.secao_estado(self.ep.work, 'Programa', 'primeiro')
        preparar.secao_estado(self.ep.work, 'Programa', 'segundo\naguardando')
        self.assertEqual(p.read_bytes(), (antes + '## Programa\r\nsegundo\r\naguardando\r\n\r\n' + depois).encode('utf-8-sig'))

    def test_vivo_distingue_processo_atual_e_encerrado(self):
        with subprocess.Popen([sys.executable, '-c', 'pass']) as encerrado:
            encerrado.wait(timeout=10)
            self.assertFalse(preparar.vivo(encerrado.pid))
        self.assertTrue(preparar.vivo(os.getpid()))
        self.assertFalse(preparar.vivo(None))

    def test_pergunta_quando_o_video_precisa_de_uma_escolha(self):
        duvida = {'chave': 'source', 'pergunta': 'Qual é o vídeo?', 'opcoes': [{'valor': 'vídeo.mp4'}]}
        with patch.object(preparar.midia, 'detectar', return_value={'duvidas': [duvida], 'faltando': []}):
            self.assertEqual(self.rodar(), 3)
        d = self.ler('preparar.json')
        self.assertEqual((d['etapa'], d['status'], d['perguntas']), ('reconhecer', 'pergunta', [duvida]))

    def test_espera_a_selecao_e_depois_a_aprovacao(self):
        self.gravar('ep_words_ok.json', [])
        with patch.object(preparar, 'e_reconhecer', return_value={}), patch.object(preparar, 'e_premiere') as premiere:
            self.assertEqual(self.rodar(), 3)
            self.assertEqual(self.ler('preparar.json')['status'], 'aguardando_ia')
            self.gravar('cortes_bruto.json', self.bruto)
            self.assertEqual(self.rodar(), 3)
            self.assertEqual(self.ler('preparar.json')['status'], 'aguardando_aprovacao')
        premiere.assert_not_called()

    def test_trava_recusa_segunda_execucao_e_libera_depois(self):
        preparar_py = Path(KIT) / 'scripts' / 'preparar.py'
        with preparar.travar(self.ep.work) as livre:
            self.assertTrue(livre)
            p = subprocess.run([sys.executable, str(preparar_py), self.ep.ep], capture_output=True, text=True,
                               encoding='utf-8', timeout=10)
            self.assertEqual(p.returncode, 4, p.stdout + p.stderr)
            self.assertIn('Ja estou preparando este episodio', p.stdout)
        with preparar.travar(self.ep.work) as livre:
            self.assertTrue(livre)

    def test_montagem_de_teste_nao_gera_aviso_no_projeto_oficial(self):
        oficial = Path(self.ep.ep) / 'Oficial.prproj'
        E = {'epDir': self.ep.ep, 'prproj': oficial.name}
        marca = versao.marca(self.bruto[0][2])
        (self.work / 'conferencia').mkdir()
        rel = f'conferencia/IG01_montagem_{marca}.json'
        rec = {'id': 'seq-1', 'projeto': str(oficial), 'lido': {'video': []}}
        self.gravar(rel, rec)
        self.assertEqual(preparar.montagem_lida(self.ep.work, 'IG01', marca, str(oficial)), rec)
        self.gravar(rel, dict(rec, projeto=str(self.work / 'Copia.prproj')))
        self.gravar('versoes.json', {'IG01': {'etapas': {'montado': {'marca': marca}}}})
        andamento = preparar.Andamento(self.ep.work)
        andamento.d['cortes']['IG01'] = {'aviso': 'aviso antigo da cópia'}
        anterior = os.getcwd()
        os.chdir(self.work)
        try:
            with patch.object(ponte, 'chamar') as chamar, contextlib.redirect_stdout(io.StringIO()):
                preparar.e_montar(andamento, self.ep.ep, self.ep.work, {}, ['IG01'], E)
            chamar.assert_not_called()
            self.assertNotIn('aviso', andamento.d['cortes']['IG01'])
        finally:
            os.chdir(anterior)


if __name__ == '__main__':
    unittest.main()
