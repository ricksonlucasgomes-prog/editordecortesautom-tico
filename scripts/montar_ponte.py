"""montar_ponte.py IG03 [IG01 ...] [--projeto <.prproj>] [--nome-sufixo " teste"] [--sem-salvar]
Monta no Premiere PELA PONTE KIT (sem Edit Link e sem sessao de IA) e confere lendo a montagem de volta.
Rode de dentro de <episodio>/work. Le pr_plan.json, cortes.json e versoes.json (nome "IGxx vN - titulo").
1. confere que o projeto aberto e o esperado (ep.json "prproj" ou --projeto) — nunca grava em outro projeto;
2. cria ou reaproveita a sequencia da versao a partir de "BASE 9x16";
3. se estiver vazia, importa o video e poe os pedacos em quadros EXATOS, video e audio juntos, ja enquadrados;
   se ja tiver clipes e a montagem nao estiver marcada, confere os clipes existentes para retomar sem duplicar;
4. le de volta: quantidade, continuidade sem buraco, entrada/saida de cada pedaco, audio = video, escala e posicao.
   Com a montagem conferida, salva o projeto, grava o id em seqs.json e marca lote/montado/salvo no versao.py.
Saida: work/conferencia/IGxx_montagem_<marca>.json (o que foi lido de volta)."""
import json, os, sys, time
from fractions import Fraction
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep, midia, ponte, versao
from el_montar import pedacos

ESCALA, Y = 178.0, 960.0


def conferir(lido, pcs, escala=ESCALA):
    """Lista de problemas comparando o que o Premiere tem com o que foi pedido (vazia = montagem certa)."""
    erros = []
    V, A = lido['video'], lido['audio']
    if len(V) != len(pcs):
        erros.append(f'{len(V)} clipes de video para {len(pcs)} pedacos')
    if len(A) != len(V):
        erros.append(f'{len(A)} clipes de audio para {len(V)} de video')
    at = 0
    for i, ((fi, fo, pc), v) in enumerate(zip(pcs, V)):
        if abs(v['ini'] - at) > 0.01:
            erros.append(f'pedaco {i + 1}: comeca no quadro {v["ini"]} (esperado {at}) — buraco ou sobreposicao')
        if abs(v['ent'] - fi) > 0.01 or abs(v['sai'] - fo) > 0.01:
            erros.append(f'pedaco {i + 1}: trecho {v["ent"]}-{v["sai"]} (esperado {fi}-{fo})')
        m = v.get('mov') or {}
        if abs((m.get('escala') or 0) - escala) > 0.05 or abs((m.get('x') or 0) - pc['x']) > 1.0:
            erros.append(f'pedaco {i + 1}: enquadramento {m} (esperado escala {escala:g}, x {pc["x"]})')
        at += fo - fi
    for i, (a, v) in enumerate(zip(A, V)):
        if abs(a['ini'] - v['ini']) > 0.01 or abs(a['fim'] - v['fim']) > 0.01 or abs(a['ent'] - v['ent']) > 0.01:
            erros.append(f'pedaco {i + 1}: audio fora do video ({a["ini"]}-{a["fim"]} x {v["ini"]}-{v["fim"]})')
    return erros


def checar_video(m):
    """Video que o kit sabe montar sozinho (o enquadramento de 178% e para 1920x1080 em fps fixo)."""
    erros = []
    if (m['largura'], m['altura']) != (1920, 1080):
        erros.append(f"o video e {m['largura']}x{m['altura']}; o enquadramento automatico foi feito para 1920x1080")
    if m['fps_variavel']:
        erros.append('o video tem quadros por segundo variaveis; converta para fps fixo antes de montar')
    return erros


def checar_sequencia(s, fps):
    """A sequencia criada a partir da BASE 9x16 tem o fps do video e o tamanho vertical?"""
    erros = []
    if not s.get('fps') or abs(float(s['fps']) - float(fps)) > 0.01:
        erros.append(f"a sequencia esta em {midia.fps_txt(Fraction(str(s.get('fps') or 0)))} quadros/s e o video em {midia.fps_txt(fps)}")
    if (s.get('largura'), s.get('altura')) != (1080, 1920):
        erros.append(f"a sequencia e {s.get('largura')}x{s.get('altura')}, nao 1080x1920")
    return erros


