"""edit_link.py — fala DIRETO com o painel Edit Link aberto no Premiere, sem passar por uma sessao de IA.
O Edit Link (brainstorm.academy) roda dentro do Premiere um servidor local (127.0.0.1) que entende o protocolo MCP.
O proprio conector dele para o Claude e so um repassador: le %APPDATA%/Plugins Brainstorm/Edit Link/connection.json
(porta + chave local) e manda os pedidos para http://127.0.0.1:<porta>/mcp. Este cliente faz o mesmo.
A chave fica onde o Edit Link a guarda; nunca e copiada, gravada nem impressa.

  python edit_link.py ping                         -> o painel esta ligado? versao
  python edit_link.py ferramenta list_sequences    -> chama uma ferramenta (argumentos em JSON no 3o parametro)
  python edit_link.py acao list_sequence_tracks '{"sequenceId": "..."}'   -> uma acao do catalogo (invoke_tool)
Uso em Python:  import edit_link; edit_link.acao('add_to_timeline_batch', {...})
Acoes que apagam (delete_sequence, remove_from_timeline) pedem permissao no painel do Edit Link: avise o usuario."""
import json, os, sys, urllib.error, urllib.request

PASTA = os.path.join(os.environ.get('APPDATA', ''), 'Plugins Brainstorm', 'Edit Link')
CLIENTE = 'Kit Cortes'


class EditLinkErro(Exception):
    pass


class _Sessao:
    id = ''
    pronta = False


def _conexao():
    try:
        c = json.load(open(os.path.join(PASTA, 'connection.json'), encoding='utf-8'))
        if isinstance(c.get('port'), int) and isinstance(c.get('token'), str):
            return c
    except (OSError, ValueError):
        pass
    raise EditLinkErro('O Premiere nao esta conectado: abra o Premiere e o painel Edit Link (Janela > Extensoes > Edit Link).')


def _post(msg, timeout=300):
    c = _conexao()
    h = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream',
         'Authorization': 'Bearer ' + c['token'], 'X-Brainstorm-Client': CLIENTE}
    if _Sessao.id:
        h['Mcp-Session-Id'] = _Sessao.id
    req = urllib.request.Request('http://127.0.0.1:%d/mcp' % c['port'], data=json.dumps(msg).encode('utf-8'), headers=h, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            sid = r.headers.get('mcp-session-id')
            if sid:
                _Sessao.id = sid
            if r.status == 202:
                return None
            txt = r.read().decode('utf-8')
    except urllib.error.HTTPError as e:
        raise EditLinkErro('o Edit Link recusou (%s): %s' % (e.code, e.read().decode('utf-8', 'ignore')[:300]))
    except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
        raise EditLinkErro('o painel Edit Link nao respondeu (Premiere fechado ou painel fechado): %s' % getattr(e, 'reason', e))
    if not txt.strip():
        return None
    if txt.lstrip().startswith('{'):
        return json.loads(txt)
    for linha in txt.splitlines():                      # resposta em fluxo (text/event-stream): "data: {...}"
        if linha.startswith('data:'):
            d = json.loads(linha[5:].strip())
            if 'result' in d or 'error' in d:
                return d
    return None


_n = [0]


def _rpc(metodo, params=None, timeout=300):
    _n[0] += 1
    r = _post({'jsonrpc': '2.0', 'id': _n[0], 'method': metodo, 'params': params or {}}, timeout)
    if r is None:
        raise EditLinkErro('resposta vazia do Edit Link')
    if 'error' in r:
        raise EditLinkErro(r['error'].get('message', str(r['error'])))
    return r['result']


def iniciar():
    if _Sessao.pronta:
        return
    res = _rpc('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {},
                              'clientInfo': {'name': 'kit-cortes', 'version': '0.1'}})
    _post({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
    _Sessao.pronta = True
    return res


def ferramenta(nome, args=None, timeout=300):
    """Chama uma ferramenta do Edit Link e devolve o resultado ja lido (JSON quando for JSON)."""
    iniciar()
    r = _rpc('tools/call', {'name': nome, 'arguments': args or {}}, timeout)
    textos = [c.get('text', '') for c in r.get('content', []) if c.get('type') == 'text']
    txt = '\n'.join(textos)
    try:
        dados = json.loads(txt)
    except ValueError:
        dados = txt
    if r.get('isError'):
        raise EditLinkErro(txt[:500])
    if isinstance(dados, dict) and dados.get('success') is False:
        raise EditLinkErro(dados.get('error') or dados.get('message') or txt[:500])
    return dados


def acao(nome, args=None, timeout=300):
    """Uma acao do catalogo de ~280 do Edit Link (add_to_timeline_batch, set_clip_properties_batch, save_project...)."""
    return ferramenta('invoke_tool', {'name': nome, 'arguments': args or {}}, timeout)


def ligado():
    try:
        ferramenta('verify_premiere_connection', {'launchIfNeeded': False}, 20)
        return True
    except EditLinkErro:
        return False


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    a = sys.argv[1:]
    try:
        if not a or a[0] == 'ping':
            r = ferramenta('verify_premiere_connection', {'launchIfNeeded': False}, 30)
        elif a[0] == 'ferramenta':
            r = ferramenta(a[1], json.loads(a[2]) if len(a) > 2 else {})
        elif a[0] == 'acao':
            r = acao(a[1], json.loads(a[2]) if len(a) > 2 else {})
        else:
            print(__doc__); sys.exit(2)
    except EditLinkErro as e:
        print('ERRO:', e); sys.exit(1)
    print(json.dumps(r, ensure_ascii=False, indent=1) if not isinstance(r, str) else r)
