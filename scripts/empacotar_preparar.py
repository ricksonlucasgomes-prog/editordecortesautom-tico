"""Gera "Preparar Cortes.exe" na raiz do kit (PyInstaller, --onefile, sem console).

Uso: python scripts/empacotar_preparar.py
O .exe guarda a pasta do kit onde foi gerado (kit_gravado.txt) para abrir mesmo copiado para outro lugar.
Só precisa gerar de novo se mudar o lancador_preparar.py: a janela é lida da pasta do kit (decisão 0007).
"""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

KIT = Path(__file__).resolve().parent.parent
NOME = 'Preparar Cortes'


def comando(kit, obra):
    # PyInstaller: --add-data e --icon são relativos ao --specpath, por isso tudo vai absoluto.
    return [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--onefile', '--noconsole', '--name', NOME,
            '--icon', str(kit / 'painel' / 'painel_icone.ico'),
            '--add-data', f'{obra / "kit_gravado.txt"};.',
            '--distpath', str(kit), '--workpath', str(obra / 'build'), '--specpath', str(obra),
            str(kit / 'scripts' / 'lancador_preparar.py')]


def main():
    obra = Path(tempfile.mkdtemp(prefix='kit_empacotar_'))
    try:
        (obra / 'kit_gravado.txt').write_text(str(KIT), encoding='utf-8')
        r = subprocess.run(comando(KIT, obra))
    finally:
        shutil.rmtree(obra, ignore_errors=True)
    if r.returncode:
        print('O empacotamento falhou.')
        return r.returncode
    print(f'Pronto: {KIT / (NOME + ".exe")}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
