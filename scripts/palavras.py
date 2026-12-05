"""palavras.py a:b [a:b ...] : lista cada palavra da transcricao entre a e b (segundos do episodio) com inicio-fim.
Atalho de "conferencia.py palavras" (inclui a palavra que comecou antes de a e ainda esta sendo falada, marcada com <).
Rode de dentro de <episodio>/work."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conferencia

if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    for a, b in conferencia._trechos(sys.argv[1:]):
        print(f'== {a}-{b}: ' + conferencia.fmt_palavras(conferencia.palavras_trecho(a, b)))
