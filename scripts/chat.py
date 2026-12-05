"""chat.py — abre o chat (Claude Code no Claude Desktop ou Codex no Codex Desktop, aba Code) JA no episodio, com um pedido
montado a partir do estado real: corte e revisao pedidos, versao de cada corte (versao.py), o que esta rodando e o
PROXIMO PASSO do ESTADO. Usado pelo programa Preparar Cortes e pelo terminal:

  python chat.py claude|codex <pasta do episodio> [--corte IG06] [--pedido "tira a risada"] [--tarefa "..."] [--simular]
    --simular: so mostra o pedido e o link (nao abre nada)

Os links sao feitos pelo modulo unico D:/Kit Cortes/claude_desktop.ps1 (Open-ClaudeDesktop / Open-CodexDesktop).
Os dois apps ENVIAM o pedido sozinhos (testado 2026-12-05): por isso o pedido precisa estar certo antes de abrir."""
import json, os, re, subprocess, sys, time

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KIT, 'scripts'))
MAX = 14000


def _ler(p, enc='utf-8'):
    with open(p, encoding=enc, errors='ignore') as f:
        return f.read()


def secao(txt, titulo):
    m = re.search(r'^## ' + re.escape(titulo) + r'\s*\n(.*?)(?=^## |\Z)', txt, re.S | re.M)
    return m.group(1).strip() if m else ''


def rodando(work):
    """Tarefas do kit em andamento (work/tarefas/*.json com status rodando)."""
    out, pasta = [], os.path.join(work, 'tarefas')
    if os.path.isdir(pasta):
        for f in sorted(os.listdir(pasta)):
            if f.endswith('.json'):
                try:
                    t = json.loads(_ler(os.path.join(pasta, f)))
                except (OSError, ValueError):
                    continue
                if t.get('status') == 'rodando':
                    out.append(f"{t.get('nome')} (desde {time.strftime('%H:%M', time.localtime(t.get('inicio') or 0))})")
    trava = os.path.join(work, '.em_edicao.json')
    if os.path.exists(trava):
        try:
            t = json.loads(_ler(trava, 'utf-8-sig')); out.append(f"sessao do {t.get('agente')} aberta desde {t.get('inicio')}")
        except (OSError, ValueError):
            pass
    return out


def situacao_versoes(work):
    """Linhas do versao.py status (vazio se o episodio ainda nao tem cortes)."""
    if not os.path.exists(os.path.join(work, 'cortes.json')):
        return ''
    velho = os.getcwd()
    try:
        os.chdir(work)
        import versao
        return versao.status()
    except Exception as e:                       # o pedido sai mesmo assim; a IA confere sozinha
        return f'(nao consegui ler as versoes: {e})'
    finally:
        os.chdir(velho)


def situacao_episodio(ep):
    """Perfil do cliente (ep.json "perfil") e o que o midia.py nao conseguiu resolver sozinho."""
    out = []
    try:
        import midia, perfil
        E = midia.ep_json(ep)
        if E.get('perfil'):
            out.append(perfil.resumo(perfil.carregar(E['perfil'])))
        R = midia.detectar(ep)
        avis = R['faltando'] + R['avisos'] + [d['pergunta'] + ' (pergunte ao usuario e grave: midia.py <pasta> --escolha '
                                               + d['chave'] + '=<valor> --gravar)' for d in R['duvidas']]
        if avis:
            out.append('AVISOS DO VIDEO/PROJETO (midia.py): ' + ' | '.join(avis))
    except (Exception, SystemExit) as e:          # o pedido sai mesmo assim
        out.append(f'(nao consegui conferir o video/perfil: {e})')
    return out


COMO_AJUSTAR = (
    "COMO APLICAR UM AJUSTE (os mesmos comandos do programa Preparar Cortes; rode de dentro de work\\): "
    "1) se o corte ja foi montado, ANTES de mudar qualquer coisa: versao.py nova IGxx (guarda a versao atual para comparar); "
    "2) mude os tempos no cortes.json (bordas no silencio real: conferencia.py palavras/silencios/emendas + ouvir.py) "
    "ou, se for SO enquadramento, o x dos pedacos no pr_plan.json; "
    "3) plan_pr.py IGxx (tempos mudaram) ou versao.py marcar IGxx plano (so enquadramento); "
    "4) montar_ponte.py IGxx (Premiere aberto com o projeto do ep.json: cria \"IGxx vN - titulo\", confere e salva; nunca monta por cima); "
    "5) conferir.py IGxx --montado e ouvir.py nas emendas; quadros com see_frames (Edit Link) se ele estiver ligado; "
    "6) versao.py marcar IGxx conferido; 7) ESTADO.md (cole versao.py status --md, PROXIMO PASSO) e uma linha no DIARIO.md com o que mudou e por que. "
    "Nunca renderize; nada de download sem permissao; nao apague sequencias antigas.")


