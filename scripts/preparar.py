"""preparar.py — o botao "Preparar cortes": leva o episodio da pasta ate as sequencias verticais salvas no Premiere,
por etapas, e RETOMA de onde parou (pode fechar, travar ou rodar de novo: nada se repete nem duplica).

  python preparar.py <pasta do episodio> [--perfil assego] [--escolha audio=1] [--chat claude|codex] [--sem-premiere]
  python preparar.py <pasta> --aprovar IG01,IG02 | --aprovar-todos | --tirar IG03     (lista de cortes proposta)
  python preparar.py <pasta> --status

Etapas: reconhecer (midia.py) -> transcrever -> selecao da IA (cortes_bruto.json; o programa NAO escolhe cortes) ->
aprovacao da lista -> bordas no silencio (refina) -> plano de enquadramento (plan_pr) -> abrir o Premiere ->
montar (montar_ponte, so o que mudou) -> conferir (texto da montagem e emendas) -> abrir o primeiro corte.
Quando precisa de alguem, PARA e diz o que falta: pergunta sobre o video, "Aguardando selecao da IA", aprovacao da
lista, emenda para ouvir. Andamento: work/preparar.json (etapa, tempo estimado, erro) e work/preparar.log.
Saida: 0 pronto para assistir; 3 esperando alguem; 1 erro; 4 ja esta rodando."""
import ctypes, json, os, re, subprocess, sys, time
from contextlib import contextmanager
from ctypes import wintypes
import errno
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import midia, perfil as perfis

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable if not getattr(sys, 'frozen', False) else r'C:\Users\ricks\AppData\Local\Programs\Python\Python312\python.exe'
S = lambda nome: os.path.join(KIT, 'scripts', nome)
ETAPAS = [('reconhecer', 'Reconhecer video e projeto'), ('transcrever', 'Transcrever o episodio'),
          ('selecao', 'Selecao dos cortes (IA)'), ('aprovacao', 'Aprovacao da lista'), ('refina', 'Bordas no silencio'),
          ('plano', 'Plano de enquadramento'), ('premiere', 'Abrir o Premiere'), ('montar', 'Montar as sequencias'),
          ('conferir', 'Conferir a montagem'), ('abrir', 'Abrir o primeiro corte')]
NOMES = dict(ETAPAS)
ESPERA = ('pergunta', 'aguardando_ia', 'aguardando_aprovacao', 'ouvir')


class Parar(Exception):
    """Interrompe a preparacao num estado de espera (status) com a mensagem para o usuario."""
    def __init__(self, status, msg):
        super().__init__(msg); self.status = status; self.msg = msg


# ---------- arquivos ----------
def ler_json(p, padrao=None):
    try:
        with open(p, encoding='utf-8-sig') as f:
            return json.load(f)
    except (OSError, ValueError):
        return padrao


def gravar_json(p, d):
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)


def vivo(pid):
    """O processo ainda existe? (no Windows, os.kill(pid, 0) MATA o processo: aqui so pergunta)."""
    if not pid:
        return False
    if os.name != 'nt':
        try:
            os.kill(pid, 0); return True
        except OSError:
            return False
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    k.OpenProcess.restype = wintypes.HANDLE
    k.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    k.CloseHandle.argtypes = (wintypes.HANDLE,)
    h = k.OpenProcess(0x1000, False, int(pid))
    if not h:
        return ctypes.get_last_error() == 5  # acesso negado: nao tome a trava desse processo
    try:
        c = wintypes.DWORD()
        return not k.GetExitCodeProcess(h, ctypes.byref(c)) or c.value == 259
    finally:
        k.CloseHandle(h)


@contextmanager
def travar(work):
    """Trava exclusiva ate sair ou o processo morrer. O arquivo vazio fica para manter a mesma trava."""
    with open(os.path.join(work, 'preparar.lock'), 'a+b') as f:
        f.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            if e.errno not in (errno.EACCES, errno.EAGAIN):
                raise
            yield False
            return
        try:
            anterior = json.load(f)
        except (OSError, ValueError):
            anterior = {}
        pid = (anterior or {}).get('pid')
        if pid and pid != os.getpid() and vivo(pid):
            yield False
            return
        f.seek(0)
        f.truncate()
        f.write(json.dumps({'pid': os.getpid(), 'inicio': time.strftime('%Y-%m-%d %H:%M:%S')}).encode('utf-8'))
        f.flush()
        try:
            yield True
        finally:
            f.seek(0)
            f.truncate()


