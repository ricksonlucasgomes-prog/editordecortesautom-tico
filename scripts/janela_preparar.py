"""Janela do Preparar Cortes. O trabalho roda em preparar.py, fora da janela."""

import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import tkinter as tk
from tkinter import filedialog, ttk

import perfil
import preparar
from soltar_pasta import SoltarPasta


BASE = Path(__file__).resolve().parent
FUNDO, PAINEL, LINHA = '#101822', '#182435', '#2c3e53'
TEXTO, SUAVE, VERDE, ALERTA = '#eef4fc', '#acbfd7', '#84ebbc', '#ffc286'
FONTE = 'Segoe UI'
ESTADOS = {
    'rodando': 'Em andamento', 'interrompido': 'Preparo interrompido', 'pergunta': 'Confira os arquivos do episódio',
    'aguardando_ia': 'Aguardando a seleção no chat', 'aguardando_aprovacao': 'Escolha os cortes para montar',
    'ouvir': 'Emendas para conferir', 'pronto': 'Pronto para assistir', 'erro': 'O preparo encontrou um erro',
}
SITUACOES = {'aprovado': 'Aprovado', 'reprovado': 'Reprovado', 'revisao': 'Aguardando revisão',
             'liberado': 'Liberado para montar', 'em_producao': 'Em preparo', 'fora': 'Fora da lista',
             'pendente': 'Pendente'}
PARA_REVISAR = {'revisao', 'aprovado', 'reprovado'}


def comando(nome, *args):
    python = Path(sys.executable)
    if python.name.lower() == 'pythonw.exe':
        python = python.with_name('python.exe')
    return [str(python), str(BASE / nome), *map(str, args)]


def pedido_chat(agente, episodio, estado, selecionados):
    args = [agente, episodio]
    if estado == 'aguardando_ia':
        args += ['--tarefa', preparar.PEDIDO_SELECAO]
    elif estado in ('pronto', 'ouvir') and len(selecionados) == 1:
        args += ['--corte', selecionados[0]]
    return comando('chat.py', *args)


def tempo_estimado(dados, agora=None):
    if dados.get('status') != 'rodando' or not dados.get('eta_s') or not dados.get('atualizado'):
        return ''
    agora = time.time() if agora is None else agora
    fim = dados['atualizado'] + dados['eta_s']
    minutos = math.ceil((fim - agora) / 60)
    if minutos <= 0:
        return 'Estimativa ultrapassada'
    hora = time.strftime('%H:%M', time.localtime(fim))
    return f'Por volta de {hora} · {minutos} min restantes'


def recados_e_escolhas(work):
    config = preparar.ler_json(work / 'ep.json', {}) or {}
    linhas = []
    for texto, chave in [('Vídeo', 'source'), ('Projeto', 'prproj')]:
        if config.get(chave):
            linhas.append(f'{texto}: {config[chave]}')
    audio = (config.get('escolhas') or {}).get('audio')
    if audio is not None:
        linhas.append(f'Faixa de áudio: {audio}')
    try:
        recados = (work / 'RECADOS.md').read_text(encoding='utf-8-sig').splitlines()
    except (OSError, UnicodeError):
        recados = []
    for linha in recados:
        linha = linha.strip()
        if linha.startswith('- [ ] '):
            linhas.append('Em aberto · ' + linha[6:])
        elif linha.lower().startswith('- [x] '):
            linhas.append('Concluído · ' + linha[6:])
    return '\n\n'.join(linhas)


def decisoes_no_premiere(work):
    try:
        texto = (work / 'ESTADO.md').read_text(encoding='utf-8-sig')
    except (OSError, UnicodeError):
        return {}
    tabela = re.search(r'^## Cortes[ \t]*\n(.*?)(?=^## |\Z)', texto, re.I | re.M | re.S)
    decisoes, coluna = {}, None
    for linha in tabela.group(1).splitlines() if tabela else []:
        if not linha.lstrip().startswith('|'):
            continue
        celulas = [c.strip().lower() for c in linha.strip().strip('|').split('|')]
        if celulas[0] == 'corte' and 'premiere' in celulas:
            coluna = celulas.index('premiere')
        elif coluna is not None and coluna < len(celulas) and re.fullmatch(r'ig\d+', celulas[0]):
            decisao = re.match(r'^(aprovado|reprovado)(?=\s*(?:\(|:|[-–—]|$))', celulas[coluna])
            if decisao:
                decisoes[celulas[0].upper()] = decisao.group(1)
    return decisoes


