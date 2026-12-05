"""Recebe pastas arrastadas do Explorador do Windows para uma janela Tk."""

import ctypes
from ctypes import wintypes
import os


class SoltarPasta:
    def __init__(self, janela, receber):
        self.janela = janela
        self.receber = receber
        self.hwnd = None
        if os.name != 'nt':
            return

        self.shell = ctypes.WinDLL('shell32')
        self.controls = ctypes.WinDLL('comctl32')
        user = ctypes.WinDLL('user32')
        tamanho_ptr = ctypes.c_size_t
        retorno = ctypes.c_ssize_t
        proc = ctypes.WINFUNCTYPE(retorno, wintypes.HWND, wintypes.UINT, wintypes.WPARAM,
                                  wintypes.LPARAM, tamanho_ptr, tamanho_ptr)
        self.callback = proc(self.mensagem)
        user.GetAncestor.argtypes = (wintypes.HWND, wintypes.UINT)
        user.GetAncestor.restype = wintypes.HWND
        self.controls.SetWindowSubclass.argtypes = (wintypes.HWND, proc, tamanho_ptr, tamanho_ptr)
        self.controls.RemoveWindowSubclass.argtypes = (wintypes.HWND, proc, tamanho_ptr)
        self.controls.DefSubclassProc.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
        self.controls.DefSubclassProc.restype = retorno
        self.shell.DragAcceptFiles.argtypes = (wintypes.HWND, wintypes.BOOL)
        self.shell.DragAcceptFiles.restype = None
        self.shell.DragQueryFileW.argtypes = (wintypes.HANDLE, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT)
        self.shell.DragQueryFileW.restype = wintypes.UINT
        self.shell.DragFinish.argtypes = (wintypes.HANDLE,)
        self.shell.DragFinish.restype = None

        hwnd = user.GetAncestor(janela.winfo_id(), 2)  # GA_ROOT: janela externa criada pelo Tk
        if hwnd and self.controls.SetWindowSubclass(hwnd, self.callback, 1, 0):
            self.hwnd = hwnd
            self.shell.DragAcceptFiles(hwnd, True)
            janela.bind('<Destroy>', self.ao_fechar, add='+')

    def mensagem(self, hwnd, msg, wparam, lparam, _id, _dados):
        if msg != 0x0233:  # WM_DROPFILES
            return self.controls.DefSubclassProc(hwnd, msg, wparam, lparam)
        try:
            arquivos = []
            consulta = self.shell.DragQueryFileW
            for i in range(consulta(wparam, 0xFFFFFFFF, None, 0)):
                caminho = ctypes.create_unicode_buffer(consulta(wparam, i, None, 0) + 1)
                consulta(wparam, i, caminho, len(caminho))
                arquivos.append(caminho.value)
            self.janela.after_idle(self.receber, arquivos)
        finally:
            self.shell.DragFinish(wparam)
        return 0

    def ao_fechar(self, evento):
        if evento.widget == self.janela and self.hwnd:
            self.shell.DragAcceptFiles(self.hwnd, False)
            self.controls.RemoveWindowSubclass(self.hwnd, self.callback, 1)
            self.hwnd = None
