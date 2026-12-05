"""Lançador do Preparar Cortes.exe: acha o kit e o Python e abre a janela do kit."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from base import KIT

sys.path.insert(0, os.path.join(KIT, 'scripts'))
import lancador_preparar as lancador


def kit_falso(pasta):
    (pasta / 'scripts').mkdir(parents=True)
    (pasta / 'scripts' / 'janela_preparar.py').write_text('', encoding='utf-8')
    return pasta


class AcharKit(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='kit_lancador_'))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_variavel_de_ambiente_vale_primeiro(self):
        kit = kit_falso(self.tmp / 'Kit ação')
        outro = kit_falso(self.tmp / 'Outro')
        self.assertEqual(lancador.achar_kit(outro / 'Preparar Cortes.exe', {'KIT_CORTES': str(kit)}), kit)

    def test_exe_dentro_do_kit_ou_de_uma_subpasta(self):
        kit = kit_falso(self.tmp / 'Kit Cortes')
        self.assertEqual(lancador.achar_kit(kit / 'Preparar Cortes.exe', {}), kit)
        self.assertEqual(lancador.achar_kit(kit / 'dist' / 'Preparar Cortes.exe', {}), kit)

    def test_exe_fora_usa_a_pasta_gravada_no_empacotamento(self):
        kit = kit_falso(self.tmp / 'Kit Cortes')
        fora = self.tmp / 'Área de trabalho' / 'Preparar Cortes.exe'
        self.assertEqual(lancador.achar_kit(fora, {}, gravado=str(kit)), kit)

    def test_sem_kit_volta_none(self):
        fora = self.tmp / 'Área de trabalho' / 'Preparar Cortes.exe'
        with patch.object(lancador, 'KIT_PADRAO', str(self.tmp / 'nao existe')):
            self.assertIsNone(lancador.achar_kit(fora, {}, gravado=str(self.tmp / 'sumiu')))


class AcharPython(unittest.TestCase):
    def test_prefere_a_variavel_e_depois_o_python_do_kit(self):
        self.assertEqual(lancador.achar_python({'KIT_PYTHONW': sys.executable}), Path(sys.executable))
        local = tempfile.mkdtemp(prefix='kit_lancador_')
        self.addCleanup(shutil.rmtree, local, True)
        pyw = Path(local, 'Programs', 'Python', 'Python312', 'pythonw.exe')
        pyw.parent.mkdir(parents=True)
        pyw.write_bytes(b'')
        self.assertEqual(lancador.achar_python({'LOCALAPPDATA': local}), pyw)

    def test_sem_python_volta_none(self):
        with patch.object(lancador.shutil, 'which', return_value=None):
            self.assertIsNone(lancador.achar_python({'LOCALAPPDATA': tempfile.gettempdir() + r'\nao existe'}))


class Simular(unittest.TestCase):
    def test_pasta_com_acento_e_espaco_chega_inteira_na_janela(self):
        tmp = Path(tempfile.mkdtemp(prefix='kit_lancador_'))
        self.addCleanup(shutil.rmtree, tmp, True)
        episodio = tmp / 'Podcast ação' / '#141 Episódio'
        episodio.mkdir(parents=True)
        r = subprocess.run([sys.executable, os.path.join(KIT, 'scripts', 'lancador_preparar.py'), '--simular', str(episodio)],
                           cwd=tmp, capture_output=True, text=True, encoding='utf-8', timeout=30,
                           env=dict(os.environ, KIT_CORTES=KIT, KIT_PYTHONW=sys.executable, PYTHONIOENCODING='utf-8'))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        linhas = r.stdout.splitlines()
        self.assertEqual(linhas[0], 'kit=' + KIT)
        self.assertEqual(linhas[1:], [sys.executable, str(Path(KIT, 'scripts', 'janela_preparar.py')), str(episodio)])

    @unittest.skipUnless(os.name == 'nt', 'estado da janela no Windows')
    def test_janela_abre_no_tamanho_normal(self):
        # Aberta pelo .exe sem isso, a janela nascia minimizada e não terminava de se desenhar (2026-12-05).
        with patch.object(lancador.subprocess, 'Popen') as popen:
            self.assertEqual(lancador.main([]), 0)
        info = popen.call_args.kwargs['startupinfo']
        self.assertTrue(info.dwFlags & subprocess.STARTF_USESHOWWINDOW)
        self.assertEqual(info.wShowWindow, 1)  # SW_SHOWNORMAL

    def test_sem_kit_avisa_e_sai_com_erro(self):
        tmp = tempfile.mkdtemp(prefix='kit_lancador_')
        self.addCleanup(shutil.rmtree, tmp, True)
        with patch.object(lancador, 'achar_kit', return_value=None), patch.object(lancador, 'avisar') as avisar:
            self.assertEqual(lancador.main([]), 1)
        self.assertIn('pasta do Kit Cortes', avisar.call_args.args[0])


class Empacotar(unittest.TestCase):
    def test_caminhos_absolutos_e_exe_na_raiz_do_kit(self):
        import empacotar_preparar as empacotar
        obra = Path(tempfile.gettempdir(), 'obra ação')
        cmd = empacotar.comando(Path(KIT), obra)
        self.assertEqual(cmd[cmd.index('--name') + 1], 'Preparar Cortes')
        self.assertEqual(cmd[cmd.index('--distpath') + 1], KIT)
        self.assertEqual(cmd[cmd.index('--add-data') + 1], f'{obra / "kit_gravado.txt"};.')
        for opcao in ('--icon', '--workpath', '--specpath'):
            self.assertTrue(Path(cmd[cmd.index(opcao) + 1]).is_absolute(), opcao)
        self.assertEqual(cmd[-1], str(Path(KIT, 'scripts', 'lancador_preparar.py')))
        self.assertIn('--noconsole', cmd)


if __name__ == '__main__':
    unittest.main()