class Andamento:
    """work/preparar.json: o que a tela do programa le (etapa atual, status de cada etapa, tempo estimado, cortes)."""
    def __init__(self, work):
        self.p = os.path.join(work, 'preparar.json'); self.log_p = os.path.join(work, 'preparar.log')
        self.d = ler_json(self.p, {}) or {}
        self.d.setdefault('etapas', {})
        self.d.setdefault('cortes', {})

    def salvar(self):
        self.d['atualizado'] = time.time(); gravar_json(self.p, self.d)

    def log(self, msg):
        linha = time.strftime('%H:%M:%S ') + msg
        print(linha, flush=True)
        with open(self.log_p, 'a', encoding='utf-8') as f:
            f.write(linha + '\n')

    def etapa(self, k, status, msg='', eta=None):
        e = self.d['etapas'].setdefault(k, {})
        if status == 'rodando' and e.get('status') != 'rodando':
            e['inicio'] = time.time()
        if status in ('ok', 'erro') + ESPERA:
            e['fim'] = time.time()
        e.update(status=status, msg=msg)
        self.d.update(etapa=k, status=status if status != 'ok' else 'rodando', mensagem=msg or NOMES[k])
        if eta is not None:
            self.d['eta_s'] = int(eta)
        self.salvar()
        if msg:
            self.log(f'[{NOMES[k]}] {msg}')


def rodar(and_, cmd, nome):
    """Roda um script do kit em work\\ com a saida no preparar.log. Devolve (codigo, ultimas linhas)."""
    and_.log(f'$ {nome}')
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUNBUFFERED='1')
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', env=env,
                       creationflags=0x08000000 if os.name == 'nt' else 0)
    saida = (p.stdout or '') + (p.stderr or '')
    with open(and_.log_p, 'a', encoding='utf-8') as f:
        f.write(saida if saida.endswith('\n') or not saida else saida + '\n')
    return p.returncode, '\n'.join(l for l in saida.strip().splitlines()[-6:])


# ---------- lista de cortes ----------
def lista_decisoes(work):
    """{IG: 'aprovado'|'fora'}: work/lista.json (programa) + marcas do painel no ESTADO (LISTA APROVADA / FORA DA LISTA)."""
    d = {}
    est = os.path.join(work, 'ESTADO.md')
    if os.path.exists(est):
        with open(est, encoding='utf-8-sig', errors='ignore') as f:
            for l in f:
                m = re.match(r'^\|\s*(IG\d+)\s*\|(.*)', l.strip())
                if m and re.search(r'LISTA APROVADA', m.group(2), re.I):
                    d[m.group(1)] = 'aprovado'
                elif m and re.search(r'FORA DA LISTA', m.group(2), re.I):
                    d[m.group(1)] = 'fora'
    for k, v in (ler_json(os.path.join(work, 'lista.json'), {}) or {}).items():
        d[k] = v.get('decisao') if isinstance(v, dict) else v
    return d


def decidir_lista(work, cortes, decisao):
    with travar(work) as livre:
        if not livre:
            raise RuntimeError('Espere o preparo pausar antes de alterar a lista.')
        p = os.path.join(work, 'lista.json'); L = ler_json(p, {}) or {}
        for n in cortes:
            L[n] = {'decisao': decisao, 'quando': time.strftime('%Y-%m-%d %H:%M')}
        gravar_json(p, L)
        diario(work, f"Lista: {', '.join(cortes)} {'liberado(s) para montar' if decisao == 'aprovado' else 'fora da lista'} pelo usuario.")


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def ler_bruto(work, duracao=None):
    """(lista, problemas) do work/cortes_bruto.json que a IA grava. Sem arquivo: (None, []).
    Trechos fora de ordem ou repetidos valem: a chamada do método Opus Clip repete a frase-gancho no começo."""
    p = os.path.join(work, 'cortes_bruto.json')
    if not os.path.exists(p):
        return None, []
    try:
        with open(p, encoding='utf-8-sig') as f:
            B = json.load(f)
    except ValueError as e:
        return None, [f'o arquivo não abre (linha {getattr(e, "lineno", "?")}, coluna {getattr(e, "colno", "?")})']
    except OSError as e:
        return None, [f'não consegui ler o arquivo ({e})']
    if not isinstance(B, list) or not B:
        return None, ['a lista está vazia' if B == [] else 'o arquivo precisa ser uma lista de cortes']
    problemas, nomes = [], {}
    for i, c in enumerate(B, 1):
        if not (isinstance(c, list) and len(c) >= 3 and isinstance(c[0], str) and isinstance(c[2], list) and c[2]):
            problemas.append(f'item {i}: use ["IG01", "Título", [[início, fim], ...]]'); continue
        n = c[0]
        nomes[n] = nomes.get(n, 0) + 1
        if not re.fullmatch(r'IG\d+', n):
            problemas.append(f'{n}: o nome precisa ser IG01, IG02...')
        for t in c[2]:
            if not (isinstance(t, list) and len(t) == 2 and _num(t[0]) and _num(t[1])):
                problemas.append(f'{n}: os tempos precisam ser números, como [12.5, 48.0]'); break
            a, b = t
            g = lambda x: f'{x:g}'
            if b <= a:
                problemas.append(f'{n}: trecho {g(a)}-{g(b)} termina antes de começar')
            elif a < 0:
                problemas.append(f'{n}: trecho {g(a)}-{g(b)} começa antes do 0')
            elif duracao and b > duracao + 0.5:
                problemas.append(f'{n}: trecho {g(a)}-{g(b)} passa do fim do episódio ({g(round(duracao, 1))} s)')
    problemas += [f'{n} aparece {k} vezes' for n, k in nomes.items() if k > 1]
    return (None if problemas else B), problemas