def montar(n, E, projeto, sufixo='', salvar=True, log=print):
    with open('cortes.json', encoding='utf-8') as f:
        C = {c[0]: c for c in json.load(f)}
    sit = versao.situacao(n)
    if sit['plano'] == 'velho':
        raise SystemExit(f'{n}: o pr_plan.json e de outros tempos. Rode plan_pr.py {n} antes.')
    m = midia.sondar(E['src'])
    erros_video = checar_video(m)
    if erros_video:
        raise SystemExit(f'{n}: PAREI — ' + '; '.join(erros_video) + '.')
    fps = Fraction(m['fps'])
    with open('pr_plan.json', encoding='utf-8') as f:
        pcs = pedacos(json.load(f)[n], fps)
    nome = versao.nome_sequencia(n, C[n][1]) + sufixo
    t0 = time.time()
    foto = {s['id']: (s['nome'], s['clipes_v1']) for s in ponte.chamar('pr', 'kit_info')['sequencias']}
    seq = ponte.chamar('pr', 'kit_sequencia', projeto, 'BASE 9x16', nome, sit['montado'] == '-')
    info = {s['id']: s for s in ponte.chamar('pr', 'kit_info')['sequencias']}
    depois = {i: (s['nome'], s['clipes_v1']) for i, s in info.items()}
    mexidas = [f'{foto[i][0]}' for i in foto if i != seq['id'] and depois.get(i) != foto[i]]
    if mexidas or (seq['nova'] and seq['id'] in foto):
        raise SystemExit(f'{n}: PAREI — outra sequencia mudou ao criar "{nome}": {mexidas}. Nao salvei; confira o projeto.')
    retomada = seq['clipes'] > 0
    erros_seq = checar_sequencia(info.get(seq['id']) or {}, fps)
    if erros_seq:
        motivo = '; '.join(erros_seq)
        if retomada:
            raise SystemExit(f'{n}: PAREI — nao da para retomar "{nome}": {motivo}. A sequencia foi preservada.')
        raise SystemExit(f'{n}: PAREI antes de montar — {motivo}. Ajuste a sequencia "BASE 9x16" do projeto '
                         f'(Sequencia > Configuracoes da sequencia) e rode de novo: a sequencia vazia "{nome}" e reaproveitada.')
    if retomada:
        log(f'{n}: conferindo "{nome}" para retomar a montagem')
    else:
        log(f'{n}: sequencia "{nome}" ({"nova" if seq["nova"] else "vazia reaproveitada"})')
        item = ponte.chamar('pr', 'kit_importar', projeto, E['src'])
        r = ponte.chamar('pr', 'kit_montar', projeto, seq['id'], item['id'], [fps.numerator, fps.denominator],
                         [{'fi': fi, 'fo': fo, 'x': pc['x']} for fi, fo, pc in pcs], ESCALA, Y, tempo_s=600)
        log(f'{n}: {r["clipes"]} pedacos, {r["quadros"]} quadros ({r["quadros"] / float(fps):.2f} s)')
    lido = ponte.chamar('pr', 'kit_montagem', seq['id'], fps.numerator, fps.denominator)
    erros = conferir(lido, pcs)
    salvo = salvar and not erros
    if salvo:
        ponte.chamar('pr', 'kit_salvar', projeto)
    m = versao.marca_atual(n)
    os.makedirs('conferencia', exist_ok=True)
    with open(f'conferencia/{n}_montagem_{m}.json', 'w', encoding='utf-8') as f:
        json.dump({'corte': n, 'sequencia': nome, 'id': seq['id'], 'marca': m, 'projeto': projeto, 'salvo': salvo,
                   'erros': erros, 'lido': lido, 'segundos': round(time.time() - t0, 1)}, f, ensure_ascii=False, indent=1)
    if retomada:
        if erros:
            motivo = '; '.join(erros)
            raise SystemExit(f'{n}: PAREI — "{nome}" nao bate com o plano: {motivo}. A sequencia foi preservada.')
        log(f'{n}: montagem retomada na sequencia existente')
    return seq['id'], nome, erros


def main(argv):
    a = list(argv)
    def opc(k, padrao=None):
        if k in a:
            i = a.index(k); v = a[i + 1]; del a[i:i + 2]; return v
        return padrao
    projeto = opc('--projeto'); sufixo = opc('--nome-sufixo', ''); salvar = '--sem-salvar' not in a
    a = [x for x in a if x != '--sem-salvar']
    E = ep.load()
    ponte.recarregar('pr')                 # a biblioteca da pasta do kit (a copia instalada na extensao pode ser mais velha)
    projeto = projeto or (E['epDir'] + E['prproj'] if E.get('prproj') else None)
    if not projeto:
        sys.exit('defina "prproj" no ep.json ou passe --projeto')
    projeto = os.path.normpath(projeto)
    teste = os.path.normcase(projeto) != os.path.normcase(os.path.normpath(E['epDir'] + E.get('prproj', '')))
    falhou = False
    for n in a:
        sid, nome, erros = montar(n, E, projeto, sufixo, salvar)
        if erros:
            falhou = True; print(f'{n}: MONTAGEM COM PROBLEMA:\n  ' + '\n  '.join(erros))
        else:
            print(f'{n}: montagem conferida (quadros, audio, enquadramento){" e salva" if salvar else ""}: {nome}')
            if not teste:                       # so o projeto oficial atualiza seqs.json e a versao
                S = {}
                if os.path.exists('seqs.json'):
                    with open('seqs.json', encoding='utf-8') as f:
                        S = json.load(f)
                S[n] = sid
                with open('seqs.json.tmp', 'w', encoding='utf-8') as f:
                    json.dump(S, f, ensure_ascii=False, indent=1)
                os.replace('seqs.json.tmp', 'seqs.json')
                etapas = ['lote', 'montado']
                if salvar:
                    etapas.append('salvo')
                versao.marcar_etapas(n, etapas)
    return 1 if falhou else 0


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    sys.exit(main(sys.argv[1:]))
