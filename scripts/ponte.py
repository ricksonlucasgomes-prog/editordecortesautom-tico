"""ponte.py — cliente da Ponte Kit (nossa ponte com o Premiere e o After; decisao docs/decisoes/0001).
Uso pelo terminal (a IA usa assim):
  python ponte.py ping [pr|ae]                 -> a Ponte esta ligada? versao do programa
  python ponte.py info [pr|ae]                 -> projeto e sequencias (Premiere) ou comps (After)
  python ponte.py chamar pr kit_clipes IG01     -> qualquer funcao kit_* da biblioteca ponte/host/kit.jsx
  python ponte.py eval pr "app.version"        -> ExtendScript livre
  python ponte.py recarregar pr                -> recarrega ponte/host/kit.jsx DA PASTA DO KIT sem reiniciar o programa
Uso em Python:  import ponte; ponte.chamar('pr', 'kit_info')
"""
import json, os, sys, urllib.error, urllib.request

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTAS = {'pr': 8770, 'ae': 8771}
NOMES = {'pr': 'Premiere', 'ae': 'After Effects'}


class PonteErro(Exception):
    pass


def _porta(app):
    if app not in PORTAS:
        raise PonteErro('programa invalido: use pr ou ae')
    return int(os.environ.get('KIT_PONTE_PORTA_' + app.upper()) or PORTAS[app])


def _token():
    p = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'PainelCortes', 'ponte_token.txt')
    try:
        return open(p, encoding='utf-8').read().strip()
    except OSError:
        raise PonteErro('a Ponte ainda nao ligou nenhuma vez (sem token). Abra o Premiere ou o After com a extensao instalada.')


def _pede(app, rota, dados=None, timeout=130):
    url = 'http://127.0.0.1:%d%s' % (_porta(app), rota)
    if dados is None:
        req = urllib.request.Request(url)
    else:
        req = urllib.request.Request(url, data=json.dumps(dados).encode('utf-8'), method='POST',
                                     headers={'Content-Type': 'application/json', 'X-Token': _token()})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read().decode('utf-8')).get('erro')
        except Exception:
            msg = str(e)
        raise PonteErro('%s recusou: %s' % (NOMES[app], msg))
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        raise PonteErro('a Ponte do %s nao respondeu (programa fechado ou extensao desligada): %s' % (NOMES[app], getattr(e, 'reason', e)))


def ping(app='pr', timeout=2):
    return _pede(app, '/ping', timeout=timeout)


def ligada(app='pr'):
    try:
        return bool(ping(app, 1).get('ok'))
    except PonteErro:
        return False


def _resultado(r):
    if not r.get('ok'):
        raise PonteErro(r.get('erro') or 'erro desconhecido')
    return r


def eval_script(app, script, tempo_s=120):
    return _resultado(_pede(app, '/eval', {'script': script, 'tempo_ms': int(tempo_s * 1000)}, tempo_s + 10))['resultado']


def chamar(app, funcao, *args, tempo_s=120):
    return _resultado(_pede(app, '/chamar', {'funcao': funcao, 'args': list(args), 'tempo_ms': int(tempo_s * 1000)}, tempo_s + 10))['dados']


def recarregar(app, arquivo=None):
    """Recarrega a biblioteca sem reiniciar o programa. O $.evalFile da rota /recarregar roda DENTRO de uma funcao e as
    funcoes novas nao ficavam visiveis nas chamadas seguintes (2026-12-05): aqui cada kit_* vai para o $.global."""
    arquivo = (arquivo or os.path.join(KIT, 'ponte', 'host', 'kit.jsx')).replace('\\', '/')
    src = ('var f = new File(%s); f.encoding = "UTF-8"; f.open("r"); var t = f.read(); f.close(); eval(t);'
           'var m = t.match(/function\\s+(kit_\\w+)/g) || [], n = 0, i, nm;'
           'for (i = 0; i < m.length; i++) { nm = m[i].replace(/function\\s+/, ""); $.global[nm] = eval(nm); n++; }'
           '"ok: " + n + " funcoes"') % json.dumps(arquivo)
    return eval_script(app, src)


def _cli(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__); return 0
    cmd, app = argv[0], (argv[1] if len(argv) > 1 else 'pr')
    try:
        if cmd == 'ping':
            r = ping(app)
        elif cmd == 'info':
            r = chamar(app, 'kit_info')
        elif cmd == 'chamar':
            r = chamar(app, argv[2], *[_arg(a) for a in argv[3:]])
        elif cmd == 'eval':
            r = eval_script(app, argv[2])
        elif cmd == 'recarregar':
            r = recarregar(app, argv[2] if len(argv) > 2 else None)
        else:
            print('comando desconhecido:', cmd); return 2
    except PonteErro as e:
        print('ERRO:', e); return 1
    print(json.dumps(r, ensure_ascii=False, indent=1) if not isinstance(r, str) else r)
    return 0


def _arg(a):
    try:
        return json.loads(a)
    except ValueError:
        return a


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    sys.exit(_cli(sys.argv[1:]))
