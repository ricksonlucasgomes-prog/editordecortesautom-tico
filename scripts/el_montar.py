"""el_montar.py <id do video no projeto> IG01 [IG02 ...] : gera work/el_batch_IGxx.json para o Edit Link add_to_timeline_batch.
Tempos em QUADROS exatos do fps do video (lido do proprio video: 29,97, 30, 60...) + 1/4 de quadro, para o Premiere nao deixar
buracos de 1 quadro. Le pr_plan.json (plan_pr.py) e seqs.json ({"IG01": "<id da sequencia>", ...}). Rode de dentro de <episodio>/work.
Protecoes (versao.py): PARA se o pr_plan for de outros tempos (rode plan_pr.py de novo) e se o corte ja foi montado nesta
versao (montar de novo na mesma sequencia DUPLICA os clipes; para refazer use uma sequencia vazia e --forcar).
Marca a etapa "lote". Depois de montar e enquadrar: list_sequence_tracks (quantidade de clipes = a que este script mostra,
escala, sem buraco), save_project e "versao.py marcar IGxx montado" e "... salvo"."""
import json, os, subprocess, sys
from fractions import Fraction
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep, versao

def fps_do_video(src):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate',
                        '-of', 'default=nw=1:nk=1', src], capture_output=True, text=True, encoding='utf-8').stdout.strip()
    return Fraction(r)

def pedacos(plano, fps):
    """[(quadro de entrada, quadro de saida, pedaco)] sem os pedacos de menos de 2 quadros."""
    out = []
    for pc in plano:
        fi, fo = round(pc['in'] * fps), round(pc['out'] * fps)
        if fo - fi >= 2:
            out.append((fi, fo, pc))
    return out

def batch(plano, fps, item):
    q = Fraction(1, 4) / fps; clips, at = [], 0
    for fi, fo, _ in pedacos(plano, fps):
        clips.append({'projectItemId': item, 'trackIndex': 0, 'time': round(float(at / fps + q), 5),
                      'sourceInPoint': round(float(fi / fps + q), 5), 'sourceOutPoint': round(float(fo / fps + q), 5)})
        at += fo - fi
    return clips, float(at / fps)

def checar(n, forcar=False):
    """Motivo para NAO montar (texto) ou '' se pode."""
    sit = versao.situacao(n)
    if sit['plano'] == 'velho':
        return f'{n}: o pr_plan.json e de OUTROS tempos (o cortes.json mudou depois). Rode plan_pr.py {n} antes.'
    if sit['montado'] == 'ok' and not forcar:
        return (f'{n}: ja foi montado nesta versao (versao.py status). Montar de novo na mesma sequencia duplica os clipes. '
                f'Para refazer: sequencia vazia nova e --forcar.')
    return ''


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--forcar']; forcar = '--forcar' in sys.argv
    item, cortes = args[0], args[1:]
    E = ep.load(); fps = fps_do_video(E['src'])
    P = json.load(open('pr_plan.json', encoding='utf-8')); S = json.load(open('seqs.json', encoding='utf-8'))
    for n in cortes:
        motivo = checar(n, forcar)
        if motivo:
            print('PAREI ' + motivo); continue
        if versao.situacao(n)['plano'] == '-':
            print(f'  aviso {n}: o plano nao tem marca de versao (episodio antigo?). Confira se o pr_plan.json e destes tempos.')
        clips, dur = batch(P[n], fps, item)
        json.dump({'sequenceId': S[n], 'clips': clips}, open(f'el_batch_{n}.json', 'w'))
        versao.marcar(n, 'lote')
        print(n, len(clips), 'clipes', round(dur, 2), 's', f'({float(fps):.3f} fps)', '-> sequencia', S[n])
