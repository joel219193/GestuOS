import ctypes
import platform
import re
import time
import unicodedata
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

    @staticmethod
    def _remove_accents(value):
        normalized = unicodedata.normalize("NFD", value)
        return "".join(
            char for char in normalized
            if unicodedata.category(char) != "Mn"
        )

    @classmethod
    def _normalize_spoken_url(cls, spoken_text):
        """
        Converte domínios ditados em voz para o formato de URL.

        Exemplo:
        "faculdade matias machline ponto org ponto br"
        -> "faculdadematiasmachline.org.br"
        """
        text = " ".join((spoken_text or "").strip().split())
        if not text:
            return "", False

        # Mantém URLs digitadas/ditadas com esquema explícito.
        if re.match(r"^https?://", text, flags=re.IGNORECASE):
            return text.replace(" ", ""), True

        plain = cls._remove_accents(text.lower())

        # Se o usuário pediu explicitamente uma pesquisa, não tratar como URL.
        search_prefixes = ("pesquisar ", "pesquisa ", "buscar ", "busque ", "procure ")
        for prefix in search_prefixes:
            if plain.startswith(prefix):
                return text[len(prefix):].strip(), False

        # "ponto" falado representa o separador de domínio.
        spoken_dot = bool(re.search(r"\bponto\b", plain))
        candidate = re.sub(r"\bponto\b", ".", plain)

        # Aceita também "www ponto exemplo ponto com".
        candidate = re.sub(r"\s*\.\s*", ".", candidate)
        candidate = re.sub(r"^www\s*\.", "www.", candidate)

        # TLDs comuns no Brasil e domínios internacionais.
        known_tlds = (
            "com.br", "org.br", "edu.br", "gov.br", "net.br",
            "mil.br", " jus.br", "leg.br", "mp.br", "art.br",
            "com", "org", "net", "edu", "gov", "mil", "int",
            "io", "ai", "app", "dev", "info", "online", "site",
            "br"
        )
        known_tlds = tuple(tld.strip() for tld in known_tlds)

        has_known_suffix = any(
            candidate.endswith("." + tld) for tld in known_tlds
        )

        # Um endereço com "ponto" falado + TLD conhecido é tratado como domínio.
        # Remove espaços internos dos nomes, pois domínios não admitem espaços.
        if spoken_dot and has_known_suffix:
            candidate = re.sub(r"\s+", "", candidate)
            candidate = re.sub(r"^https?://", "", candidate)
            if candidate.startswith("www.") or "." in candidate:
                return candidate, True

        # Reconhece também domínios em que o reconhecimento de voz preservou
        # espaços entre as palavras, mas manteve os pontos do endereço.
        # Ex.: "faculdade Matias machline.org.br" ->
        #      "faculdadematiasmachline.org.br".
        compact = re.sub(r"\s+", "", plain)
        has_domain_suffix = any(
            compact.endswith("." + tld) for tld in known_tlds
        )
        # Só compacta quando o texto termina no domínio; assim, uma pesquisa
        # como "faculdade matias machline.org.br inscrição" continua sendo busca.
        if "." in compact and has_domain_suffix and plain.rstrip().endswith(
            tuple("." + tld for tld in known_tlds)
        ):
            return compact, True

        return text, False

    def _paste_text(self, text):
        """Cola texto Unicode pelo clipboard nativo no Windows.

        Isso evita que caracteres especiais de URLs (como ?) sejam perdidos
        pelo PyAutoGUI em layouts de teclado diferentes do padrão US.
        """
        if not self._windows:
            self.pyautogui.write(text, interval=0.015)
            return

        CF_UNICODETEXT = 13
        GMEM_MOVEABLE = 0x0002
        user32 = self._user32
        kernel32 = ctypes.windll.kernel32
        encoded = text.encode("utf-16-le") + b"\x00\x00"

        # Define assinaturas para evitar truncamento de handles em Windows 64-bit.
        kernel32.GlobalAlloc.restype = ctypes.c_void_p
        kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
        kernel32.GlobalLock.restype = ctypes.c_void_p
        kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
        kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
        user32.SetClipboardData.restype = ctypes.c_void_p
        user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]

        memory = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(encoded))
        if not memory:
            raise ctypes.WinError()

        pointer = kernel32.GlobalLock(memory)
        if not pointer:
            kernel32.GlobalFree(memory)
            raise ctypes.WinError()

        ctypes.memmove(pointer, encoded, len(encoded))
        kernel32.GlobalUnlock(memory)

        opened = False
        try:
            for _ in range(10):
                if user32.OpenClipboard(None):
                    opened = True
                    break
                time.sleep(0.05)
            if not opened:
                raise RuntimeError("Não foi possível acessar a área de transferência.")

            user32.EmptyClipboard()
            if not user32.SetClipboardData(CF_UNICODETEXT, memory):
                raise ctypes.WinError()
            # A propriedade da memória passa para o sistema após SetClipboardData.
            memory = None
        finally:
            if opened:
                user32.CloseClipboard()
            if memory:
                kernel32.GlobalFree(memory)

        self.pyautogui.hotkey("ctrl", "v")

    def open_page_from_voice(self, spoken_text):
        """
        Abre um endereço informado por voz ou pesquisa o texto no Google.

        Palavras como "ponto" são convertidas em separadores de domínio.
        Pesquisas podem ser explicitadas com "pesquisar" ou "buscar".
        """
        if not spoken_text or not spoken_text.strip():
            return {
                "success": False,
                "message": "Nenhum endereço ou termo de pesquisa foi reconhecido."
            }

        destination, is_url = self._normalize_spoken_url(spoken_text)

        if is_url:
            url = destination
            if not url.lower().startswith(("http://", "https://")):
                url = "https://" + url
            target = url
            description = f"Endereço solicitado: {url}"
        else:
            target = "https://www.google.com/search?q=" + quote_plus(destination)
            description = f"Pesquisa solicitada: {destination}"

        try:
            # Usa a janela já aberta: mantém o navegador no monitor secundário.
            self.pyautogui.hotkey("ctrl", "l")
            self._paste_text(target)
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
