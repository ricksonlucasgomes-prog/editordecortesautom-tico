"""Botoes "Continuar no Claude Code" / "Continuar no Codex Desktop" (scripts/chat.py): o pedido sai do estado real do
episodio e o link leva a pasta certa, mesmo com espaco e acento."""
import json, os, shutil, sys, tempfile, time, unittest, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import KIT
sys.path.insert(0, os.path.join(KIT, 'scripts'))
import chat

ESTADO = """# ESTADO
## ETAPA ATUAL
Montagem.

## PROXIMO PASSO
Usuario assiste o IG03
e aprova.

## CORTES
| IG03 | ok |
"""


class Pedido(unittest.TestCase):
    def setUp(self):
        self.ep = os.path.join(tempfile.mkdtemp(), 'Episódio com espaço e ação')
        self.work = os.path.join(self.ep, 'work')
        os.makedirs(os.path.join(self.work, 'tarefas'))
        with open(os.path.join(self.work, 'ESTADO.md'), 'w', encoding='utf-8') as f:
            f.write(ESTADO)

    def grava(self, nome, d):
        with open(os.path.join(self.work, 'tarefas', nome), 'w', encoding='utf-8') as f:
            json.dump(d, f)

    def tearDown(self):
        shutil.rmtree(os.path.dirname(self.ep), ignore_errors=True)

    def test_proximo_passo_e_nada_rodando(self):
        t = chat.pedido(self.ep)
        self.assertIn('PROXIMO PASSO do work\\ESTADO.md: Usuario assiste o IG03 e aprova.', t)
        self.assertIn('RODANDO AGORA NESTE EPISODIO: nada.', t)
        self.assertIn(self.ep, t)
        self.assertNotIn('COMO APLICAR', t)          # sem pedido: so o proximo passo

    def test_corte_e_revisao_trazem_o_roteiro_de_ajuste(self):
        t = chat.pedido(self.ep, 'IG03', 'tira a risada no fim')
        self.assertIn('PEDIDO DO USUARIO para o IG03: "tira a risada no fim"', t)
        self.assertIn('versao.py nova IGxx', t)
        self.assertIn('montar_ponte.py', t)

    def test_corte_sem_revisao_manda_perguntar(self):
        self.assertIn('pergunte o que mudar', chat.pedido(self.ep, 'IG05'))

    def test_tarefa_explicita_substitui_as_instrucoes_padrao(self):
        tarefa = 'Selecione os cortes do episódio e grave a proposta.'
        for corte, revisao in [('', ''), ('IG03', 'revise o fim'), ('IG03', '')]:
            with self.subTest(corte=corte, revisao=revisao):
                t = chat.pedido(self.ep, corte, revisao, agente='codex', tarefa=tarefa)
                self.assertIn(tarefa, t)
                self.assertIn('PROXIMO PASSO do work\\ESTADO.md:', t)
                self.assertNotIn('Faca so o PROXIMO PASSO', t)
                self.assertNotIn('COMO APLICAR UM AJUSTE', t)
                self.assertNotIn('pergunte o que mudar', t)

    def test_tarefa_rodando_aparece(self):
        self.grava('a.json', {'nome': 'transcrever', 'status': 'rodando', 'inicio': time.time()})
        self.grava('b.json', {'nome': 'velha', 'status': 'ok', 'inicio': time.time()})
        t = chat.pedido(self.ep)
        self.assertIn('transcrever (desde', t)
        self.assertNotIn('velha', t)

    def test_pedido_nunca_passa_do_limite(self):
        self.assertLessEqual(len(chat.pedido(self.ep, 'IG01', 'x' * 20000)), chat.MAX)

    def test_link_do_codex_e_do_claude_com_acento_e_espaco(self):
        for agente, chave_pasta, chave_texto in (('codex', 'path', 'prompt'), ('claude', 'folder', 'q')):
            lk = chat.abrir(agente, self.ep, 'Olá IG03 v2 "tira a risada"', simular=True)
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(lk).query)
            self.assertTrue(lk.startswith(agente + '://'), lk)
            self.assertEqual(q[chave_pasta][0], self.ep)
            self.assertEqual(q[chave_texto][0], 'Olá IG03 v2 "tira a risada"')
        self.assertFalse(os.path.exists(os.path.join(self.work, 'DIARIO.md')))   # simular nao escreve nada

    def test_registrar_no_diario(self):
        chat.registrar(self.ep, 'codex', chat.pedido(self.ep, 'IG03', 'sobe o x'))
        linha = chat._ler(os.path.join(self.work, 'DIARIO.md'))
        self.assertIn('Abriu o Codex Desktop com o pedido: sobe o x', linha)

    def test_registrar_tarefa_do_programa_no_diario(self):
        chat.registrar(self.ep, 'codex', chat.pedido(self.ep, tarefa='Escolha os cortes.'))
        linha = chat._ler(os.path.join(self.work, 'DIARIO.md'))
        self.assertIn('Abriu o Codex Desktop para executar a tarefa do programa', linha)


if __name__ == '__main__':
    unittest.main()
