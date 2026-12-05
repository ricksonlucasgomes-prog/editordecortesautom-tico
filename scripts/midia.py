"""midia.py — reconhece o episodio: video (resolucao, fps, duracao, faixas de audio), projeto do Premiere e do After.
Quando ha mais de um jeito de entender (dois videos, dois projetos, duas faixas de audio), PERGUNTA, e a resposta fica
guardada em work/ep.json ("escolhas"): da proxima vez nao pergunta de novo.

  python midia.py <pasta do episodio>                          -> mostra o que achou e o que falta responder
  python midia.py <pasta> --perfil assego --gravar             -> cria/atualiza work/ep.json (com o perfil do cliente)
  python midia.py <pasta> --escolha source=video.mp4 --escolha audio=1 --gravar
Saida 0 = tudo certo; 3 = falta responder alguma pergunta (ou falta video/projeto)."""
import json, os, re, subprocess, sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perfil as perfis

VIDEOS = ('.mp4', '.mov', '.mxf', '.mkv', '.m4v', '.avi')
FPS_COMUNS = [Fraction(24000, 1001), Fraction(24), Fraction(25), Fraction(30000, 1001), Fraction(30), Fraction(50),
              Fraction(60000, 1001), Fraction(60)]


def _fr(txt):
    try:
        f = Fraction(txt)
        return f if f > 0 else None
    except (ValueError, ZeroDivisionError):
        return None


def fps_txt(f):
    return f'{float(f):.3f}'.rstrip('0').rstrip('.').replace('.', ',')


def ler_sonda(d, arquivo=''):
    """Transforma a saida do ffprobe (-show_streams -show_format, json) no resumo do kit."""
    v = next((s for s in d.get('streams', []) if s.get('codec_type') == 'video' and not (s.get('disposition') or {}).get('attached_pic')), None)
    if not v:
        raise ValueError(f'{os.path.basename(arquivo)} nao tem imagem')
    r, avg = _fr(v.get('r_frame_rate', '')), _fr(v.get('avg_frame_rate', ''))
    fps = r or avg
    aud = [{'faixa': i, 'canais': s.get('channels'), 'layout': s.get('channel_layout', ''),
            'idioma': (s.get('tags') or {}).get('language', ''), 'titulo': (s.get('tags') or {}).get('title', '')}
           for i, s in enumerate(x for x in d.get('streams', []) if x.get('codec_type') == 'audio')]
    return {'arquivo': os.path.basename(arquivo), 'largura': v.get('width'), 'altura': v.get('height'),
            'fps': f'{fps.numerator}/{fps.denominator}' if fps else '', 'fps_variavel': bool(r and avg and abs(float(r - avg)) > 0.01),
            'duracao': round(float((d.get('format') or {}).get('duration') or v.get('duration') or 0), 3),
            'codec': v.get('codec_name', ''), 'audios': aud}


def sondar(video):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', video],
                       capture_output=True, text=True, encoding='utf-8', errors='ignore')
    if r.returncode:
        raise ValueError(f'nao consegui ler {os.path.basename(video)}: {r.stderr.strip()[:200]}')
    return ler_sonda(json.loads(r.stdout), video)


def arquivos(ep):
    """Videos (maior primeiro), projetos do Premiere e do After na RAIZ do episodio (Cortes/, Rastreados/ etc. ficam de fora)."""
    v, pr, ae = [], [], []
    for f in os.listdir(ep):
        p = os.path.join(ep, f)
        if not os.path.isfile(p):
            continue
        x = os.path.splitext(f)[1].lower()
        if x in VIDEOS:
            v.append((os.path.getsize(p), f))
        elif x == '.prproj':
            pr.append(f)
        elif x == '.aep':
            ae.append(f)
    return [f for _, f in sorted(v, reverse=True)], sorted(pr), sorted(ae)


def ep_json(ep):
    p = os.path.join(ep, 'work', 'ep.json')
    if os.path.exists(p):
        with open(p, encoding='utf-8-sig') as f:
            return json.load(f)
    return {}


def _mb(ep, f):
    return f'{os.path.getsize(os.path.join(ep, f)) / 1e9:.1f} GB'


