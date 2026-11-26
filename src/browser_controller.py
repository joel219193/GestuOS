import ctypes
import platform
import re
import time
from urllib.parse import quote_plus


class BrowserController:
    """
    Executa comandos de navegação usando teclado e mouse.

    Os cliques são enviados diretamente pela API Win32 na posição atual
    do ponteiro. Isso evita depender do mecanismo de clique do PyAutoGUI
    em configurações com múltiplos monitores.
    """

    MOUSEEVENTF_LEFTDOWN = 0x0002
    MOUSEEVENTF_LEFTUP = 0x0004
    MOUSEEVENTF_RIGHTDOWN = 0x0008
    MOUSEEVENTF_RIGHTUP = 0x0010

    def __init__(self):
        try:
            import pyautogui
        except ImportError as error:
            raise RuntimeError(
                "Dependência PyAutoGUI ausente. Execute: pip install pyautogui"
            ) from error

        self.pyautogui = pyautogui
        self.pyautogui.FAILSAFE = True
        self.pyautogui.PAUSE = 0.05

        self._windows = platform.system() == "Windows"
        self._user32 = ctypes.windll.user32 if self._windows else None

    def execute(self, command):
        actions = {
            "FORWARD": self._forward,
            "BACK": self._back,
            "LEFT_CLICK": self._left_click,
            "RIGHT_CLICK": self._right_click,
            "SCROLL_UP": self._scroll_up,
            "SCROLL_DOWN": self._scroll_down
        }

        action = actions.get(command)
        if action is None:
            return {
                "success": False,
                "message": f"Comando de navegador não reconhecido: {command}"
            }

        try:
            details = action()
            suffix = f" | {details}" if details else ""
            return {
                "success": True,
                "message": f"Ação executada: {command}{suffix}"
            }
        except Exception as error:
            return {
                "success": False,
                "message": f"Falha ao executar {command}: {error}"
            }

    def _win32_click(self, button="left"):
        """Envia pressionamento e soltura do botão na posição atual do cursor."""
        if button == "left":
            down_flag = self.MOUSEEVENTF_LEFTDOWN
            up_flag = self.MOUSEEVENTF_LEFTUP
        elif button == "right":
            down_flag = self.MOUSEEVENTF_RIGHTDOWN
            up_flag = self.MOUSEEVENTF_RIGHTUP
        else:
            raise ValueError(f"Botão não suportado: {button}")

        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        point = POINT()
        if not self._user32.GetCursorPos(ctypes.byref(point)):
            raise ctypes.WinError()

        # mouse_event atua na posição corrente do cursor, inclusive no
        # monitor secundário. Pequena pausa separa down e up.
        self._user32.mouse_event(down_flag, 0, 0, 0, 0)
        time.sleep(0.04)
        self._user32.mouse_event(up_flag, 0, 0, 0, 0)

        return f"clique {button} enviado em ({point.x}, {point.y})"

    def _click(self, button):
        if self._windows:
            return self._win32_click(button)

        self.pyautogui.click(button=button)
        position = self.pyautogui.position()
        return f"clique {button} enviado em ({position.x}, {position.y})"

    def open_page_from_voice(self, spoken_text):
        """
        Abre um endereço informado por voz ou pesquisa o texto no Google.
        Domínios sem esquema recebem https:// automaticamente.
        """
        if not spoken_text or not spoken_text.strip():
            return {
                "success": False,
                "message": "Nenhum endereço ou termo de pesquisa foi reconhecido."
            }

        text = " ".join(spoken_text.strip().split())
        normalized = text.lower()

        looks_like_url = (
            re.match(r"^(https?://)", normalized) is not None
            or re.match(r"^(www\.)", normalized) is not None
            or (
                " " not in normalized
                and "." in normalized
                and not normalized.startswith(".")
            )
        )

        if looks_like_url:
            url = text
            if not url.lower().startswith(("http://", "https://")):
                url = "https://" + url
            target = url
            description = f"Endereço solicitado: {text}"
        else:
            target = "https://www.google.com/search?q=" + quote_plus(text)
            description = f"Pesquisa solicitada: {text}"

        try:
            self.pyautogui.hotkey("ctrl", "l")
            self.pyautogui.write(target, interval=0.015)
            self.pyautogui.press("enter")
            return {"success": True, "message": description}
        except Exception as error:
            return {
                "success": False,
                "message": f"Não foi possível navegar para o destino: {error}"
            }

    def scroll_by(self, amount):
        """Rola a página pela quantidade de passos indicada (positivo = cima)."""
        try:
            steps = int(amount)
            if steps == 0:
                return {"success": True, "message": "Nenhuma rolagem necessária."}

            self.pyautogui.scroll(steps)
            direction = "para cima" if steps > 0 else "para baixo"
            return {
                "success": True,
                "message": f"Rolagem {direction}: {abs(steps)} passo(s)."
            }
        except Exception as error:
            return {
                "success": False,
                "message": f"Falha ao rolar a página: {error}"
            }

    def _forward(self):
        self.pyautogui.hotkey("alt", "right")

    def _back(self):
        self.pyautogui.hotkey("alt", "left")

    def _left_click(self):
        return self._click("left")

    def _right_click(self):
        return self._click("right")

    def _scroll_up(self):
        self.pyautogui.scroll(5)

    def _scroll_down(self):
        self.pyautogui.scroll(-5)