def bruto(work):
    E = ler_json(os.path.join(work, 'ep.json'), {}) or {}
    duracao = (E.get('midia') or {}).get('duracao') if isinstance(E, dict) else None
    if duracao is None:
        duracao = (ler_json(os.path.join(work, 'preparar.json'), {}) or {}).get('duracao')
    return ler_bruto(work, duracao if _num(duracao) else None)[0]


# ---------- ESTADO e DIARIO ----------
def diario(work, txt):
    p = os.path.join(work, 'DIARIO.md')
    with open(p, 'a', encoding='utf-8') as f:
        f.write(f"- {time.strftime('%Y-%m-%d %H:%M')} | (Programa Preparar Cortes) | {txt} |\n")


def secao_estado(work, titulo, corpo, criar_resto=None):
    """Troca (ou cria) a secao '## titulo' do ESTADO, sem mexer no resto."""
    p = os.path.join(work, 'ESTADO.md')
    if os.path.exists(p):
        with open(p, 'rb') as f:
            raw = f.read()
        bom = raw.startswith(b'\xef\xbb\xbf'); s = raw.decode('utf-8-sig')
    else:
        bom, s = False, criar_resto or '# ESTADO\n\n## Onde paramos\nEpisodio preparado pelo programa Preparar Cortes.\n\n## PROXIMO PASSO\n\n## Cortes\n'
    nl = '\r\n' if '\r\n' in s else '\n'
    corpo = nl.join(corpo.strip().splitlines())
    bloco = f'## {titulo}{nl}{corpo}{nl}{nl}'
    m = re.search(r'^## ' + re.escape(titulo) + r'[ \t]*\r?\n.*?(?=^## |\Z)', s, re.S | re.M)
    if m:
        s = s[:m.start()] + bloco + s[m.end():]
    elif titulo != 'PROXIMO PASSO' and re.search(r'^## PROXIMO PASSO', s, re.M):
        i = re.search(r'^## PROXIMO PASSO', s, re.M).start(); s = s[:i] + bloco + s[i:]
    else:
        s = s.rstrip() + nl + nl + bloco
    with open(p, 'wb') as f:
        f.write((b'\xef\xbb\xbf' if bom else b'') + s.encode('utf-8'))


# ---------- etapas ----------
def e_reconhecer(and_, ep, work, op):
    and_.etapa('reconhecer', 'rodando')
    R = midia.detectar(ep, op.get('escolhas'))
    if R['faltando'] or R['duvidas']:
        txt = ' '.join(R['faltando'] + [d['pergunta'] + ' Opcoes: ' + ', '.join(str(o['valor']) for o in d['opcoes'])
                                        for d in R['duvidas']])
        and_.d['perguntas'] = R['duvidas']; and_.d['faltando'] = R['faltando']
        raise Parar('pergunta', txt)
    E = midia.gravar(R, op.get('perfil'))
    and_.d.update(perguntas=[], faltando=[], avisos=R['avisos'], perfil=E.get('perfil'), duracao=R['midia']['duracao'])
    and_.etapa('reconhecer', 'ok', f"{R['video']} ({R['midia']['largura']}x{R['midia']['altura']}, "
                                   f"{midia.fps_txt(midia._fr(R['midia']['fps']))} quadros/s), perfil {E.get('perfil')}"
               + (' | ATENCAO: ' + ' | '.join(R['avisos']) if R['avisos'] else ''))
    return E


