import glob, json, os, subprocess, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import Episodio, KIT, PY

NOWIN = 0x08000000


class Tarefa(unittest.TestCase):
    def setUp(self):
        self.e = Episodio()

    def tearDown(self):
        self.e.apaga()

    def roda(self, codigo):
        return subprocess.run([PY, os.path.join(KIT, 'scripts', 'tarefa.py'), '--ep', self.e.ep, '--nome', 'Teste X',
                               '--diario', '--', 'python', '-c', codigo], capture_output=True, creationflags=NOWIN)

    def registro(self):
        js = glob.glob(os.path.join(self.e.work, 'tarefas', '*.json'))
        self.assertEqual(len(js), 1)
        with open(js[0], encoding='utf-8') as f:
            return json.load(f)

    def test_ok_grava_registro_log_e_diario(self):
        r = self.roda('import os; print("pasta", os.getcwd()); print("5 de 10 (50%)")')
        self.assertEqual(r.returncode, 0)
        t = self.registro()
        self.assertEqual((t['status'], t['codigo'], t['nome']), ('ok', 0, 'Teste X'))
        log = open(t['log'], encoding='utf-8').read()
        self.assertIn('50%', log)
        self.assertIn(os.path.normcase(self.e.work), os.path.normcase(log), 'roda de dentro de work')
        self.assertIn('(Painel) — Teste X: terminou OK', self.e.le('work/DIARIO.md'))

    def test_erro_vira_status_erro(self):
        r = self.roda('import sys; sys.exit(3)')
        self.assertEqual(r.returncode, 3)
        t = self.registro()
        self.assertEqual((t['status'], t['codigo']), ('erro', 3))
        self.assertIn('deu ERRO (codigo 3)', self.e.le('work/DIARIO.md'))


class Lancador(unittest.TestCase):
    """editar_cortes.ps1 em modo -Simular: monta o pedido sem abrir a IA e sem mexer na trava."""
    def setUp(self):
        self.e = Episodio()

    def tearDown(self):
        self.e.apaga()

    def simula(self, *extra):
        env = dict(os.environ, KIT_TESTE='1')
        r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(KIT, 'editar_cortes.ps1'),
                            '-Ep', self.e.ep, '-Direto', '-Simular', *extra], capture_output=True, env=env, creationflags=NOWIN, timeout=90)
        return r.stdout.decode('utf-8', 'ignore') + r.stderr.decode('utf-8', 'ignore')

    def test_pedido_tem_tarefa_corte_recado_e_recados_guardados(self):
        self.e.escreve('work/RECADOS.md', '# R\n- [ ] 2026 — trocar o gancho\n- [x] 2026 — ja feito\n')
        trava = self.e.escreve('work/.em_edicao.json', '{"agente":"claude","pid":4}')
        out = self.simula('-Tarefa', '4', '-Corte', 'ig02', '-Recado', 'capriche')
        self.assertIn('[ENSAIO]', out)
        self.assertIn('PASSO 3 do manual para o IG02', out)
        self.assertIn('RECADO DO USUARIO para esta sessao (vale mais que o ESTADO se houver conflito): capriche', out)
        self.assertIn('trocar o gancho', out)
        self.assertNotIn('ja feito', out)
        self.assertTrue(os.path.exists(trava), 'ensaio nao apaga a trava')

    def test_continuar_e_padrao(self):
        self.assertIn('CONTINUAR DE ONDE PAROU', self.simula('-Tarefa', '1'))

    def test_prepara_arquivos_de_passagem(self):
        self.simula('-Tarefa', '1')
        for f in ('CLAUDE.md', 'AGENTS.md', 'CONTINUAR EDICAO - Claude.bat', 'CONTINUAR EDICAO - Codex.bat'):
            self.assertTrue(os.path.exists(os.path.join(self.e.ep, f)), f)


if __name__ == '__main__':
    unittest.main()
