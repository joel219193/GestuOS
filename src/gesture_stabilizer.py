class GestureStabilizer:

    def __init__(self, stable_frames=5, release_frames=5):

        self.stable_frames = stable_frames
        self.release_frames = release_frames

        self.candidate_gesture = None
        self.candidate_count = 0

        self.active_gesture = None
        self.release_count = 0

        print("GestureStabilizer inicializado.")

    def update(self, detected_gesture):

        event = None

        # Caso 1: nenhum gesto está ativo.
        if self.active_gesture is None:

            if detected_gesture == "UNKNOWN":

                self.candidate_gesture = None
                self.candidate_count = 0

            else:

                if detected_gesture == self.candidate_gesture:
                    self.candidate_count += 1

                else:
                    self.candidate_gesture = detected_gesture
                    self.candidate_count = 1

                if self.candidate_count >= self.stable_frames:

                    self.active_gesture = detected_gesture
                    event = detected_gesture

                    self.release_count = 0

            return self._result(event)

        # Caso 2: existe um gesto ativo, mas ele deixou de ser detectado.
        if detected_gesture == "UNKNOWN":

            self.release_count += 1

            self.candidate_gesture = None
            self.candidate_count = 0

            if self.release_count >= self.release_frames:

                self.active_gesture = None
                self.release_count = 0

            return self._result(event)

        # Caso 3: o mesmo gesto continua sendo reconhecido.
        if detected_gesture == self.active_gesture:

            self.release_count = 0
            self.candidate_gesture = None
            self.candidate_count = 0

            return self._result(event)

        # Caso 4: foi detectado um gesto diferente.
        self.release_count = 0

        if detected_gesture == self.candidate_gesture:

            self.candidate_count += 1

        else:

            self.candidate_gesture = detected_gesture
            self.candidate_count = 1

        # O novo gesto precisa permanecer estável.
        if self.candidate_count >= self.stable_frames:

            self.active_gesture = detected_gesture

            event = detected_gesture

            self.candidate_gesture = None
            self.candidate_count = 0

        return self._result(event)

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