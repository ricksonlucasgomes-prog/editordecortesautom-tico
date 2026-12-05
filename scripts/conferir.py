"""PASSO 1d — conferir.py IG01[,IG02] [--montado] : junta os trechos do corte, transcreve e grava o texto para LER.
LEIA o texto: nao pode ter palavra comida, pergunta do apresentador pela metade nem resto de outra frase.

  sem --montado: trechos do cortes.json (a SELECAO) -> work/IGxx_chk.txt. Serve para julgar contexto, inicio e conclusao.
                 Se tiver problema, ajuste cortes_bruto.json, rode refina.py e confira de novo.
  --montado:     pedacos do pr_plan.json em quadros, exatamente como o el_montar.py poe na sequencia (ja sem as pausas,
                 com as emendas novas) -> work/conferencia/IGxx_montado_<marca>.txt: o texto por FRASE (tempo no corte),
                 a 1a e a ultima frase e CADA emenda ouvida sozinha (1,5 s antes e depois). Rode depois do plan_pr.py.
                 O reconhecedor as vezes inventa um final curto ("E e isso ai.", "Obrigado.") num trecho curto, ou troca
                 uma palavra no 1o segundo ("receba" por "recebo"): confirme com ouvir.py antes de mexer.
                 Depois disso ainda vale transcrever a sequencia salva no Premiere (transcribe_sequence) e ver os quadros.
A <marca> e a dos tempos atuais do corte (versao.py): uma conferencia de outra versao nunca vale para esta."""
import json, subprocess, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep, versao
import re
# finais que o reconhecedor inventa num trecho curto (despedida de video do YouTube); so saem se forem o ULTIMO pedaco
INVENTADO = re.compile(r'(?i)inscrev|sininho|curt(ir|a)|tchau|at[eé] mais|pr[oó]ximo v[ií]deo|v[ií]deo de hoje|valeu|obrigad|beijos|'
                       r'^e a[ií]\W*$|^e a gente vai ver|^e n[aã]o [eé] isso')


def juntar(trechos, src, wav, faixa=0):
    ins, cat = [], ''
    for i, (a, b) in enumerate(trechos):
        ins += ['-ss', f'{a:.3f}', '-t', f'{b - a:.3f}', '-i', src]; cat += f'[{i}:a:{faixa}]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', f'{cat}concat=n={len(trechos)}:v=0:a=1,apad=pad_dur=2',
                    '-ac', '1', '-ar', '16000', wav], check=True)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    E = ep.load()
    C = {c[0]: c for c in json.load(open('cortes.json', encoding='utf-8'))}
    montado = '--montado' in sys.argv
    alvo = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not alvo:
        sys.exit(__doc__)
    for n in alvo[0].split(','):
        marca = versao.marca_atual(n); v = versao.carregar().get(n, {}).get('versao', 1)
        if montado:
            from el_montar import fps_do_video, pedacos
            sit = versao.situacao(n)
            if sit['plano'] == 'velho':
                sys.exit(f'{n}: o pr_plan.json e de OUTROS tempos (cortes.json mudou depois). Rode plan_pr.py {n} antes.')
            fps = fps_do_video(E['src'])
            pcs = pedacos(json.load(open('pr_plan.json', encoding='utf-8'))[n], fps)
            trechos = [(float(fi / fps), float(fo / fps)) for fi, fo, _ in pcs]
            os.makedirs('conferencia', exist_ok=True); base = f'conferencia/{n}_montado_{marca}'
        else:
            trechos = C[n][2]; base = f'{n}_chk'
        juntar(trechos, E['src'], base + '.wav', int((E.get('escolhas') or {}).get('audio') or 0))
        dur = sum(b - a for a, b in trechos)
        cab = f'# {n} v{v} - marca dos tempos {marca} - {"MONTADO (pedacos do pr_plan, em quadros)" if montado else "selecao (cortes.json)"} - {dur:.1f} s'
        if montado:
            # por FRASE (mais fiel) e cada emenda ouvida SOZINHA (1,5 s antes e depois), como o ouvir.py
            F = ep.whisper_frases(base + '.wav', base + '.srt', E['whisperModel'])
            F = [f for f in F if f[0] < dur - 0.05]                        # o silencio de sobra no fim nao e do corte
            linhas = [cab] + [f'  {a:6.2f} {t}' for a, b, t in F]
            linhas += ['', f'PRIMEIRA FRASE: {F[0][2] if F else ""}', f'ULTIMA FRASE:   {F[-1][2] if F else ""}', '',
                       'EMENDAS (tempo no corte | o que se ouve 1,5 s antes e depois, transcrito sozinho):']
            at = 0.0
            for i in range(1, len(trechos)):
                at += trechos[i - 1][1] - trechos[i - 1][0]
                if abs(trechos[i - 1][1] - trechos[i][0]) > 0.02:          # troca de camera com audio continuo nao e emenda
                    a0 = max(0.0, at - 1.5); tmp = base + '_e.wav'
                    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{a0:.3f}', '-t', '3', '-i', base + '.wav',
                                    '-af', 'apad=pad_dur=1.5', tmp], check=True)
                    fe = ep.whisper_frases(tmp, base + '_e.srt', E['whisperModel'])
                    fe = [f for f in fe if f[0] < min(2.95, dur - a0 - 0.05) and not f[2].startswith('[')]  # tira enchimento e [SOM]
                    while fe and INVENTADO.search(fe[-1][2]) and len(fe[-1][2]) < 60:   # fim inventado no silencio
                        fe.pop()
                    linhas.append(f'  {at:6.2f} s  | ' + ' / '.join(t for _, _, t in fe))
            for x in (base + '_e.wav', base + '_e.srt', base + '.srt'):
                if os.path.exists(x):
                    os.remove(x)
        else:
            if os.path.exists(base + '.json'):
                os.remove(base + '.json')
            ep.whisper(base + '.wav', base + '.json', E['whisperModel'])
            W = ep.read_words(base + '.json')
            linhas = [cab, ' '.join(w['w'] for w in W)]
        out = '\n'.join(linhas) + '\n'
        open(base + '.txt', 'w', encoding='utf-8').write(out)
        try:
            os.remove(base + '.wav')                                   # o audio de conferencia e descartavel
        except OSError:
            pass
        print(f'== {base}.txt\n{out}')
