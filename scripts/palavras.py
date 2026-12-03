"""palavras.py a:b [a:b ...] : lista cada palavra do work/ep_words.json entre a e b (segundos do episodio) com inicio-fim.
Serve para achar as bordas exatas dos cortes. Rode de dentro de <episodio>/work (ou pelo Painel: "Ouvir um trecho")."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ep

def trecho(W, a, b):
    return '  '.join(f"{w['w']}({w['t']:.2f}-{w['e']:.2f})" for w in W if a <= w['t'] <= b)

if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    W = ep.read_words('ep_words.json')
    for arg in sys.argv[1:]:
        a, b = map(float, arg.split(':'))
        print(f'== {a}-{b}: ' + trecho(W, a, b))
