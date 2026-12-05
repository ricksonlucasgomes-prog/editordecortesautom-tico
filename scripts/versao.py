"""versao.py — VERSAO de cada corte, do tempo ate a sequencia salva. Rode de dentro de <episodio>/work.
Cada etapa guarda a "marca" dos tempos do corte (cortes.json) no momento em que foi feita. Se os tempos mudarem depois,
a etapa aparece DESATUALIZADA: assim um plano, lote ou conferencia antigos nunca passam por validacao da versao nova.

  versao.py status [IG01 ...] [--md]   situacao de cada corte (--md: tabela para colar no ESTADO.md)
  versao.py nova IG03 [IG05 ...]       antes de mudar um corte JA montado: guarda a versao atual (tempos, plano, sequencia)
                                       em work/versoes/IG03_v1.json e passa a v2. A sequencia nova se chama "IG03 v2 - titulo".
  versao.py marcar IG03[,IG05] montado|conferido|salvo [nota]
                                       montado   = add_to_timeline_batch + set_clip_properties_batch feitos na sequencia da versao
                                       conferido = sequencia salva transcrita (transcribe_sequence) e quadros vistos (see_frames)
                                       salvo     = save_project feito depois da montagem/ajuste
  versao.py iniciar IG01=1 IG02=2 ...  so para episodio antigo: diz em que versao cada corte esta

Etapas marcadas sozinhas: plano (plan_pr.py), lote (el_montar.py). Um corte so esta PRONTO PARA ASSISTIR quando
plano, lote, montado, conferido e salvo batem com os tempos atuais."""
import hashlib, json, os, sys, time

ARQ = 'versoes.json'
ETAPAS = ['plano', 'lote', 'montado', 'conferido', 'salvo']


def _cortes(path='cortes.json'):
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        return {c[0]: c for c in json.load(f)}


def marca(segs):
    """Impressao digital dos tempos de um corte (muda se qualquer borda mudar 1 ms)."""
    s = json.dumps([[round(float(a), 3), round(float(b), 3)] for a, b in segs])
    return hashlib.sha1(s.encode()).hexdigest()[:8]


def carregar(caminho=None):
    caminho = caminho or ARQ
    if not os.path.exists(caminho):
        return {}
    with open(caminho, encoding='utf-8') as f:
        return json.load(f)


def salvar(V):
    tmp = ARQ + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:            # fechado antes de trocar (no Windows, aberto = trocar falha)
        json.dump(V, f, ensure_ascii=False, indent=1)
    os.replace(tmp, ARQ)


def info(V, n):
    return V.setdefault(n, {'versao': 1, 'etapas': {}, 'historico': []})


def marca_atual(n):
    C = _cortes()
    return marca(C[n][2]) if n in C else None


def marcar(n, etapa, nota=''):
    """Registra a etapa para a versao ATUAL dos tempos do corte. Chamado pelos scripts e pela IA."""
    return marcar_etapas(n, [etapa], nota)


def marcar_etapas(n, etapas, nota=''):
    """Grava juntas as etapas concluidas de uma operacao, na ordem do fluxo."""
    for etapa in etapas:
        if etapa not in ETAPAS:
            raise SystemExit(f'etapa desconhecida: {etapa} (use {", ".join(ETAPAS)})')
    m = marca_atual(n)
    if m is None:
        raise SystemExit(f'{n} nao esta no cortes.json')
    V = carregar(); I = info(V, n)
    quando = time.strftime('%Y-%m-%d %H:%M')
    for etapa in etapas:
        for depois in ETAPAS[ETAPAS.index(etapa) + 1:]:  # refazer uma etapa invalida as seguintes
            I['etapas'].pop(depois, None)
        I['etapas'][etapa] = {'marca': m, 'quando': quando, 'nota': nota}
    salvar(V)
    return m


def situacao(n, V=None):
    """{etapa: 'ok' | 'velho' | '-'} comparando com os tempos atuais."""
    V = V if V is not None else carregar(); m = marca_atual(n)
    E = V.get(n, {}).get('etapas', {})
    return {e: ('-' if e not in E else 'ok' if E[e]['marca'] == m else 'velho') for e in ETAPAS}


def ok(n, etapa):
    return situacao(n)[etapa] == 'ok'


def nome_sequencia(n, titulo, V=None):
    V = V if V is not None else carregar(); v = V.get(n, {}).get('versao', 1)
    return f'{n} - {titulo}' if v == 1 else f'{n} v{v} - {titulo}'


def nova(n):
    """Arquiva a versao atual (tempos, pedacos do plano, id da sequencia, etapas) e passa para a proxima."""
    C = _cortes(); V = carregar(); I = info(V, n)
    P = json.load(open('pr_plan.json', encoding='utf-8')) if os.path.exists('pr_plan.json') else {}
    S = json.load(open('seqs.json', encoding='utf-8')) if os.path.exists('seqs.json') else {}
    os.makedirs('versoes', exist_ok=True)
    arq = f'versoes/{n}_v{I["versao"]}.json'
    with open(arq, 'w', encoding='utf-8') as f:
        json.dump({'corte': n, 'versao': I['versao'], 'titulo': C.get(n, [n, ''])[1], 'tempos': C.get(n, [0, 0, []])[2],
                   'plano': P.get(n), 'sequencia': S.get(n), 'etapas': I['etapas'], 'arquivado': time.strftime('%Y-%m-%d %H:%M')},
                  f, ensure_ascii=False, indent=1)
    I['historico'].append({'versao': I['versao'], 'arquivo': arq, 'sequencia': S.get(n)})
    I['versao'] += 1; I['etapas'] = {}
    salvar(V)
    return I['versao'], arq


def falta(sit):
    f = [e for e in ETAPAS if sit[e] != 'ok']
    return 'PRONTO PARA ASSISTIR' if not f else 'falta: ' + ', '.join(f'{e} (desatualizado)' if sit[e] == 'velho' else e for e in f)


def status(cortes=None, md=False):
    C = _cortes(); V = carregar(); linhas = []
    for n in (cortes or list(C)):
        sit = situacao(n, V); v = V.get(n, {}).get('versao', 1)
        linhas.append((n, f'v{v}', marca_atual(n) or '?', sit, falta(sit)))
    if md:
        out = ['| Corte | Versao | Marca | ' + ' | '.join(ETAPAS) + ' | Situacao |', '|' + '---|' * (len(ETAPAS) + 4)]
        out += [f'| {n} | {v} | {m} | ' + ' | '.join(s[e] for e in ETAPAS) + f' | {f} |' for n, v, m, s, f in linhas]
    else:
        out = [f'{n:5} {v:4} {m}  ' + '  '.join(f'{e}:{s[e]}' for e in ETAPAS) + f'  -> {f}' for n, v, m, s, f in linhas]
    return '\n'.join(out)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    a = sys.argv[1:]
    if not a or a[0] == 'status':
        md = '--md' in a
        print(status([x for x in a[1:] if x != '--md'] or None, md))
    elif a[0] == 'nova':
        for n in a[1:]:
            v, arq = nova(n); print(f'{n}: versao anterior guardada em {arq}; agora v{v} (sequencia nova "{n} v{v} - ...")')
    elif a[0] == 'marcar' and len(a) >= 3:
        for n in a[1].split(','):
            print(f'{n}: {a[2]} marcado (tempos {marcar(n, a[2], " ".join(a[3:]))})')
    elif a[0] == 'iniciar':
        V = carregar()
        for x in a[1:]:
            n, v = x.split('='); info(V, n)['versao'] = int(v)
        salvar(V); print(status())
    else:
        print(__doc__)
