"""Fluxos da janela com um episódio temporário e sem abrir chats ou projetos Adobe."""

import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import tkinter as tk
import unittest
from unittest.mock import patch

from base import Episodio, KIT

sys.path.insert(0, os.path.join(KIT, 'scripts'))
import janela_preparar as janela
import preparar
import versao


class Pedido(unittest.TestCase):
    def test_estimativa_desconta_o_tempo_passado_e_some_na_pausa(self):
        d = {'status': 'rodando', 'atualizado': 60, 'eta_s': 180}
        self.assertIn('2 min restantes', janela.tempo_estimado(d, agora=150))
        self.assertEqual(janela.tempo_estimado(d, agora=240), 'Estimativa ultrapassada')
        self.assertEqual(janela.tempo_estimado(dict(d, status='aguardando_ia'), agora=150), '')

    def test_pedido_envia_tarefa_certa_e_respeita_o_modo_simulado(self):
        ep = Episodio()
        self.addCleanup(ep.apaga)
        for agente, chave in [('claude', 'folder'), ('codex', 'path')]:
            with self.subTest(agente=agente):
                cmd = janela.pedido_chat(agente, ep.ep, 'aguardando_ia', ())
                r = subprocess.run([*cmd, '--simular'], capture_output=True, text=True, encoding='utf-8', timeout=30)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn('TAREFA DO PROGRAMA: SELECAO DOS CORTES', r.stdout)
                self.assertIn(f'{chave}=', r.stdout)
                self.assertNotIn('Faca so o PROXIMO PASSO', r.stdout)
        self.assertEqual(janela.pedido_chat('codex', ep.ep, 'pronto', ('IG02',))[-2:], ['--corte', 'IG02'])
        self.assertNotIn('Abriu o', ep.le('work/DIARIO.md'))


