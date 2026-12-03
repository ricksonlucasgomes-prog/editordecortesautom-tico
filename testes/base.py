"""Ajudas dos testes: episodio falso numa pasta temporaria e o painel carregado como modulo."""
import os, runpy, shutil, tempfile, json

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = r'C:\Users\ricks\AppData\Local\Programs\Python\Python312\python.exe'

ESTADO = """# ESTADO DA EDICAO - Episodio Teste
Atualizado: 2026-12-03 07:00

## Onde paramos
Etapa do FLUXO: 2 - cortes montados.

## PROXIMO PASSO
Aguardando o usuario aprovar os cortes.

## Cortes
| Corte | Titulo | Trecho (ep) | Duracao | Premiere | After | B-roll | QA | Render |
|---|---|---|---|---|---|---|---|---|
| IG01 | Primeiro corte | 1:00-2:00 | 48,0 s | montado, aguardando aprovacao | - | - | - | - |
| IG02 | Segundo "corte" (teste) | 3:00-4:00 | 50,0 s | APROVADO (2026-12-01) | comp pronta | - | - | - |
"""

def painel():
    return runpy.run_path(os.path.join(KIT, 'painel', 'painel_todos.py'), run_name='teste')

class Episodio:
    """Cria <tmp>/Episodio Teste/ com work/ESTADO.md, DIARIO.md, ep.json e cortes.json."""
    def __init__(self):
        self.raiz = tempfile.mkdtemp(prefix='kit_teste_')
        self.ep = os.path.join(self.raiz, 'Episódio Teste')
        self.work = os.path.join(self.ep, 'work')
        os.makedirs(os.path.join(self.work, 'motion'))
        self.escreve('work/ESTADO.md', ESTADO)
        self.escreve('work/DIARIO.md', '# DIARIO\n')
        self.escreve('work/ep.json', json.dumps({'source': 'video.mp4'}))
        self.escreve('work/cortes.json', json.dumps([['IG01', 'Primeiro', [[1, 2]]], ['IG02', 'Segundo', [[3, 4]]]]))

    def escreve(self, rel, txt):
        p = os.path.join(self.ep, *rel.split('/'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(txt)
        return p

    def le(self, rel):
        with open(os.path.join(self.ep, *rel.split('/')), encoding='utf-8') as f:
            return f.read()

    def apaga(self):
        shutil.rmtree(self.raiz, ignore_errors=True)
