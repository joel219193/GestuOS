import tkinter as tk
import unicodedata

import pyautogui


class WordController:
    """Acoes de ditado e comandos de teclado para o Microsoft Word."""

    PUNCTUATION = {
        "ponto de interrogacao": "? ",
        "ponto de exclamacao": "! ",
        "ponto e virgula": "; ",
        "novo paragrafo": "\n\n",
        "nova linha": "\n",
        "virgula": ", ",
        "ponto final": ". ",
        "dois pontos": ": ",
    }

    # Os comandos so sao interpretados quando o usuario ativa o modo
    # de comandos com o gesto THUMBS_DOWN. No modo de ditado, tudo e texto.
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
        "localizar": ("hotkey", ("ctrl", "f"), "Localizar"),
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
            character for character in normalized
            if unicodedata.category(character) != "Mn"
        )
        return " ".join(normalized.split())

    @classmethod
    def _format_dictation(cls, text):
        formatted = text.strip()
        for spoken, symbol in sorted(
            cls.PUNCTUATION.items(), key=lambda item: len(item[0]), reverse=True
        ):
            # Reconhecimento de voz pode devolver palavras com ou sem acento.
            variants = [spoken]
            accented = {
                "virgula": "vírgula",
                "ponto de interrogacao": "ponto de interrogação",
                "ponto de exclamacao": "ponto de exclamação",
                "ponto e virgula": "ponto e vírgula",
            }
            if spoken in accented:
                variants.append(accented[spoken])
            for variant in variants:
                formatted = formatted.replace(variant, symbol)
                formatted = formatted.replace(variant.capitalize(), symbol)
        return formatted

    @staticmethod
    def _paste_unicode(text):
        root = tk.Tk()
        root.withdraw()
        try:
            root.clipboard_clear()
            root.clipboard_append(text)
            root.update()
        finally:
            root.destroy()
        pyautogui.hotkey("ctrl", "v")

    def insert_dictation(self, text):
        if not text or not text.strip():
            return {"success": False, "message": "Nenhum texto foi reconhecido; nada foi inserido."}
        try:
            formatted = self._format_dictation(text)
            self._paste_unicode(formatted)
            return {"success": True, "message": f"Texto inserido no Word: {formatted}"}
        except Exception as error:
            return {"success": False, "message": f"Nao foi possivel inserir o texto: {error}"}

    def execute_voice_command(self, spoken_command):
        """Executa somente comandos cadastrados; nunca cola fala desconhecida."""
        if not spoken_command or not spoken_command.strip():
            return {"success": False, "message": "Nenhum comando de voz foi reconhecido."}

        command_text = self._normalize_command(spoken_command)
        command = self.VOICE_COMMANDS.get(command_text)
        if command is None:
            return {
                "success": False,
                "message": f"Comando nao cadastrado: '{spoken_command}'. Nada foi digitado no Word.",
            }

        action, keys, label = command
        try:
            if action == "hotkey":
                pyautogui.hotkey(*keys)
            else:
                pyautogui.press(keys[0])
            return {"success": True, "message": f"Comando executado: {label}."}
        except Exception as error:
            return {"success": False, "message": f"Falha ao executar '{label}': {error}"}

    def new_paragraph(self):
        try:
            pyautogui.press("enter")
            return {"success": True, "message": "Novo paragrafo inserido no Word."}
        except Exception as error:
            return {"success": False, "message": f"Nao foi possivel inserir novo paragrafo: {error}"}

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
            return {"success": False, "message": f"Nao foi possivel salvar: {error}"}
