"""Preparar Cortes.exe: acha a pasta do kit e o Python 3.12 e abre a janela do kit.

O .exe não leva a janela dentro dele. Ele roda scripts/janela_preparar.py da pasta do kit com o Python
de verdade, porque o preparo dispara outros scripts (transcrição, ffmpeg, numpy) que precisam dele.
Mudar o código da janela vale sem gerar o .exe de novo (decisão 0007).

Uso: "Preparar Cortes.exe" [pasta do episódio]   (arrastar a pasta sobre o .exe também funciona)
     python lancador_preparar.py --simular [pasta]   mostra o que abriria, sem abrir
Onde procura o kit: KIT_CORTES → pasta do .exe e as de cima → pasta gravada ao empacotar → D:\\Kit Cortes.
Onde procura o Python: KIT_PYTHONW → %LOCALAPPDATA%\\Programs\\Python\\Python312\\pythonw.exe → pythonw no PATH.
"""

import os
from pathlib import Path
import shutil
import subprocess
import sys

KIT_PADRAO = r'D:\Kit Cortes'
JANELA = Path('scripts', 'janela_preparar.py')
GRAVADO = 'kit_gravado.txt'


def ler_gravado():
    pasta = getattr(sys, '_MEIPASS', None)
    if not pasta:
        return None
    try:
        return Path(pasta, GRAVADO).read_text(encoding='utf-8').strip() or None
    except OSError:
        return None


def achar_kit(exe, env, gravado=None):
    exe = Path(os.path.abspath(exe))
    candidatos = [env.get('KIT_CORTES'), *exe.parents, gravado or ler_gravado(), KIT_PADRAO]
    for pasta in candidatos:
        if pasta and Path(pasta, JANELA).is_file():
            return Path(os.path.abspath(pasta))
    return None


def achar_python(env):
    candidatos = [env.get('KIT_PYTHONW')]
    if env.get('LOCALAPPDATA'):
        candidatos.append(Path(env['LOCALAPPDATA'], 'Programs', 'Python', 'Python312', 'pythonw.exe'))
    candidatos.append(shutil.which('pythonw'))
    for python in candidatos:
        if python and Path(python).is_file():
            return Path(python)
    return None


def avisar(texto):
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, texto, 'Preparar Cortes', 0x10)
    except (AttributeError, OSError):
        print(texto, file=sys.stderr)


def main(argv):
    simular = '--simular' in argv
    args = [a for a in argv if a != '--simular']
    exe = sys.executable if getattr(sys, 'frozen', False) else __file__
    kit = achar_kit(exe, os.environ)
    if not kit:
        avisar('Não encontrei a pasta do Kit Cortes. Deixe o programa dentro da pasta do kit '
               f'ou confira se ela continua em {KIT_PADRAO}.')
        return 1
    python = achar_python(os.environ)
    if not python:
        avisar('Não encontrei o Python 3.12 do Kit Cortes. Ele precisa estar instalado neste computador.')
        return 1
    cmd = [str(python), str(kit / JANELA), *args]
    if simular:
        print(f'kit={kit}')
        print('\n'.join(cmd))
        return 0
    # O .exe sem console repassava um estado de janela que fazia a janela nascer minimizada e sem desenhar.
    info = subprocess.STARTUPINFO()
    info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = 1  # SW_SHOWNORMAL
    try:
        subprocess.Popen(cmd, cwd=kit / 'scripts', close_fds=True, startupinfo=info)
    except OSError as exc:
        avisar(f'Não consegui abrir a janela do Preparar Cortes. {exc}')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