def e_transcrever(and_, ep, work, op):
    ok = os.path.join(work, 'ep_words_ok.json')
    if not os.path.exists(ok) and os.path.exists(os.path.join(work, 'ep_words.json')) and os.path.exists(os.path.join(work, 'ep_t20.txt')):
        import ep as kit_ep
        kit_ep.normalizar(os.path.join(work, 'ep_words.json'))       # transcricao antiga: so normaliza
    if os.path.exists(ok):
        and_.etapa('transcrever', 'ok', 'transcricao ja existe'); return
    eta = (and_.d.get('duracao') or 3600) / 6.5
    and_.etapa('transcrever', 'rodando', f'transcrevendo o episodio inteiro (~{int(eta // 60)} min)', eta)
    c, fim = rodar(and_, [PY, S('transcrever_ep.py')], 'transcrever_ep.py')
    if c or not os.path.exists(ok):
        raise RuntimeError('a transcricao falhou: ' + fim)
    and_.etapa('transcrever', 'ok', 'transcricao pronta')


PEDIDO_SELECAO = (
    'SELECAO DOS CORTES (so a parte editorial: o programa Preparar Cortes faz todo o resto). Leia a transcricao '
    '(work\\ep_t20.txt; palavras com tempo SEMPRE por ep.read_words) e escolha os cortes seguindo o manual (PASSO 1b e as '
    'regras de selecao: gancho forte, inicio-meio-fim, sem propaganda/QR/tela do editor, fala sobreposta, troca de assunto '
    'suspeita, afirmacao para conferir) e o PERFIL DO CLIENTE informado no pedido. Grave work\\cortes_bruto.json no formato '
    '[["IG01", "Titulo", [[t0, t1], ...]], ...]. Pode usar conferencia.py, ouvir.py e conferir.py para julgar bordas e texto. '
    'NAO rode refina, plan_pr nem montagem. No fim mostre a lista ao usuario (corte, assunto, duracao, alertas) e diga para '
    'liberar para montar no programa (ou: preparar.py <pasta> --aprovar IG01,IG02 / --aprovar-todos) e clicar em Preparar de novo. '
    'Atualize ESTADO e DIARIO e PARE.')


def e_selecao(and_, ep, work, op):
    B, problemas = ler_bruto(work, and_.d.get('duracao'))
    if B:
        and_.etapa('selecao', 'ok', f'{len(B)} cortes propostos'); return B
    msg = 'Aguardando selecao da IA: ela grava a lista de cortes (work\\cortes_bruto.json).'
    tarefa = PEDIDO_SELECAO
    if problemas:
        lista = '; '.join(problemas[:6]) + (f' (e mais {len(problemas) - 6})' if len(problemas) > 6 else '')
        msg = (f'A lista de cortes gravada pela IA tem problema: {lista}. '
               'Peça para a IA corrigir work\\cortes_bruto.json e clique em Preparar de novo.')
        tarefa = f'CORRIJA a lista que voce gravou em work\\cortes_bruto.json. Problemas: {lista}. ' + PEDIDO_SELECAO
    if op.get('chat'):
        import chat
        lk = chat.abrir(op['chat'], ep, chat.pedido(ep, agente=op['chat'], tarefa=tarefa))
        and_.d['chat'] = {'agente': op['chat'], 'quando': time.time()}
        msg += f" O {'Claude Code' if op['chat'] == 'claude' else 'Codex Desktop'} foi aberto e o pedido ja foi enviado."
    raise Parar('aguardando_ia', msg)


def aprovados(work, B):
    return separar_lista(resumo_lista(work, B))


