import ctypes
import time
import unicodedata
from ctypes import wintypes

import pyautogui


class WordController:
    """Acoes de ditado e comandos de teclado para o Microsoft Word."""

    PUNCTUATION = {
        "ponto de interrogacao": "? ",
        "ponto de exclamacao": "! ",
        "ponto e virgula": "; ",
        "ponto paragrafo": ".\r\n",
        "novo paragrafo": "\r\n",
        "nova linha": "\r\n",
        "virgula": ", ",
        "ponto final": ". ",
        "ponto": ". ",
        "dois pontos": ": ",
    }

    VOICE_COMMANDS = {
        "salvar documento": ("hotkey", ("ctrl", "b"), "Salvar documento"),
        "salvar": ("hotkey", ("ctrl", "b"), "Salvar documento"),
        "fechar word": ("hotkey", ("alt", "f4"), "Fechar Word"),
        "fechar documento": ("hotkey", ("alt", "f4"), "Fechar Word"),
        "enter": ("press", ("enter",), "Enter"),
        "tecla enter": ("press", ("enter",), "Enter"),
        "pressionar enter": ("press", ("enter",), "Enter"),
        "novo paragrafo": ("press", ("enter",), "Novo paragrafo"),
        "nova linha": ("hotkey", ("shift", "enter"), "Nova linha"),
        "desfazer": ("hotkey", ("ctrl", "z"), "Desfazer"),
        "refazer": ("hotkey", ("ctrl", "y"), "Refazer"),
        "copiar": ("hotkey", ("ctrl", "c"), "Copiar"),
        "recortar": ("hotkey", ("ctrl", "x"), "Recortar"),
        "colar": ("hotkey", ("ctrl", "v"), "Colar"),
        "selecionar tudo": ("hotkey", ("ctrl", "a"), "Selecionar tudo"),
        "imprimir": ("hotkey", ("ctrl", "p"), "Imprimir"),
        "substituir": ("hotkey", ("ctrl", "u"), "Substituir"),
        "proximo": ("press", ("tab",), "Tab"),
        "tecla tab": ("press", ("tab",), "Tab"),
        "negrito": ("hotkey", ("ctrl", "n"), "Alternar negrito"),
        "italico": ("hotkey", ("ctrl", "i"), "Alternar italico"),
        "sublinhado": ("hotkey", ("ctrl", "s"), "Alternar sublinhado"),
    }

    def __init__(self):
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.1

    @staticmethod
    def _normalize_command(text):
        normalized = unicodedata.normalize("NFD", text.strip().lower())
        normalized = "".join(
            c for c in normalized if unicodedata.category(c) != "Mn"
        )
        return " ".join(normalized.split())

    @classmethod
    def _format_dictation(cls, text):
        """Converte comandos falados e normaliza a pontuacao do ditado."""
        import re

        formatted = text.strip()
        paragraph_marker = "__GESTUOS_PARAGRAPH_BREAK__"
        replacements = [
            ("ponto de interrogação", "?"), ("ponto de interrogacao", "?"),
            ("ponto de exclamação", "!"), ("ponto de exclamacao", "!"),
            ("ponto e vírgula", ";"), ("ponto e virgula", ";"),
            ("ponto parágrafo", "." + paragraph_marker),
            ("ponto paragrafo", "." + paragraph_marker),
            ("ponto final", "."), ("dois pontos", ":"),
            ("abre parênteses", "("), ("abre parenteses", "("),
            ("fecha parênteses", ")"), ("fecha parenteses", ")"),
            ("vírgula", ","), ("virgula", ","),
            ("novo parágrafo", paragraph_marker),
            ("novo paragrafo", paragraph_marker),
            ("nova linha", paragraph_marker), ("ponto", "."),
        ]

        for phrase, symbol in sorted(replacements, key=lambda item: len(item[0]), reverse=True):
            formatted = re.sub(
                rf"(?<!\w){re.escape(phrase)}(?!\w)",
                lambda _match, value=symbol: value,
                formatted,
                flags=re.IGNORECASE,
            )
        normalized = formatted

        # Corrige espacos em torno de sinais e parenteses.
        normalized = re.sub(r"\s+([,.;:!?])", r"\1", normalized)
        normalized = re.sub(r"\(\s+", "(", normalized)
        normalized = re.sub(r"\s+\)", ")", normalized)
        normalized = re.sub(r"([,;:!?])(?=\S)", r"\1 ", normalized)
        normalized = re.sub(r"\.(?=\S)", ". ", normalized)
        normalized = re.sub(r"[ \t]{2,}", " ", normalized)

        # A quebra e inserida como CRLF, formato esperado pelo Word/Windows.
        normalized = re.sub(
            r" *" + re.escape(paragraph_marker) + r" *",
            "\r\n",
            normalized,
        )
        return normalized.strip(" \t")

    @staticmethod
    def _set_windows_clipboard_unicode(text):
        """Grava texto Unicode no clipboard usando a API nativa do Windows."""
        if not hasattr(ctypes, "windll"):
            raise OSError("A colagem via API Win32 esta disponivel somente no Windows.")

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

        user32.OpenClipboard.argtypes = [wintypes.HWND]
        user32.OpenClipboard.restype = wintypes.BOOL
        user32.EmptyClipboard.argtypes = []
        user32.EmptyClipboard.restype = wintypes.BOOL
        user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
        user32.SetClipboardData.restype = wintypes.HANDLE
        user32.CloseClipboard.argtypes = []
        user32.CloseClipboard.restype = wintypes.BOOL

        kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
        kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
        kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
        kernel32.GlobalLock.restype = ctypes.c_void_p
        kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
        kernel32.GlobalUnlock.restype = wintypes.BOOL
        kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]
        kernel32.GlobalFree.restype = wintypes.HGLOBAL

        CF_UNICODETEXT = 13
        GMEM_MOVEABLE = 0x0002
        buffer = ctypes.create_unicode_buffer(text)
        size = ctypes.sizeof(buffer)

        memory_handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, size)
        if not memory_handle:
            raise ctypes.WinError(ctypes.get_last_error())

        clipboard_open = False
        ownership_transferred = False
        try:
            memory_pointer = kernel32.GlobalLock(memory_handle)
            if not memory_pointer:
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                ctypes.memmove(memory_pointer, ctypes.addressof(buffer), size)
            finally:
                kernel32.GlobalUnlock(memory_handle)

            # O clipboard pode estar ocupado temporariamente por outro processo.
            for _ in range(10):
                if user32.OpenClipboard(None):
                    clipboard_open = True
                    break
                time.sleep(0.05)
            if not clipboard_open:
                raise ctypes.WinError(ctypes.get_last_error())

            if not user32.EmptyClipboard():
                raise ctypes.WinError(ctypes.get_last_error())
            if not user32.SetClipboardData(CF_UNICODETEXT, memory_handle):
                raise ctypes.WinError(ctypes.get_last_error())

            # O Windows assume a propriedade da memoria apos SetClipboardData.
            ownership_transferred = True
        finally:
            if clipboard_open:
                user32.CloseClipboard()
            if not ownership_transferred:
                kernel32.GlobalFree(memory_handle)

    @classmethod
    def _paste_unicode(cls, text):
        cls._set_windows_clipboard_unicode(text)
        time.sleep(0.15)
        pyautogui.hotkey("ctrl", "v")

    def insert_dictation(self, text):
        if not text or not text.strip():
            return {
                "success": False,
                "message": "Nenhum texto foi reconhecido; nada foi inserido."
            }
        try:
            formatted = self._format_dictation(text)

            # Insere cada trecho separadamente e usa a tecla Enter do Word
            # para criar o paragrafo. Isso evita depender de como o Word
            # interpreta CRLF recebido pelo clipboard.
            parts = formatted.split("\r\n")
            for index, part in enumerate(parts):
                if part:
                    self._paste_unicode(part)
                if index < len(parts) - 1:
                    pyautogui.press("enter")

            return {"success": True, "message": f"Texto inserido no Word: {formatted}"}
        except Exception as error:
            return {
                "success": False,
                "message": f"Nao foi possivel inserir o texto: {error}"
            }

    def execute_voice_command(self, spoken_command):
        """Executa somente comandos cadastrados; nunca cola fala desconhecida."""
        if not spoken_command or not spoken_command.strip():
            return {
                "success": False,
                "message": "Nenhum comando de voz foi reconhecido."
            }

        command_text = self._normalize_command(spoken_command)
        command = self.VOICE_COMMANDS.get(command_text)
        if command is None:
            return {
                "success": False,
                "message": (
                    f"Comando nao cadastrado: '{spoken_command}'. "
                    "Nada foi digitado no Word."
                ),
            }

        action, keys, label = command
        try:
            if action == "hotkey":
                pyautogui.hotkey(*keys)
            else:
                pyautogui.press(keys[0])
            return {"success": True, "message": f"Comando executado: {label}."}
        except Exception as error:
            return {
                "success": False,
                "message": f"Falha ao executar '{label}': {error}"
            }

    def new_paragraph(self):
        try:
            pyautogui.press("enter")
            return {
                "success": True,
                "message": "Novo paragrafo inserido no Word."
            }
        except Exception as error:
            return {
                "success": False,
                "message": f"Nao foi possivel inserir novo paragrafo: {error}"
            }

    def press_escape(self):
        """Envia a tecla ESC ao aplicativo ativo (Word)."""
        try:
            pyautogui.press("esc")
            return {
                "success": True,
                "message": "Tecla ESC enviada ao Word."
            }
        except Exception as error:
            return {
                "success": False,
                "message": f"Nao foi possivel enviar ESC ao Word: {error}"
            }

    def save_document(self):
        try:
            # No Word em portugues configurado pelo usuario, Ctrl+B salva.
            pyautogui.hotkey("ctrl", "b")
            return {
                "success": True,
                "message": (
                    "Comando de salvar enviado ao Word. Se for o primeiro "
                    "salvamento, conclua a janela Salvar como e informe o nome."
                )
            }
        except Exception as error:
            return {
                "success": False,
                "message": f"Nao foi possivel salvar: {error}"
            }