def pedido(ep, corte='', revisao='', agente='claude', tarefa=''):
    ep = os.path.abspath(ep).rstrip('\\/')
    work = os.path.join(ep, 'work')
    est = _ler(os.path.join(work, 'ESTADO.md'), 'utf-8-sig') if os.path.exists(os.path.join(work, 'ESTADO.md')) else ''
    partes = [f"Suas regras de trabalho estao em {KIT}\\claude_papel.md e o manual em {KIT}\\AGENTS.md: leia e siga a risca. "
              f"Episodio: {ep}. Pasta do kit (scripts): {KIT}\\scripts."]
    if tarefa:
        partes.append('TAREFA DO PROGRAMA: ' + tarefa)
    if corte:
        if revisao:
            partes.append(f'PEDIDO DO USUARIO para o {corte}: "{revisao}".')
        elif tarefa:
            partes.append(f'Corte indicado: {corte}.')
        else:
            partes.append(f'O usuario quer trabalhar no {corte}: pergunte o que mudar antes de mexer.')
    elif revisao:
        partes.append(f'PEDIDO DO USUARIO: "{revisao}".')
    v = situacao_versoes(work)
    if v:
        partes.append('VERSAO DE CADA CORTE AGORA (versao.py status): ' + ' | '.join(l.strip() for l in v.splitlines()))
    partes += situacao_episodio(ep)
    r = rodando(work)
    partes.append('RODANDO AGORA NESTE EPISODIO: ' + ('; '.join(r) + '. Nao mexa no que estiver em andamento; espere ou avise o usuario.' if r else 'nada.'))
    prox = secao(est, 'PROXIMO PASSO')
    if prox:
        partes.append('PROXIMO PASSO do work\\ESTADO.md: ' + ' '.join(prox.split()))
    if not tarefa:
        partes.append(COMO_AJUSTAR if corte or revisao else
                      'Faca so o PROXIMO PASSO, atualize ESTADO e DIARIO e PARE para o usuario aprovar.')
    txt = '\n\n'.join(partes)
    return txt[:MAX]


def _ps(comando, env):
    return subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', comando],
                          capture_output=True, text=True, encoding='utf-8', errors='ignore', env=env, creationflags=0x08000000)


def abrir(agente, ep, texto, simular=False):
    """Abre o app (ou so devolve o link com simular). Devolve o link usado."""
    ep = os.path.abspath(ep).rstrip('\\/')
    env = dict(os.environ, KIT_PASTA=ep, KIT_PEDIDO=texto, KIT_CFG=os.path.join(KIT, 'claude_settings.json'), KIT_DIR=KIT)
    mod = ". '%s'; [Console]::OutputEncoding = [Text.Encoding]::UTF8; " % os.path.join(KIT, 'claude_desktop.ps1').replace("'", "''")
    if agente == 'claude':
        link = mod + 'Get-ClaudeDesktopLink -Pasta $env:KIT_PASTA -Pedido $env:KIT_PEDIDO'
        abre = mod + 'Open-ClaudeDesktop -Pasta $env:KIT_PASTA -Pedido $env:KIT_PEDIDO -Configuracao $env:KIT_CFG -PastasExtras $env:KIT_DIR'
    elif agente == 'codex':
        link = mod + 'Get-CodexDesktopLink -Pasta $env:KIT_PASTA -Pedido $env:KIT_PEDIDO'
        abre = mod + 'Open-CodexDesktop -Pasta $env:KIT_PASTA -Pedido $env:KIT_PEDIDO'
    else:
        raise ValueError('agente: claude ou codex')
    r = _ps(link, env)
    if r.returncode:
        raise RuntimeError('nao consegui montar o link: ' + r.stderr.strip()[:300])
    if not simular:
        r2 = _ps(abre, env)
        if r2.returncode:
            raise RuntimeError(f'nao consegui abrir o {agente}: ' + r2.stderr.strip()[:300])
        registrar(ep, agente, texto)
    return r.stdout.strip()


def registrar(ep, agente, texto):
    """Linha no DIARIO: o programa abriu o chat (para o programa e a proxima IA saberem de onde veio o pedido)."""
    d = os.path.join(ep, 'work', 'DIARIO.md')
    if os.path.isdir(os.path.dirname(d)):
        resumo = re.search(r'PEDIDO DO USUARIO[^:]*: "([^"]*)"', texto)
        if resumo:
            motivo = 'com o pedido: ' + resumo.group(1)
        elif re.search(r'^TAREFA DO PROGRAMA: ', texto, re.M):
            motivo = 'para executar a tarefa do programa'
        else:
            motivo = 'para continuar do PROXIMO PASSO'
        with open(d, 'a', encoding='utf-8') as f:
            f.write(f"- {time.strftime('%Y-%m-%d %H:%M')} | (Programa) | Abriu o {'Claude Code' if agente == 'claude' else 'Codex Desktop'}"
                    f" {motivo}. |\n")


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    a = sys.argv[1:]
    def opc(k):
        if k in a:
            i = a.index(k); v = a[i + 1]; del a[i:i + 2]; return v
        return ''
    corte, rev, tarefa = opc('--corte'), opc('--pedido'), opc('--tarefa'); sim = '--simular' in a
    a = [x for x in a if x != '--simular']
    if len(a) < 2:
        sys.exit(__doc__)
    t = pedido(a[1], corte, rev, a[0], tarefa=tarefa)
    lk = abrir(a[0], a[1], t, sim)
    print(t if sim else f'{a[0]} aberto na pasta do episodio. O pedido JA FOI ENVIADO: acompanhe no app ou pelo celular.')
    print('\nlink:', lk[:300] + ('...' if len(lk) > 300 else ''))
