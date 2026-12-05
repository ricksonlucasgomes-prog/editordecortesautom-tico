"""perfil.py — perfis de cliente (pasta perfis/ do kit). Cada cliente so guarda o que difere do perfis/padrao.json.
  python perfil.py                -> lista os perfis
  python perfil.py assego         -> mostra o perfil ja completo (padrao + cliente)
Campos: nome, procurar (palavras que identificam o cliente no nome da pasta ou no rodape), brandLine ("{ep}" e "{titulo}" viram o numero/titulo do episodio), palette, fonts, legenda (heavy, maxWords,
capSize, lineStyle, neonY), telaFinal (segundos, cta, comentaAqui), cortes (quantidade [min, max], duracao [min, max] s de
fala, maximoComTelaFinal) e orientacao (vinhetas, anuncios, outros: texto para a IA que escolhe os cortes)."""
import json, os, sys, unicodedata

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA = os.path.join(KIT, 'perfis')
PADRAO = 'padrao'


def _ler(slug, pasta=None):
    p = os.path.join(pasta or PASTA, slug + '.json')
    if not os.path.exists(p):
        raise SystemExit(f'perfil "{slug}" nao existe em {pasta or PASTA}. Perfis: {", ".join(s for s, _ in listar(pasta))}')
    with open(p, encoding='utf-8-sig') as f:
        return json.load(f)


def juntar(base, cima):
    """Cliente por cima do padrao: dicionarios se juntam chave a chave, o resto e trocado."""
    out = dict(base)
    for k, v in cima.items():
        out[k] = juntar(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def listar(pasta=None):
    pasta = pasta or PASTA
    out = []
    for f in sorted(os.listdir(pasta)) if os.path.isdir(pasta) else []:
        if f.endswith('.json'):
            try:
                out.append((f[:-5], _ler(f[:-5], pasta).get('nome', f[:-5])))
            except (ValueError, SystemExit):
                continue
    out.sort(key=lambda x: (x[0] != PADRAO, x[1].lower()))
    return out


def carregar(slug=PADRAO, pasta=None):
    slug = slug or PADRAO
    p = _ler(PADRAO, pasta)
    if slug != PADRAO:
        p = juntar(p, _ler(slug, pasta))
    p['slug'] = slug
    return p


def _simples(t):
    t = unicodedata.normalize('NFKD', t or '').encode('ascii', 'ignore').decode().lower()
    return ' '.join(''.join(c if c.isalnum() else ' ' for c in t).split())


def sugerir(*textos, pasta=None):
    """Perfil provavel pelo nome da pasta / rodape do episodio ("padrao" se nenhum cliente bater)."""
    alvo = ' ' + _simples(' '.join(textos)) + ' '
    for slug, _ in listar(pasta):
        if slug != PADRAO and any(' ' + _simples(w) + ' ' in alvo for w in _ler(slug, pasta).get('procurar', []) if _simples(w)):
            return slug
    return PADRAO


def marca(p, ep='', titulo=''):
    """brandLine do episodio (rodape da tela final)."""
    return (p.get('brandLine') or '').replace('{ep}', ep).replace('{titulo}', titulo).strip(' ·')


def aplicar(E, p, ep='', titulo=''):
    """Poe o perfil no ep.json (dicionario E). O que o episodio ja tem escrito vale mais que o perfil."""
    E['perfil'] = p['slug']
    if not E.get('brandLine'):
        E['brandLine'] = marca(p, ep or E.get('ep', ''), titulo)
    for k in ('palette', 'fonts', 'legenda'):
        E[k] = juntar(p.get(k, {}), E.get(k) or {})
    return E


def resumo(p):
    """Texto curto do perfil para o pedido da IA (escolha dos cortes)."""
    c, t, o = p.get('cortes', {}), p.get('telaFinal', {}), p.get('orientacao', {})
    q, d = c.get('quantidade') or ['?', '?'], c.get('duracao') or ['?', '?']
    partes = [f"PERFIL DO CLIENTE: {p.get('nome', p.get('slug'))}. {q[0]} a {q[1]} cortes, {d[0]} a {d[1]} s de fala, "
              f"no maximo {c.get('maximoComTelaFinal', 60)} s contando a tela final ({str(t.get('segundos', 3.3)).replace('.', ',')} s)."]
    for k, rot in (('vinhetas', 'Vinhetas'), ('anuncios', 'Anuncios/QR'), ('outros', 'Mais')):
        if o.get(k):
            partes.append(f'{rot}: {o[k]}')
    return ' '.join(partes)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    if len(sys.argv) > 1:
        print(json.dumps(carregar(sys.argv[1]), ensure_ascii=False, indent=1))
    else:
        for s, n in listar():
            print(f'{s:20s} {n}')
