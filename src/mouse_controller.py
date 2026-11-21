import ctypes
import platform


class MouseController:
    """
    Controla o ponteiro usando a ponta do indicador do MediaPipe.

    No Windows, utiliza a área de trabalho virtual: isso inclui todos os
    monitores configurados no modo "Estender", inclusive monitores que ficam
    à esquerda ou acima da tela principal.
    """

    # Índices de GetSystemMetrics para a área de trabalho virtual do Windows.
    SM_XVIRTUALSCREEN = 76
    SM_YVIRTUALSCREEN = 77
    SM_CXVIRTUALSCREEN = 78
    SM_CYVIRTUALSCREEN = 79

    def __init__(self, smoothing=0.28, margin=0.08):
        try:
            import pyautogui
        except ImportError as error:
            raise RuntimeError(
                "PyAutoGUI não está instalado. Execute: pip install pyautogui"
            ) from error

        self.pyautogui = pyautogui
        self.pyautogui.FAILSAFE = True
        self.pyautogui.PAUSE = 0

        self.smoothing = max(0.05, min(float(smoothing), 1.0))
        self.margin = max(0.0, min(float(margin), 0.25))
        self.previous_x = None
        self.previous_y = None

        self._windows = platform.system() == "Windows"
        self._user32 = ctypes.windll.user32 if self._windows else None

        self._update_screen_bounds()

        print(
            "MouseController inicializado. "
            f"Área de trabalho: {self.screen_width}x{self.screen_height} "
            f"(origem {self.screen_left},{self.screen_top})."
        )

    def _update_screen_bounds(self):
        """Obtém os limites de todos os monitores (desktop virtual)."""
        if self._windows:
            self.screen_left = self._user32.GetSystemMetrics(
                self.SM_XVIRTUALSCREEN
            )
            self.screen_top = self._user32.GetSystemMetrics(
                self.SM_YVIRTUALSCREEN
            )
            self.screen_width = self._user32.GetSystemMetrics(
                self.SM_CXVIRTUALSCREEN
            )
            self.screen_height = self._user32.GetSystemMetrics(
                self.SM_CYVIRTUALSCREEN
            )
        else:
            # Fallback para sistemas em que a API de desktop virtual do
            # Windows não está disponível.
            self.screen_left = 0
            self.screen_top = 0
            self.screen_width, self.screen_height = self.pyautogui.size()

        if self.screen_width <= 0 or self.screen_height <= 0:
            raise RuntimeError(
                "Não foi possível identificar a área de trabalho dos monitores."
            )

    def move_from_landmarks(self, landmarks):
        """Move o cursor a partir do landmark 8 (ponta do indicador)."""
        if landmarks is None or len(landmarks) <= 8:
            return False

        # Atualiza os limites para acompanhar alterações na configuração
        # dos monitores feitas enquanto o programa está em execução.
        self._update_screen_bounds()

        point = landmarks[8]
        x = (float(point.x) - self.margin) / (1.0 - 2.0 * self.margin)
        y = (float(point.y) - self.margin) / (1.0 - 2.0 * self.margin)

        x = max(0.0, min(1.0, x))
        y = max(0.0, min(1.0, y))

        target_x = self.screen_left + x * (self.screen_width - 1)
        target_y = self.screen_top + y * (self.screen_height - 1)

        if self.previous_x is None:
            smooth_x = target_x
            smooth_y = target_y
        else:
            alpha = self.smoothing
            smooth_x = self.previous_x + alpha * (target_x - self.previous_x)
            smooth_y = self.previous_y + alpha * (target_y - self.previous_y)

        self.previous_x = smooth_x
        self.previous_y = smooth_y

        cursor_x = int(round(smooth_x))
        cursor_y = int(round(smooth_y))

        if self._windows:
            # SetCursorPos aceita coordenadas da área de trabalho virtual,
            # inclusive coordenadas negativas de monitores à esquerda/acima.
            success = self._user32.SetCursorPos(cursor_x, cursor_y)
            return bool(success)

        self.pyautogui.moveTo(cursor_x, cursor_y, duration=0)
        return True

    def reset(self):
        """Limpa o histórico de suavização do movimento."""
        self.previous_x = None
        self.previous_y = None

    def click(self, button="left"):
        """Executa clique na posição atual do ponteiro."""
        self.pyautogui.click(button=button)