def resumo_lista(work, B):
    import versao
    from el_montar import pedacos
    versoes = versao.carregar(os.path.join(work, 'versoes.json'))
    decisoes = lista_decisoes(work)
    atuais = {c[0]: c for c in ler_json(os.path.join(work, 'cortes.json'), []) or []}
    planos = ler_json(os.path.join(work, 'pr_plan.json'), {}) or {}
    E = ler_json(os.path.join(work, 'ep.json'), {}) or {}
    fps = midia._fr((E.get('midia') or {}).get('fps', ''))
    lista = []
    for n, titulo, tempos, *_ in B:
        etapas = versoes.get(n, {}).get('etapas', {})
        atual = atuais.get(n)
        marca = versao.marca(atual[2]) if atual else None
        montado = bool(marca and etapas.get('montado', {}).get('marca') == marca)
        if montado:
            _, titulo, tempos, *_ = atual
        duracao = sum(b - a for a, b in tempos)
        if montado and planos.get(n) and etapas.get('plano', {}).get('marca') == marca:
            if fps:
                quadros = sum(fo - fi for fi, fo, _ in pedacos(planos[n], fps))
                duracao = quadros / float(fps)
            else:
                duracao = sum(p['out'] - p['in'] for p in planos[n])
        decisao = decisoes.get(n)
        if decisao not in ('aprovado', 'fora'):
            decisao = 'em_producao' if etapas else 'pendente'
        lista.append({'corte': n, 'titulo': titulo, 'duracao': round(duracao, 1),
                      'decisao': decisao, 'montado': montado})
    return lista


def separar_lista(lista):
    incluidos = [c['corte'] for c in lista if c['decisao'] in ('aprovado', 'em_producao')]
    pendentes = [c['corte'] for c in lista if c['decisao'] == 'pendente']
    return incluidos, pendentes


def e_aprovacao(and_, ep, work, op, B):
    lista = resumo_lista(work, B)
    and_.d['lista'] = lista
    ap, falta = separar_lista(lista)
    if falta:
        raise Parar('aguardando_aprovacao', f"Escolha os cortes para montar: falta decidir {', '.join(falta)} "
                                            f"(no programa, ou preparar.py <pasta> --aprovar {','.join(falta)} / --tirar IGxx).")
    if not ap:
        raise Parar('aguardando_aprovacao', 'Nenhum corte liberado para montar.')
    and_.etapa('aprovacao', 'ok', f"{len(ap)} cortes incluídos no preparo: {', '.join(ap)}")
    return ap


def e_refina(and_, ep, work, op, B):
    import versao
    cj, bj = os.path.join(work, 'cortes.json'), os.path.join(work, 'cortes_bruto.json')
    marcas = {c[0]: versao.marca(c[2]) for c in B}
    antes = and_.d.get('bruto')
    if os.path.exists(cj) and (antes == marcas or (antes is None and os.path.getmtime(cj) >= os.path.getmtime(bj))):
        if antes is None:
            and_.d['bruto'] = marcas                     # o cortes.json atual (ajustado a mao ou nao) e desta lista
        and_.etapa('refina', 'ok', 'bordas ja refinadas'); return
    antigo = {c[0]: c for c in (ler_json(cj, []) or [])}
    and_.etapa('refina', 'rodando', 'movendo as bordas para o silencio real', 3 * len(B))
    saida = os.path.join(work, 'cortes_refinados.tmp')
    c, fim = rodar(and_, [PY, S('refina.py'), '--saida', saida], 'refina.py')
    if c:
        raise RuntimeError('o refina falhou: ' + fim)
    novo, final, refeitos = ler_json(saida), [], []
    if novo is None:
        raise RuntimeError('o refina nao gravou os cortes')
    for e in novo:
        n = e[0]
        if n in antigo and (antes or {}).get(n) == marcas.get(n):
            final.append(antigo[n])                       # a proposta deste corte nao mudou: fica o que ja estava (ajustes a mao)
        else:
            final.append(e); refeitos.append(n)
    final += [antigo[n] for n in antigo if n not in {e[0] for e in novo}]
    gravar_json(cj, final)
    os.remove(saida)
    and_.d['bruto'] = marcas
    and_.etapa('refina', 'ok', f"bordas refinadas: {', '.join(refeitos) or 'nenhuma mudou'}")


def e_plano(and_, ep, work, op, ap):
    import versao
    V = versao.carregar()
    precisa = [n for n in ap if versao.situacao(n, V)['plano'] != 'ok']
    if not precisa:
        and_.etapa('plano', 'ok', 'planos em dia'); return
    for n in precisa:
        if 'montado' in V.get(n, {}).get('etapas', {}):  # ja tinha sequencia de outros tempos: versao nova (a antiga fica)
            v, arq = versao.nova(n)
            and_.log(f'{n}: tempos mudaram depois de montado -> versao v{v} (a anterior ficou em {arq})')
    and_.etapa('plano', 'rodando', f"enquadrando {', '.join(precisa)}", 20 * len(precisa))
    c, fim = rodar(and_, [PY, S('plan_pr.py'), ','.join(precisa)], 'plan_pr.py ' + ','.join(precisa))
    if c:
        raise RuntimeError('o plano de enquadramento falhou: ' + fim)
    baixa = re.findall(r'conf baixa[^\n]*', fim, re.I)
    and_.etapa('plano', 'ok', f"planos prontos: {', '.join(precisa)}" + (' | ' + ' '.join(baixa) if baixa else ''))