def detectar(ep, escolhas=None, sonda=sondar):
    """O que o kit entendeu do episodio. 'duvidas' = perguntas para o usuario; 'faltando' = sem isso nao da para seguir;
    'avisos' = da para seguir, mas precisa de atencao (vira aviso no pedido da IA e na tela)."""
    ep = os.path.abspath(ep)
    E = ep_json(ep)
    esc = dict(E.get('escolhas') or {})
    for k in ('source', 'prproj'):                      # ep.json antigo: o que ja esta escrito vale como escolha
        if E.get(k) and k not in esc:
            esc[k] = E[k]
    esc.update(escolhas or {})
    videos, prs, aes = arquivos(ep)
    R = {'ep': ep, 'videos': videos, 'prproj': prs, 'aep': aes, 'escolhas': esc, 'video': None, 'projeto': None,
         'midia': None, 'duvidas': [], 'faltando': [], 'avisos': []}

    if esc.get('source') in videos:
        R['video'] = esc['source']
    elif len(videos) == 1:
        R['video'] = videos[0]
    elif not videos:
        R['faltando'].append('Nao achei o video do episodio na pasta (mp4, mov, mxf, mkv).')
    else:
        R['duvidas'].append({'chave': 'source', 'pergunta': 'Qual destes e o video do episodio?',
                             'opcoes': [{'valor': f, 'texto': f'{f} ({_mb(ep, f)})'} for f in videos]})

    if esc.get('prproj') in prs:
        R['projeto'] = esc['prproj']
    elif len(prs) == 1:
        R['projeto'] = prs[0]
    elif not prs:
        R['faltando'].append('Nao achei o projeto do Premiere (.prproj) na pasta. Ele precisa ter a sequencia "BASE 9x16".')
    else:
        R['duvidas'].append({'chave': 'prproj', 'pergunta': 'Qual destes e o projeto do Premiere deste episodio?',
                             'opcoes': [{'valor': f, 'texto': f} for f in prs]})

    if R['video']:
        try:
            m = R['midia'] = sonda(os.path.join(ep, R['video']))
        except (ValueError, OSError) as e:
            R['faltando'].append(str(e)); return R
        f = _fr(m['fps'])
        if not f:
            R['faltando'].append('Nao consegui saber quantos quadros por segundo o video tem.')
        else:
            if m['fps_variavel']:
                R['avisos'].append('O video tem quadros por segundo VARIAVEIS (comum em gravacao de tela/celular): os cortes podem nao '
                                   'cair no quadro exato. Melhor converter para fps fixo antes de montar.')
            if not any(abs(float(f - c)) < 0.001 for c in FPS_COMUNS):
                R['avisos'].append(f'Quadros por segundo incomuns ({fps_txt(f)}): confira a sequencia BASE 9x16 antes de montar.')
        if (m['largura'], m['altura']) != (1920, 1080):
            R['avisos'].append(f"O video e {m['largura']}x{m['altura']}, nao 1920x1080: o enquadramento automatico (178%) foi feito "
                               'para 1920x1080 e PRECISA de conferencia.')
        if not m['audios']:
            R['faltando'].append('O video nao tem audio.')
        elif len(m['audios']) > 1:
            if str(esc.get('audio', '')).isdigit() and int(esc['audio']) < len(m['audios']):
                pass
            else:
                R['duvidas'].append({'chave': 'audio', 'pergunta': 'O video tem mais de uma faixa de audio. Qual tem as vozes do podcast?',
                                     'opcoes': [{'valor': a['faixa'], 'texto': f"faixa {a['faixa'] + 1}: {a['canais']} canais"
                                                 + (f" ({a['titulo'] or a['idioma']})" if a['titulo'] or a['idioma'] else '')}
                                                for a in m['audios']]})
    return R


def responder(R, chave, valor):
    """Confere a resposta contra as opcoes da pergunta e guarda nas escolhas."""
    d = next((x for x in R['duvidas'] if x['chave'] == chave), None)
    if d is None:
        raise ValueError(f'nao ha pergunta "{chave}" agora')
    ok = [str(o['valor']) for o in d['opcoes']]
    if str(valor) not in ok:
        raise ValueError(f'"{valor}" nao e uma das opcoes: {", ".join(ok)}')
    R['escolhas'][chave] = int(valor) if chave == 'audio' else valor
    return detectar(R['ep'], R['escolhas'])