def situacao_corte(corte, revisao):
    decisao = corte['decisao']
    if decisao == 'fora':
        return 'fora'
    if revisao:
        return revisao
    if corte['montado']:
        return 'revisao'
    return 'liberado' if decisao == 'aprovado' else decisao


class Janela:
    def __init__(self, raiz, episodio=None):
        self.raiz = raiz
        self.episodio = None
        self.perfis = {'Automático': '', **{nome: slug for slug, nome in perfil.listar()}}
        self.perfil = tk.StringVar(raiz, 'Automático')
        self.dados, self.lista, self.respostas = {}, [], []
        self.perguntas = None
        self.processo, self.saida, self.tipo = None, None, None
        self.aviso, self.falha, self.inicio = '', '', 0
        self.atualizar_agendado = None
        raiz.title('Preparar Cortes')
        raiz.geometry('980x720')
        raiz.minsize(770, 630)
        raiz.configure(bg=FUNDO)
        raiz.protocol('WM_DELETE_WINDOW', self.fechar)
        self.estilo()
        self.montar()
        raiz.update_idletasks()
        self.soltar = SoltarPasta(raiz, self.pasta_arrastada)
        if not self.soltar.hwnd:
            self.dica.configure(text='Escolha a pasta do episódio')
        if episodio:
            self.selecionar(episodio)
        self.atualizar()

    @property
    def work(self):
        return self.episodio / 'work'

    def estilo(self):
        s = ttk.Style(self.raiz)
        s.theme_use('clam')
        s.configure('TButton', font=(FONTE, 10), padding=(12, 6), background='#26364a',
                    foreground=TEXTO, bordercolor=LINHA, lightcolor=LINHA, darkcolor=LINHA, focusthickness=2)
        s.map('TButton', background=[('disabled', PAINEL), ('active', '#334b65')],
              foreground=[('disabled', '#8297b0')], bordercolor=[('focus', VERDE)])
        s.configure('Primario.TButton', background=VERDE, foreground='#10281f', font=(FONTE, 11, 'bold'))
        s.map('Primario.TButton', background=[('disabled', '#344f4a'), ('active', '#a5f3cc')],
              foreground=[('disabled', '#a6c1b9'), ('active', '#10281f')])
        s.configure('TCombobox', padding=5, fieldbackground='#233449', background='#233449', foreground=TEXTO,
                    arrowcolor=VERDE, bordercolor=LINHA, lightcolor=LINHA, darkcolor=LINHA)
        s.map('TCombobox', fieldbackground=[('readonly', '#233449')], foreground=[('readonly', TEXTO)],
              selectbackground=[('readonly', '#233449')], selectforeground=[('readonly', TEXTO)])
        self.raiz.option_add('*TCombobox*Listbox.background', PAINEL)
        self.raiz.option_add('*TCombobox*Listbox.foreground', TEXTO)
        self.raiz.option_add('*TCombobox*Listbox.selectBackground', '#365a72')
        s.configure('Treeview', background=PAINEL, fieldbackground=PAINEL, foreground=TEXTO, borderwidth=0,
                    rowheight=29, font=(FONTE, 10))
        s.configure('Treeview.Heading', background='#26364a', foreground=TEXTO, relief='flat',
                    font=(FONTE, 9, 'bold'))
        s.map('Treeview', background=[('selected', '#34546e')], foreground=[('selected', TEXTO)])
        s.configure('Vertical.TScrollbar', background='#344961', troughcolor=PAINEL, arrowcolor=SUAVE,
                    bordercolor=LINHA, lightcolor=LINHA, darkcolor=LINHA)
        s.configure('Horizontal.TProgressbar', troughcolor='#25374b', background=VERDE, borderwidth=0,
                    lightcolor=VERDE, darkcolor=VERDE, thickness=7)

    def texto(self, pai, texto='', *, cor=TEXTO, tamanho=10, peso='normal', **kw):
        return tk.Label(pai, text=texto, font=(FONTE, tamanho, peso), fg=cor, bg=pai.cget('bg'),
                        anchor='w', justify='left', **kw)

    def caixa(self, pai, **kw):
        return tk.Frame(pai, bg=PAINEL, highlightbackground=LINHA, highlightthickness=1, **kw)

    def montar(self):
        corpo = tk.Frame(self.raiz, bg=FUNDO, padx=24, pady=16)
        corpo.pack(fill='both', expand=True)
        self.texto(corpo, 'Preparar Cortes', tamanho=23, peso='bold').pack(fill='x', pady=(0, 12))

        origem = self.caixa(corpo, padx=14, pady=10)
        origem.pack(fill='x', pady=(0, 10))
        origem.columnconfigure(0, weight=1)
        self.texto(origem, 'Episódio', peso='bold').grid(row=0, column=0, sticky='w')
        self.texto(origem, 'Perfil do cliente', peso='bold').grid(row=0, column=2, sticky='w', padx=(15, 0))
        self.dica = self.texto(origem, 'Arraste a pasta para a janela ou escolha no Explorador', cor=SUAVE)
        self.dica.grid(row=1, column=0, sticky='ew', padx=(0, 8))
        self.escolher_btn = ttk.Button(origem, text='Escolher pasta…', command=self.escolher)
        self.escolher_btn.grid(row=1, column=1)
        self.perfil_combo = ttk.Combobox(origem, textvariable=self.perfil, state='readonly', width=29,
                                         values=list(self.perfis))
        self.perfil_combo.grid(row=1, column=2, padx=(15, 10))
        self.preparar_btn = ttk.Button(origem, text='Preparar cortes', style='Primario.TButton', command=self.preparar)
        self.preparar_btn.grid(row=1, column=3)
        largura_fixa = sum(w.winfo_reqwidth() for w in (self.escolher_btn, self.perfil_combo, self.preparar_btn)) + 64
        origem.bind('<Configure>', lambda e: self.dica.configure(wraplength=max(120, e.width - largura_fixa)))

        preparo = self.caixa(corpo, padx=14, pady=10)
        preparo.pack(fill='x', pady=(0, 10))
        cab = tk.Frame(preparo, bg=PAINEL)
        cab.pack(fill='x')
        self.estado = self.texto(cab, 'Escolha um episódio', peso='bold', tamanho=12)
        self.estado.pack(side='left')
        self.horario = self.texto(cab, '', cor=SUAVE)
        self.horario.pack(side='right')
        self.progresso = ttk.Progressbar(preparo, maximum=len(preparar.ETAPAS), mode='determinate')
        self.progresso.pack(fill='x', pady=(7, 5))
        self.detalhe = self.texto(preparo, '', cor=SUAVE)
        self.detalhe.pack(fill='x')
        preparo.bind('<Configure>', lambda e: self.detalhe.configure(wraplength=max(100, e.width - 35)))
        self.painel_perguntas = tk.Frame(preparo, bg=PAINEL)
        self.painel_perguntas.pack(fill='x')

        meio = tk.Frame(corpo, bg=FUNDO)
        meio.pack(fill='both', expand=True)
        meio.columnconfigure(0, weight=3, minsize=490)
        meio.columnconfigure(1, weight=1, minsize=220)
        meio.rowconfigure(0, weight=1)
        cortes = self.caixa(meio, padx=12, pady=9)
        cortes.grid(row=0, column=0, sticky='nsew', padx=(0, 10))
        cortes.columnconfigure(0, weight=1)
        cortes.rowconfigure(2, weight=1)
        self.texto(cortes, 'Lista de cortes', peso='bold', tamanho=12).grid(row=0, column=0, sticky='w')
        self.contagem = self.texto(cortes, 'Selecione um episódio para ver a proposta.', cor=SUAVE)
        self.contagem.grid(row=1, column=0, sticky='w', pady=(2, 7))
        tabela = tk.Frame(cortes, bg=PAINEL)
        tabela.grid(row=2, column=0, sticky='nsew')
        tabela.columnconfigure(0, weight=1)
        tabela.rowconfigure(0, weight=1)
        self.tabela = ttk.Treeview(tabela, columns=('id', 'titulo', 'tempo', 'decisao'), show='headings', height=5)
        self.tabela.grid(row=0, column=0, sticky='nsew')
        sc = ttk.Scrollbar(tabela, orient='vertical', command=self.tabela.yview)
        sc.grid(row=0, column=1, sticky='ns')
        self.tabela.configure(yscrollcommand=sc.set)
        for chave, rotulo, largura in [('id', 'Corte', 54), ('titulo', 'Título', 285),
                                       ('tempo', 'Duração', 64), ('decisao', 'Situação', 145)]:
            self.tabela.heading(chave, text=rotulo, anchor='w')
            self.tabela.column(chave, width=largura, minwidth=50, stretch=chave == 'titulo', anchor='w')
        self.tabela.tag_configure('aprovado', foreground=VERDE)
        self.tabela.tag_configure('fora', foreground=SUAVE)
        self.tabela.tag_configure('reprovado', foreground=ALERTA)
        self.tabela.bind('<<TreeviewSelect>>', lambda _e: self.botoes())
        acoes = tk.Frame(cortes, bg=PAINEL)
        acoes.grid(row=3, column=0, sticky='ew', pady=(8, 0))
        self.aprovar_btn = ttk.Button(acoes, text='Liberar para montar', command=lambda: self.decidir('aprovado'))
        self.retirar_btn = ttk.Button(acoes, text='Retirar', command=lambda: self.decidir('fora'))
        self.todos_btn = ttk.Button(acoes, text='Liberar todos para montar', command=lambda: self.decidir('aprovado', todos=True))
        for b in (self.aprovar_btn, self.retirar_btn, self.todos_btn):
            b.pack(side='left', padx=(0, 6))

        notas = self.caixa(meio, padx=12, pady=9)
        notas.grid(row=0, column=1, sticky='nsew')
        self.texto(notas, 'Recados e decisões', peso='bold', tamanho=12).pack(fill='x', pady=(0, 7))
        self.notas = tk.Text(notas, wrap='word', height=5, width=19, font=(FONTE, 10), bg=PAINEL,
                             fg=SUAVE, relief='flat', state='disabled', padx=1, pady=2, selectbackground='#365a72')
        rol = ttk.Scrollbar(notas, orient='vertical', command=self.notas.yview)
        self.notas.configure(yscrollcommand=rol.set)
        rol.pack(side='right', fill='y')
        self.notas.pack(fill='both', expand=True)
        self.notas_texto = ''

        rodape = tk.Frame(corpo, bg=FUNDO)
        rodape.pack(fill='x', pady=(10, 0))
        self.claude_btn = ttk.Button(rodape, text='Continuar no Claude Code', command=lambda: self.abrir_chat('claude'))
        self.codex_btn = ttk.Button(rodape, text='Continuar no Codex Desktop', command=lambda: self.abrir_chat('codex'))
        self.claude_btn.pack(side='left', padx=(0, 8))
        self.codex_btn.pack(side='left')
        self.acao = self.texto(rodape, '', cor=SUAVE, wraplength=305)
        self.acao.pack(side='right', fill='x', padx=(10, 0))

    def escolher(self):
        pasta = filedialog.askdirectory(parent=self.raiz, initialdir=str(self.episodio or Path.home()), mustexist=True)
        if pasta:
            self.selecionar(pasta)

    def pasta_arrastada(self, caminhos):
        if len(caminhos) != 1:
            self.aviso = 'Arraste uma pasta de episódio por vez.'
            self.refletir()
        else:
            self.selecionar(caminhos[0])

    def selecionar(self, caminho):
        if self.processo:
            return
        pasta = Path(caminho).resolve()
        if not pasta.is_dir():
            self.aviso = 'Escolha a pasta que contém o vídeo e o projeto do episódio.'
            self.refletir()
            return
        self.episodio = pasta
        self.aviso = self.falha = ''
        cfg = preparar.ler_json(self.work / 'ep.json', {}) or {}
        self.perfil.set(next((r for r, slug in self.perfis.items() if slug == cfg.get('perfil')), 'Automático'))
        self.perguntas = None
        self.tabela.selection_remove(*self.tabela.selection())
        self.dica.configure(text=str(pasta))
        self.refletir()

    def iniciar(self, tipo, args):
        self.aviso = self.falha = ''
        inicio = time.time()
        saida = tempfile.TemporaryFile()
        try:
            self.processo = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=saida, stderr=subprocess.STDOUT,
                                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
                                             env=dict(os.environ, PYTHONIOENCODING='utf-8'))
        except OSError as exc:
            saida.close()
            self.falha = f'Não consegui iniciar. {exc}'
        else:
            self.saida, self.tipo, self.inicio = saida, tipo, inicio
        self.refletir()

    def preparar(self):
        if not self.episodio or self.ocupado():
            return
        args = []
        slug = self.perfis[self.perfil.get()]
        if slug:
            args += ['--perfil', slug]
        for chave, combo, opcoes in self.respostas:
            if combo.current() >= 0:
                args += ['--escolha', f'{chave}={opcoes[combo.current()]["valor"]}']
        self.iniciar('preparo', comando('preparar.py', self.episodio, *args))

    def abrir_chat(self, agente):
        if self.episodio and not self.ocupado():
            estado = self.dados.get('status')
            if estado == 'aguardando_ia' and self.lista:
                estado = 'aguardando_aprovacao'
            self.iniciar(agente, pedido_chat(agente, self.episodio, estado, self.tabela.selection()))

    def decidir(self, decisao, todos=False):
        cortes = self.cortes_liberaveis(todos)
        if not cortes or self.ocupado():
            return
        try:
            preparar.decidir_lista(self.work, cortes, decisao)
        except (OSError, RuntimeError) as exc:
            self.aviso = str(exc)
        else:
            self.aviso = 'Decisão salva.'
        self.refletir()

    def cortes_liberaveis(self, todos=False):
        selecionados = self.tabela.selection()
        return [c['corte'] for c in self.lista if c['situacao'] not in PARA_REVISAR
                and (todos or c['corte'] in selecionados)]

    def ocupado(self):
        return bool(self.processo or (self.dados.get('status') == 'rodando' and preparar.vivo(self.dados.get('pid'))))

    def botoes(self):
        livre = bool(self.episodio and not self.ocupado())
        pronto_para_chat = livre and (self.work / 'ESTADO.md').is_file()
        for botao, habilitado in ((self.escolher_btn, not self.processo), (self.preparar_btn, livre),
                                  (self.aprovar_btn, livre and self.cortes_liberaveis()),
                                  (self.retirar_btn, livre and self.cortes_liberaveis()),
                                  (self.todos_btn, livre and self.cortes_liberaveis(todos=True)),
                                  (self.claude_btn, pronto_para_chat), (self.codex_btn, pronto_para_chat)):
            botao.state(['!disabled'] if habilitado else ['disabled'])
        self.perfil_combo.state(['!disabled'] if not self.processo else ['disabled'])

    def concluir_processo(self):
        codigo = self.processo.poll()
        if codigo is None:
            return
        self.saida.seek(max(0, self.saida.seek(0, os.SEEK_END) - 6000))
        saida = self.saida.read().decode('utf-8', errors='replace').strip()
        self.saida.close()
        self.saida = self.processo = None
        if self.tipo != 'preparo' and codigo == 0:
            nome = 'Claude Code' if self.tipo == 'claude' else 'Codex Desktop'
            self.aviso = f'{nome} aberto. O pedido já foi enviado.'
        elif self.tipo == 'preparo' and codigo == 4:
            self.aviso = 'O preparo já está em andamento.'
        elif codigo and (self.tipo != 'preparo' or codigo != 3):
            self.falha = saida.splitlines()[-1][:650] if saida else f'O programa terminou com o código {codigo}.'

    def mostrar_perguntas(self, perguntas):
        if perguntas == self.perguntas:
            return
        self.perguntas = perguntas
        self.respostas = []
        for w in self.painel_perguntas.winfo_children():
            w.destroy()
        self.painel_perguntas.columnconfigure(1, weight=1)
        for i, pergunta in enumerate(perguntas):
            opcoes = pergunta['opcoes']
            self.texto(self.painel_perguntas, pergunta['pergunta']).grid(row=i, column=0, sticky='w', pady=2)
            combo = ttk.Combobox(self.painel_perguntas, state='readonly',
                                 values=[o.get('texto', str(o['valor'])) for o in opcoes])
            combo.grid(row=i, column=1, sticky='ew', padx=(8, 0), pady=2)
            self.respostas.append((pergunta['chave'], combo, opcoes))

    def mostrar_lista(self, lista):
        if lista != self.lista:
            selecionados = self.tabela.selection()
            self.tabela.delete(*self.tabela.get_children())
            for corte in lista:
                n, d = corte['corte'], corte['situacao']
                duracao = f"{corte['duracao']:.1f} s".replace('.', ',')
                self.tabela.insert('', 'end', iid=n, values=(n, corte['titulo'], duracao, SITUACOES[d]), tags=(d,))
            self.tabela.selection_set([n for n in selecionados if self.tabela.exists(n)])
            self.lista = lista
        aprovados = sum(c['situacao'] == 'aprovado' for c in lista)
        revisao = sum(c['situacao'] == 'revisao' for c in lista)
        pendentes = sum(c['situacao'] == 'pendente' for c in lista)
        resumo = f'{len(lista)} na lista · {aprovados} aprovado{"s" if aprovados != 1 else ""}'
        if revisao:
            resumo += f' · {revisao} para assistir'
        if pendentes:
            resumo += f' · {pendentes} para decidir'
        self.contagem.configure(text=resumo if lista else 'A proposta do chat vai aparecer aqui.')

    def refletir(self):
        d, lista, recados = {}, [], ''
        if self.episodio:
            d = preparar.ler_json(self.work / 'preparar.json', {}) or {}
            try:
                lista = preparar.resumo_lista(self.work, preparar.bruto(self.work) or [])
            except (ValueError, TypeError, OSError, KeyError):
                pass
            revisoes = decisoes_no_premiere(self.work)
            for corte in lista:
                corte['situacao'] = situacao_corte(corte, revisoes.get(corte['corte']))
            recados = recados_e_escolhas(self.work)
        self.dados = d
        etapa, estado = d.get('etapa'), d.get('status')
        executando = self.processo and self.tipo == 'preparo'
        if executando and d.get('atualizado', 0) < self.inicio:
            d, etapa, estado = {}, None, 'rodando'
        elif estado == 'rodando' and not executando and not preparar.vivo(d.get('pid')):
            estado = 'interrompido'
        titulo = ESTADOS.get(estado, 'Pronto para começar' if self.episodio else 'Escolha um episódio')
        detalhe = d.get('mensagem') or ''
        if estado == 'rodando' and etapa:
            titulo = preparar.NOMES.get(etapa, titulo)
        if estado == 'interrompido':
            detalhe = 'Clique em Preparar cortes para continuar de onde parou.'
        if estado in ('aguardando_ia', 'aguardando_aprovacao') and lista:
            if any(c['decisao'] == 'pendente' for c in lista):
                titulo, detalhe = 'Proposta recebida', 'Libere para montar ou retire os cortes da lista.'
            elif any(c['decisao'] in ('aprovado', 'em_producao') for c in lista):
                titulo, detalhe = 'Lista decidida', 'Clique em Preparar cortes para continuar.'
            else:
                titulo, detalhe = 'Nenhum corte liberado', 'Libere pelo menos um corte para montar.'
        if self.falha and estado != 'erro':
            titulo, detalhe, estado = ESTADOS['erro'], self.falha, 'erro'
        self.estado.configure(text=titulo, fg=ALERTA if estado in ('erro', 'interrompido') else TEXTO)
        self.detalhe.configure(text=detalhe)
        self.horario.configure(text=tempo_estimado(d) if estado == 'rodando' else '')
        self.progresso.configure(value=sum(e.get('status') == 'ok' for e in d.get('etapas', {}).values()))
        self.mostrar_perguntas(d.get('perguntas', []) if estado == 'pergunta' else [])
        self.mostrar_lista(list({c['corte']: c for c in lista}.values()))
        if not self.episodio:
            self.contagem.configure(text='Selecione um episódio para ver a proposta.')
        recados = recados or ('Os recados e as escolhas do episódio aparecem aqui.' if self.episodio else 'Escolha um episódio.')
        if recados != self.notas_texto:
            self.notas.configure(state='normal')
            self.notas.delete('1.0', 'end')
            self.notas.insert('1.0', recados)
            self.notas.configure(state='disabled')
            self.notas_texto = recados
        self.acao.configure(text=self.aviso)
        self.botoes()

    def atualizar(self):
        if self.processo:
            self.concluir_processo()
        self.refletir()
        self.atualizar_agendado = self.raiz.after(700, self.atualizar)

    def fechar(self):
        if self.atualizar_agendado:
            self.raiz.after_cancel(self.atualizar_agendado)
        if self.saida:
            self.saida.close()
        self.raiz.destroy()


if __name__ == '__main__':
    raiz = tk.Tk()
    janela = Janela(raiz, sys.argv[1] if len(sys.argv) > 1 else None)
    raiz.mainloop()
