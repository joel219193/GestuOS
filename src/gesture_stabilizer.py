class GestureStabilizer:
    """
    Valida gestos por persistência temporal.

    - Um gesto precisa aparecer por stable_frames quadros consecutivos.
    - O mesmo gesto ativo não gera eventos repetidos.
    - CLOSED_FIST é prioritário: pode interromper qualquer gesto ativo
      após atingir a estabilidade, pois solicita troca de aplicação.
    - Para os demais gestos, exige retorno a UNKNOWN por release_frames
      quadros antes de aceitar um novo gesto.
    """

    def __init__(self, stable_frames=10, release_frames=5):
        self.stable_frames = stable_frames
        self.release_frames = release_frames
        self.candidate_gesture = None
        self.candidate_count = 0
        self.active_gesture = None
        self.release_count = 0
        print("GestureStabilizer inicializado.")

    def update(self, detected_gesture):
        event = None
        if detected_gesture is None:
            detected_gesture = "UNKNOWN"

        # Sem gesto ativo: exige estabilidade do candidato.
        if self.active_gesture is None:
            if detected_gesture == "UNKNOWN":
                self.candidate_gesture = None
                self.candidate_count = 0
                return self._result(event)

            self._count_candidate(detected_gesture)
            if self.candidate_count >= self.stable_frames:
                self.active_gesture = detected_gesture
                event = detected_gesture
                self.candidate_gesture = None
                self.candidate_count = 0
                self.release_count = 0
            return self._result(event)

        # O gesto ativo continua: mantém o estado.
        if detected_gesture == self.active_gesture:
            self.release_count = 0
            self.candidate_gesture = None
            self.candidate_count = 0
            return self._result(event)

        # Punho fechado pode interromper outro gesto ativo.
        if detected_gesture == "CLOSED_FIST":
            self.release_count = 0
            self._count_candidate(detected_gesture)
            if self.candidate_count >= self.stable_frames:
                self.active_gesture = "CLOSED_FIST"
                event = "CLOSED_FIST"
                self.candidate_gesture = None
                self.candidate_count = 0
            return self._result(event)

        # Para os demais gestos, exige UNKNOWN estável para liberar a transição.
        if detected_gesture == "UNKNOWN":
            self.release_count += 1
            self.candidate_gesture = None
            self.candidate_count = 0
            if self.release_count >= self.release_frames:
                self.active_gesture = None
                self.release_count = 0
            return self._result(event)

        # Outro gesto apareceu durante a transição: não gera evento.
        self.release_count = 0
        self.candidate_gesture = None
        self.candidate_count = 0
        return self._result(event)

    def _count_candidate(self, detected_gesture):
        if detected_gesture == self.candidate_gesture:
            self.candidate_count += 1
        else:
            self.candidate_gesture = detected_gesture
            self.candidate_count = 1

    def _result(self, event):
        return {
            "active_gesture": self.active_gesture,
            "event": event,
            "candidate": self.candidate_gesture,
            "count": self.candidate_count
        }

    def reset(self):
        self.candidate_gesture = None
        self.candidate_count = 0
        self.active_gesture = None
        self.release_count = 0