def projeto(ep, E):
    return os.path.normpath(os.path.join(ep, E['prproj']))


def e_premiere(and_, ep, work, op, E):
    import ponte
    alvo = projeto(ep, E)
    def certo():
        try:
            return os.path.normcase(ponte.eval_script('pr', 'app.project.path', 10)) == os.path.normcase(alvo)
        except ponte.PonteErro:
            return False
    if ponte.ligada('pr') and certo():
        and_.etapa('premiere', 'ok', 'projeto ja aberto'); return
    and_.etapa('premiere', 'rodando', f"abrindo {E['prproj']} no Premiere", 90)
    c, fim = rodar(and_, [PY, S('abrir_projeto.py'), 'pr'], 'abrir_projeto.py pr')
    for _ in range(45):
        if ponte.ligada('pr') and certo():
            and_.etapa('premiere', 'ok', 'projeto aberto'); return
        time.sleep(2)
    raise RuntimeError(f"o Premiere nao ficou com {E['prproj']} na frente (Ponte Kit ligada?). {fim}")


def montagem_lida(work, n, m, alvo):
    M = ler_json(os.path.join(work, 'conferencia', f'{n}_montagem_{m}.json'), {}) or {}
    caminho = M.get('projeto')
    if caminho and os.path.normcase(os.path.normpath(caminho)) == os.path.normcase(os.path.normpath(alvo)):
        return M
    return {}


def mexido_a_mao(work, n, E):
    """A sequencia montada mudou no Premiere depois da montagem do programa? (o usuario mexeu: nao montar por cima)."""
    import ponte, versao
    m = versao.marca_atual(n)
    M = montagem_lida(work, n, m, projeto(ep_dir(E), E))
    if not M.get('id') or not M.get('lido'):
        return None
    fps = midia._fr((E.get('midia') or {}).get('fps', '')) or midia._fr(midia.sondar(os.path.join(ep_dir(E), E['source']))['fps'])
    try:
        agora = ponte.chamar('pr', 'kit_montagem', M['id'], fps.numerator, fps.denominator)
    except ponte.PonteErro as e:
        return f'nao consegui ler a sequencia ({e})'
    resumo = lambda L: [(round(c['ini']), round(c['ent']), round(c['sai'])) for c in L.get('video', [])]
    return None if resumo(agora) == resumo(M['lido']) else 'a sequencia foi mexida no Premiere depois da montagem do programa'


def ep_dir(E):
    return E['epDir']


def e_montar(and_, ep, work, op, ap, E):
    import versao
    precisa, mexidos = [], []
    for n in ap:
        sit = versao.situacao(n)
        if sit['montado'] == 'ok':
            d = mexido_a_mao(work, n, E)
            corte = and_.d['cortes'].setdefault(n, {})
            if d:
                mexidos.append(n); corte['aviso'] = d
            else:
                corte.pop('aviso', None)
        elif sit['plano'] == 'ok':
            precisa.append(n)
    if mexidos:
        and_.log(f"mexidos a mao (nao vou mexer): {', '.join(mexidos)}")
    if not precisa:
        and_.etapa('montar', 'ok', 'sequencias em dia' + (f" (mexidos a mao: {', '.join(mexidos)})" if mexidos else '')); return
    for i, n in enumerate(precisa):
        and_.etapa('montar', 'rodando', f'montando {n} ({i + 1} de {len(precisa)})', 6 * (len(precisa) - i) + 40 * len(ap))
        c, fim = rodar(and_, [PY, S('montar_ponte.py'), n], 'montar_ponte.py ' + n)
        corte = and_.d['cortes'].setdefault(n, {})
        if c or not versao.ok(n, 'montado'):
            corte['erro'] = fim or 'a montagem nao foi registrada'
            raise RuntimeError(f'Montagem com problema em {n}: {corte["erro"]}')
        corte.pop('erro', None)
    and_.etapa('montar', 'ok', f"montados: {', '.join(precisa)}")


