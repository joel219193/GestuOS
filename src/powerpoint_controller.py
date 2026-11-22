import re
import unicodedata

import pyautogui


class PowerPointController:
    """Controla a navegação de slides e os comandos de voz do PowerPoint."""

    VOICE_COMMANDS = {
        "sair da apresentacao": (
            "press", ("esc",), "Sair da apresentação"
        ),
        "encerrar apresentacao": (
            "press", ("esc",), "Sair da apresentação"
        ),
        "iniciar apresentacao": (
            "press", ("f5",), "Iniciar apresentação desde o começo"
        ),
        "comecar apresentacao": (
            "press", ("f5",), "Iniciar apresentação desde o começo"
        ),
        "proximo slide": (
            "press", ("right",), "Próximo slide"
        ),
        "avancar slide": (
            "press", ("right",), "Próximo slide"
        ),
        "slide anterior": (
            "press", ("left",), "Slide anterior"
        ),
        "voltar slide": (
            "press", ("left",), "Slide anterior"
        ),
        "pausar apresentacao": (
            "press", ("b",), "Alternar tela preta"
        ),
        "tela preta": (
            "press", ("b",), "Alternar tela preta"
        ),
        "tela branca": (
            "press", ("w",), "Alternar tela branca"
        ),
    }

    GESTURE_ACTIONS = {
        "NEXT_SLIDE": ("right", "Próximo slide"),
        "PREVIOUS_SLIDE": ("left", "Slide anterior"),
        "START_SLIDESHOW": ("f5", "Iniciar apresentação desde o começo"),
    }

    @staticmethod
    def _normalize_command(text):
        text = text.lower().strip()
        text = unicodedata.normalize("NFD", text)
        text = "".join(
            char for char in text
            if unicodedata.category(char) != "Mn"
        )
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        return " ".join(text.split())

    @staticmethod
    def _press(key):
        pyautogui.press(key)

    def execute(self, action):
        """Executa uma ação disparada por gesto."""
        if action not in self.GESTURE_ACTIONS:
            return {
                "success": False,
                "message": f"Ação não cadastrada no PowerPoint: {action}"
            }

        key, label = self.GESTURE_ACTIONS[action]
        try:
            self._press(key)
            return {
                "success": True,
                "message": f"Comando executado no PowerPoint: {label}."
            }
        except Exception as error:
            return {
                "success": False,
                "message": f"Falha ao executar '{label}': {error}"
            }

    def execute_voice_command(self, spoken_command):
        """
        Executa somente comandos cadastrados.
        Fala não reconhecida nunca é inserida ou enviada como texto.
        """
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
                    f"Comando não cadastrado: '{spoken_command}'. "
                    "Nenhuma ação foi executada no PowerPoint."
                )
            }

        action, keys, label = command
        try:
            if action == "press":
                self._press(keys[0])

            return {
                "success": True,
                "message": f"Comando executado no PowerPoint: {label}."
            }
        except Exception as error:
            return {
                "success": False,
                "message": f"Falha ao executar '{label}': {error}"
            }