class Interface(unittest.TestCase):
    def setUp(self):
        try:
            self.raiz = tk.Tk()
        except tk.TclError as e:
            self.skipTest(f'Tk sem sessão gráfica: {e}')
        self.ep = Episodio()
        self.addCleanup(self.ep.apaga)
        self.app = janela.Janela(self.raiz)
        self.addCleanup(self.app.fechar)
        self.raiz.withdraw()
        self.work = Path(self.ep.work)

    def gravar(self, nome, conteudo):
        self.ep.escreve('work/' + nome, json.dumps(conteudo, ensure_ascii=False))

    def esperar_processo(self):
        prazo = time.monotonic() + 15
        while self.app.processo:
            self.raiz.update()
            if time.monotonic() >= prazo:
                self.fail('O processo da janela não terminou')
            time.sleep(0.04)

    def test_escolhe_pasta_e_abre_preparo_real_que_aguarda_arquivos(self):
        with patch.object(janela.filedialog, 'askdirectory', return_value=self.ep.ep):
            self.app.escolher_btn.invoke()
        self.assertEqual(self.app.episodio, Path(self.ep.ep))
        self.app.preparar_btn.invoke()
        self.assertIsNotNone(self.app.processo)
        self.assertTrue(self.app.preparar_btn.instate(['disabled']))
        self.esperar_processo()
        self.assertEqual(self.app.dados['status'], 'pergunta')
        self.assertIn('video do episodio', self.app.detalhe['text'])

    def test_aprova_retira_e_mostra_propostas_e_decisoes_do_chat(self):
        self.app.selecionar(self.ep.ep)
        self.gravar('preparar.json', {'status': 'aguardando_ia'})
        self.gravar('cortes_bruto.json', [['IG01', 'Ação', [[1, 7]]], ['IG02', 'Corte dois', [[5, 18]]]])
        self.gravar('ep.json', {'perfil': 'assego', 'source': 'Episódio.mp4', 'escolhas': {'audio': 0}})
        self.ep.escreve('work/RECADOS.md', '- [ ] Conferir a abertura\n- [x] Faixa de áudio escolhida\n')
        self.ep.escreve('work/ESTADO.md', '## Cortes\n| IG02 | LISTA APROVADA |\n')
        self.app.refletir()
        self.assertEqual(self.app.estado['text'], 'Proposta recebida')
        self.assertEqual(self.app.tabela.item('IG02', 'values')[-1], 'Liberado para montar')
        self.assertIn('Faixa de áudio: 0', self.app.notas_texto)
        self.assertIn('Concluído · Faixa de áudio escolhida', self.app.notas_texto)
        self.app.tabela.selection_set('IG01')
        self.app.botoes()
        self.app.aprovar_btn.invoke()
        self.assertEqual(self.app.estado['text'], 'Lista decidida')
        self.app.retirar_btn.invoke()
        self.assertEqual(self.app.tabela.item('IG01', 'values')[-1], 'Fora da lista')
        self.app.todos_btn.invoke()
        self.assertEqual(preparar.lista_decisoes(self.work), {'IG01': 'aprovado', 'IG02': 'aprovado'})

    def test_corte_montado_espera_revisao_e_respeita_aprovacao_registrada_no_premiere(self):
        self.gravar('cortes_bruto.json', [['IG01', 'Proposta', [[1, 15]]], ['IG02', 'Segundo', [[3, 4]]]])
        self.gravar('preparar.json', {'status': 'pronto'})
        marca = {'marca': versao.marca([[1, 2]])}
        self.gravar('versoes.json', {'IG01': {'etapas': {'plano': marca, 'montado': marca}}})
        self.gravar('pr_plan.json', {'IG01': [{'in': 1, 'out': 1.8, 'x': 540}]})
        self.gravar('ep.json', {'midia': {'fps': '30/1'}})
        self.ep.escreve('work/ESTADO.md', '## Cortes\n| Corte | Título | Premiere | After |\n'
                        '| IG01 | Primeiro | montado v2 | APROVADO |\n'
                        '| IG02 | Segundo | APROVADO (2026-12-05) | - |\n')
        self.app.selecionar(self.ep.ep)
        self.assertEqual(self.app.tabela.item('IG01', 'values'), ('IG01', 'Primeiro', '0,8 s', 'Aguardando revisão'))
        self.assertEqual(self.app.tabela.item('IG02', 'values')[-1], 'Aprovado')
        self.assertIn('1 aprovado', self.app.contagem['text'])
        self.assertIn('1 para assistir', self.app.contagem['text'])
        self.assertTrue(self.app.todos_btn.instate(['disabled']))

    def test_envia_perfil_e_resposta_escolhida_para_preparar(self):
        self.app.selecionar(self.ep.ep)
        self.gravar('preparar.json', {'status': 'pergunta', 'perguntas': [{'chave': 'audio',
            'pergunta': 'Qual faixa?', 'opcoes': [{'valor': 0, 'texto': 'Primeira'}, {'valor': 1, 'texto': 'Segunda'}]}]})
        self.app.refletir()
        self.app.perfil.set(next(nome for nome, slug in self.app.perfis.items() if slug == 'assego'))
        self.app.respostas[0][1].current(1)
        with patch.object(self.app, 'iniciar') as iniciar:
            self.app.preparar_btn.invoke()
        self.assertEqual(iniciar.call_args.args[1][-4:], ['--perfil', 'assego', '--escolha', 'audio=1'])

    def test_mostra_envio_do_chat_apos_confirmacao_do_processo(self):
        self.app.selecionar(self.ep.ep)
        with patch.object(janela, 'pedido_chat', return_value=[sys.executable, '-c', 'pass']):
            self.app.codex_btn.invoke()
        self.assertEqual(self.app.acao['text'], '')
        self.esperar_processo()
        self.assertIn('O pedido já foi enviado', self.app.acao['text'])

    @unittest.skipUnless(os.name == 'nt', 'mensagem nativa do Explorador do Windows')
    def test_recebe_arrasto_do_windows_com_espacos_e_acentos(self):
        class DropFiles(ctypes.Structure):
            _fields_ = [('pFiles', wintypes.DWORD), ('pt', wintypes.POINT),
                        ('fNC', wintypes.BOOL), ('fWide', wintypes.BOOL)]

        alvo = self.app.soltar.hwnd
        self.assertTrue(alvo)
        dados = bytes(DropFiles(ctypes.sizeof(DropFiles), wintypes.POINT(0, 0), False, True))
        dados += (self.ep.ep + '\0\0').encode('utf-16-le')
        kernel, user = ctypes.WinDLL('kernel32'), ctypes.WinDLL('user32')
        kernel.GlobalAlloc.argtypes = (wintypes.UINT, ctypes.c_size_t)
        kernel.GlobalAlloc.restype = wintypes.HANDLE
        kernel.GlobalLock.argtypes = (wintypes.HANDLE,)
        kernel.GlobalLock.restype = ctypes.c_void_p
        kernel.GlobalUnlock.argtypes = (wintypes.HANDLE,)
        user.SendMessageW.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
        user.SendMessageW.restype = ctypes.c_ssize_t
        h = kernel.GlobalAlloc(0x42, len(dados))  # memória móvel, liberada pelo DragFinish da janela
        self.assertTrue(h)
        p = kernel.GlobalLock(h)
        ctypes.memmove(p, dados, len(dados))
        kernel.GlobalUnlock(h)
        user.SendMessageW(alvo, 0x0233, h, 0)
        self.raiz.update()
        self.assertEqual(self.app.episodio, Path(self.ep.ep))


if __name__ == '__main__':
    unittest.main()