def emendas_para_ouvir(work, n):
    c = subprocess.run([PY, S('conferencia.py'), 'emendas', n, '--plano'], capture_output=True, text=True, encoding='utf-8',
                       errors='replace', env=dict(os.environ, PYTHONIOENCODING='utf-8'), creationflags=0x08000000 if os.name == 'nt' else 0)
    return [re.sub(r'\s+', ' ', l)[:90] for l in c.stdout.splitlines() if l.startswith('!!')]


def e_conferir(and_, ep, work, op, ap, E):
    import versao
    precisa = [n for n in ap if versao.ok(n, 'montado') and not versao.ok(n, 'conferido')]
    ouvir = {}
    for i, n in enumerate(precisa):
        and_.etapa('conferir', 'rodando', f'conferindo {n} ({i + 1} de {len(precisa)})', 40 * (len(precisa) - i))
        M = montagem_lida(work, n, versao.marca_atual(n), projeto(ep, E))
        if M.get('erros'):
            ouvir[n] = ['montagem: ' + '; '.join(M['erros'])]; continue
        c, fim = rodar(and_, [PY, S('conferir.py'), n, '--montado'], f'conferir.py {n} --montado')
        if c:
            ouvir[n] = ['conferencia do texto falhou: ' + fim]; continue
        e = emendas_para_ouvir(work, n)
        if e:
            ouvir[n] = e; continue
        versao.marcar(n, 'conferido', 'programa: leitura de volta sem erro, emendas sem voz cortada, texto em conferencia/')
        versao.marcar(n, 'salvo', 'programa: projeto salvo na montagem')
    for n in ap:
        and_.d['cortes'].setdefault(n, {})['ouvir'] = ouvir.get(n, [])
    if ouvir:
        raise Parar('ouvir', 'Antes de assistir, ouvir: ' + ' | '.join(f"{n}: {len(v)} ponto(s)" for n, v in ouvir.items())
                    + '. Detalhes em work\\preparar.json; depois de ouvir: versao.py marcar IGxx conferido e marcar IGxx salvo.')
    and_.etapa('conferir', 'ok', 'montagens conferidas' if precisa else 'conferencias em dia')


def e_abrir(and_, ep, work, op, ap, E):
    import ponte
    S_ = ler_json(os.path.join(work, 'seqs.json'), {}) or {}
    n = next((x for x in ap if x in S_), None)
    if not n:
        and_.etapa('abrir', 'ok', 'nenhuma sequencia para abrir'); return
    ponte.recarregar('pr')
    r = ponte.chamar('pr', 'kit_abrir', projeto(ep, E), S_[n])
    and_.etapa('abrir', 'ok', f"Premiere aberto em {r.get('aberta')}")


# ---------- principal ----------
def pasta_do_episodio(caminho):
    """(pasta, '') da raiz do episódio, ou (None, aviso). Aceita o vídeo, o projeto ou a pasta work arrastados;
    recusa o disco inteiro e a pasta do kit, onde o preparo criaria outra pasta work."""
    p = Path(os.path.abspath(caminho))
    if p.is_file() and p.suffix.lower() in midia.VIDEOS + ('.prproj', '.aep'):
        p = p.parent
    elif p.is_dir() and p.name.lower() == 'work':
        p = p.parent
    if not p.is_dir():
        return None, 'Escolha a pasta do episódio (a que tem o vídeo e o projeto), ou arraste o vídeo dele.'
    if p.parent == p:
        return None, f'{p} é o disco inteiro. Escolha a pasta do episódio, com o vídeo e o projeto dentro.'
    if (p / 'scripts' / 'preparar.py').is_file():
        return None, 'Essa é a pasta do Kit Cortes. Escolha a pasta do episódio, com o vídeo e o projeto dentro.'
    return p, ''


def preparar(ep, op):
    pasta, aviso = pasta_do_episodio(ep)
    if not pasta:
        print(aviso)
        return 1
    ep = str(pasta); work = os.path.join(ep, 'work'); os.makedirs(work, exist_ok=True)
    with travar(work) as livre:
        if not livre:
            print('Ja estou preparando este episodio. Acompanhe em work\\preparar.json.')
            return 4
        return _preparar(ep, work, op)