def nomes(ep):
    """Numero curto (#141) e titulo do episodio a partir do nome da pasta."""
    base = os.path.basename(os.path.abspath(ep).rstrip('\\/'))
    n = re.search(r'#\s?\d+', base)
    titulo = re.sub(r'_\d{3}_\d{3,4}p$', '', base).replace('-', ' ').replace('_', ' ')
    titulo = ' '.join(titulo.split()).upper()
    return (n.group(0).replace(' ', '') if n else ' '.join(base.split()[:3])[:30]), titulo


def gravar(R, slug=None):
    """Cria ou atualiza work/ep.json. Nunca apaga o que ja esta escrito (travas, sides, cores ajustadas)."""
    ep = R['ep']
    work = os.path.join(ep, 'work')
    os.makedirs(work, exist_ok=True)
    E = ep_json(ep)
    num, titulo = nomes(ep)
    E['epDir'] = ep.replace('\\', '/').rstrip('/') + '/'
    if R['video']:
        E['source'] = R['video']
    if R['projeto']:
        E['prproj'] = R['projeto']
    if not E.get('aep'):
        E['aep'] = R['aep'][0] if len(R['aep']) == 1 else os.path.splitext(R['video'] or 'episodio')[0] + '.aep'
    E.setdefault('renderDir', 'Cortes/')
    E.setdefault('ep', R['escolhas'].get('ep') or num)
    E.setdefault('sides', {})
    E.setdefault('travas', [])
    if R['midia']:
        E['midia'] = R['midia']
    E['escolhas'] = {k: v for k, v in R['escolhas'].items() if k not in ('source', 'prproj')}
    if slug or not E.get('perfil'):
        slug = slug or perfis.sugerir(os.path.basename(os.path.dirname(ep)), os.path.basename(ep), E.get('brandLine', ''))
        perfis.aplicar(E, perfis.carregar(slug), E['ep'], titulo)
    p = os.path.join(work, 'ep.json')
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(E, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tmp', p)
    return E


def texto(R):
    """Resumo em portugues simples (tela do programa e terminal)."""
    L = [f"Episodio: {os.path.basename(R['ep'])}"]
    m = R['midia']
    if m:
        f = _fr(m['fps'])
        h, s = divmod(int(m['duracao']), 3600)
        L.append(f"Video: {m['arquivo']} — {m['largura']}x{m['altura']}, {fps_txt(f) if f else '?'} quadros/s"
                 f"{' (variavel)' if m['fps_variavel'] else ''}, {h} h {s // 60:02d} min, {len(m['audios'])} faixa(s) de audio")
    if R['projeto']:
        L.append(f"Projeto do Premiere: {R['projeto']}")
    for x in R['faltando']:
        L.append('FALTA: ' + x)
    for x in R['avisos']:
        L.append('ATENCAO: ' + x)
    for d in R['duvidas']:
        L.append(f"PERGUNTA ({d['chave']}): {d['pergunta']}")
        L += [f"   {o['valor']}  ->  {o['texto']}" for o in d['opcoes']]
    if not (R['faltando'] or R['duvidas']):
        L.append('Tudo reconhecido.')
    return '\n'.join(L)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        sys.exit(__doc__)
    esc, slug, grava, i = {}, None, '--gravar' in a, 1
    while i < len(a):
        if a[i] == '--escolha':
            k, _, v = a[i + 1].partition('='); esc[k] = int(v) if k == 'audio' and v.isdigit() else v; i += 2
        elif a[i] == '--perfil':
            slug = a[i + 1]; i += 2
        else:
            i += 1
    R = detectar(a[0], esc)
    print(texto(R))
    if grava:
        E = gravar(R, slug)
        print(f"\nwork\\ep.json gravado (perfil: {E.get('perfil')}).")
    sys.exit(3 if R['faltando'] or R['duvidas'] else 0)