def _preparar(ep, work, op):
    and_ = Andamento(work)
    and_.d.update(ep=ep, inicio=time.time(), pid=os.getpid(), erro=None, status='rodando', perguntas=and_.d.get('perguntas', []))
    and_.salvar(); and_.log(f'=== preparar {os.path.basename(ep)}')
    velho = os.getcwd(); os.chdir(work); cod = 0
    try:
        E = e_reconhecer(and_, ep, work, op)
        e_transcrever(and_, ep, work, op)
        B = e_selecao(and_, ep, work, op)
        ap = e_aprovacao(and_, ep, work, op, B)
        e_refina(and_, ep, work, op, B)
        import versao
        ap = [n for n in ap if versao.marca_atual(n)]
        e_plano(and_, ep, work, op, ap)
        if op.get('sem_premiere'):
            raise Parar('ouvir', 'Parei antes do Premiere (--sem-premiere).')
        e_premiere(and_, ep, work, op, E)
        e_montar(and_, ep, work, op, ap, E)
        e_conferir(and_, ep, work, op, ap, E)
        e_abrir(and_, ep, work, op, ap, E)
        and_.d.update(status='pronto', mensagem='Pronto para assistir no Premiere: ' + ', '.join(ap), eta_s=0)
        and_.salvar(); and_.log(and_.d['mensagem'])
    except Parar as p:
        and_.etapa(and_.d.get('etapa') if p.status != 'pergunta' else 'reconhecer', p.status, p.msg, 0)
        cod = 3
    except (Exception, SystemExit) as e:
        k = and_.d.get('etapa') or 'reconhecer'
        and_.d['erro'] = f'{NOMES.get(k, k)}: {e}'
        and_.etapa(k, 'erro', f'ERRO: {e}. Corrija e clique em Preparar de novo: continua daqui.', 0)
        cod = 1
    finally:
        os.chdir(work)
        try:
            import versao
            tab = versao.status(md=True) if os.path.exists('cortes.json') else ''
        except Exception:
            tab = ''
        corpo = f"Atualizado {time.strftime('%Y-%m-%d %H:%M')}: {and_.d.get('status')} - {and_.d.get('mensagem')}"
        secao_estado(work, 'Programa (Preparar Cortes)', corpo + ('\n\n' + tab if tab else ''))
        if and_.d.get('status') in ESPERA + ('pronto', 'erro'):
            secao_estado(work, 'PROXIMO PASSO', f"(Programa Preparar Cortes, {time.strftime('%Y-%m-%d %H:%M')}) {and_.d.get('mensagem')}")
        diario(work, f"Preparar: {and_.d.get('status')} - {and_.d.get('mensagem')}")
        os.chdir(velho)
    return cod


def situacao_texto(ep):
    d = ler_json(os.path.join(os.path.abspath(ep), 'work', 'preparar.json'), {}) or {}
    if not d:
        return 'Ainda nao foi preparado.'
    L = [f"Status: {d.get('status')} - {d.get('mensagem')}"]
    if d.get('status') == 'rodando' and not vivo(d.get('pid')):
        L[0] += '  (o programa foi fechado no meio: clique em Preparar para continuar daqui)'
    for k, nome in ETAPAS:
        e = d.get('etapas', {}).get(k)
        if e:
            L.append(f"  {nome:28s} {e.get('status'):22s} {e.get('msg', '')[:110]}")
    if d.get('eta_s'):
        L.append(f"Tempo estimado restante: ~{max(1, d['eta_s'] // 60)} min")
    return '\n'.join(L)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        sys.exit(__doc__)
    ep = a[0]; op = {'escolhas': {}}; i = 1
    while i < len(a):
        k = a[i]
        if k == '--escolha':
            c, _, v = a[i + 1].partition('='); op['escolhas'][c] = int(v) if c == 'audio' and v.isdigit() else v; i += 2
        elif k in ('--perfil', '--chat'):
            op[k[2:]] = a[i + 1]; i += 2
        elif k in ('--aprovar', '--tirar'):
            decidir_lista(os.path.join(os.path.abspath(ep), 'work'), a[i + 1].split(','), 'aprovado' if k == '--aprovar' else 'fora')
            print('anotado na lista.'); sys.exit(0)
        elif k == '--aprovar-todos':
            w = os.path.join(os.path.abspath(ep), 'work'); B = bruto(w) or []
            decidir_lista(w, [c[0] for c in B], 'aprovado'); print(f'{len(B)} cortes aprovados.'); sys.exit(0)
        elif k == '--status':
            print(situacao_texto(ep)); sys.exit(0)
        elif k == '--sem-premiere':
            op['sem_premiere'] = True; i += 1
        else:
            i += 1
    sys.exit(preparar(ep, op))
