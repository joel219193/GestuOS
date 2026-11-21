import math


class GestureRecognizer:
    """
    Reconhecedor dos sete gestos básicos do GestuOS.

    Gestos suportados:
        OPEN_HAND
        CLOSED_FIST
        NUMBER_1
        PINCH_INDEX
        PINCH_MIDDLE
        PINCH_RING
        PINCH_PINKY

    A estabilização temporal dos gestos é responsabilidade do módulo
    GestureStabilizer, não desta classe.
    """

    def __init__(self, pinch_threshold=0.35):
        self.pinch_threshold = pinch_threshold

        # Índices dos landmarks do MediaPipe Hands.
        self.WRIST = 0

        self.THUMB_TIP = 4
        self.THUMB_IP = 3

        self.INDEX_MCP = 5
        self.INDEX_PIP = 6
        self.INDEX_TIP = 8

        self.MIDDLE_MCP = 9
        self.MIDDLE_PIP = 10
        self.MIDDLE_TIP = 12

        self.RING_PIP = 14
        self.RING_TIP = 16

        self.PINKY_PIP = 18
        self.PINKY_TIP = 20

        print("GestureRecognizer inicializado.")

    def _distance(self, point_a, point_b):
        return math.sqrt(
            (point_a[0] - point_b[0]) ** 2
            + (point_a[1] - point_b[1]) ** 2
        )

    def _get_point(self, landmarks, index, width, height):
        landmark = landmarks.landmark[index]
        return (
            landmark.x * width,
            landmark.y * height
        )

    def _finger_extended(
        self,
        landmarks,
        tip,
        pip,
        width,
        height
    ):
        wrist = self._get_point(
            landmarks, self.WRIST, width, height
        )
        tip_point = self._get_point(
            landmarks, tip, width, height
        )
        pip_point = self._get_point(
            landmarks, pip, width, height
        )

        distance_tip = self._distance(wrist, tip_point)
        distance_pip = self._distance(wrist, pip_point)

        return distance_tip > distance_pip * 1.10

    def _thumb_extended(self, landmarks, width, height):
        thumb_tip = self._get_point(
            landmarks, self.THUMB_TIP, width, height
        )
        thumb_ip = self._get_point(
            landmarks, self.THUMB_IP, width, height
        )
        index_mcp = self._get_point(
            landmarks, self.INDEX_MCP, width, height
        )

        distance_tip = self._distance(thumb_tip, index_mcp)
        distance_ip = self._distance(thumb_ip, index_mcp)

        return distance_tip > distance_ip * 1.15

    def _palm_size(self, landmarks, width, height):
        wrist = self._get_point(
            landmarks, self.WRIST, width, height
        )
        middle_mcp = self._get_point(
            landmarks, self.MIDDLE_MCP, width, height
        )
        return self._distance(wrist, middle_mcp)

    def _normalized_distance(
        self,
        landmarks,
        point_a,
        point_b,
        width,
        height
    ):
        point_a = self._get_point(
            landmarks, point_a, width, height
        )
        point_b = self._get_point(
            landmarks, point_b, width, height
        )

        palm_size = self._palm_size(
            landmarks, width, height
        )

        if palm_size == 0:
            return float("inf")

        return self._distance(point_a, point_b) / palm_size

    def recognize(self, landmarks, image_shape):
        height, width = image_shape[:2]

        # Primeiro, identifica a extensão de cada dedo.
        fingers = {
            "thumb": self._thumb_extended(
                landmarks, width, height
            ),
            "index": self._finger_extended(
                landmarks, self.INDEX_TIP, self.INDEX_PIP,
                width, height
            ),
            "middle": self._finger_extended(
                landmarks, self.MIDDLE_TIP, self.MIDDLE_PIP,
                width, height
            ),
            "ring": self._finger_extended(
                landmarks, self.RING_TIP, self.RING_PIP,
                width, height
            ),
            "pinky": self._finger_extended(
                landmarks, self.PINKY_TIP, self.PINKY_PIP,
                width, height
            )
        }

        # Distância entre o polegar e a ponta de cada dedo.
        pinch_distances = {
            "PINCH_INDEX": self._normalized_distance(
                landmarks, self.THUMB_TIP, self.INDEX_TIP,
                width, height
            ),
            "PINCH_MIDDLE": self._normalized_distance(
                landmarks, self.THUMB_TIP, self.MIDDLE_TIP,
                width, height
            ),
            "PINCH_RING": self._normalized_distance(
                landmarks, self.THUMB_TIP, self.RING_TIP,
                width, height
            ),
            "PINCH_PINKY": self._normalized_distance(
                landmarks, self.THUMB_TIP, self.PINKY_TIP,
                width, height
            )
        }

        # Número 1 é avaliado antes da pinça do indicador.
        # A detecção do polegar pode oscilar quando ele está recolhido
        # junto à palma; por isso, não exigimos fingers["thumb"] == False.
        # A configuração dos outros três dedos é o critério principal.
        is_number_one = (
            fingers["index"]
            and not fingers["middle"]
            and not fingers["ring"]
            and not fingers["pinky"]
        )

        # Mão aberta: todos os dedos estendidos.
        if all(fingers.values()):
            gesture = "OPEN_HAND"

        elif is_number_one:
            gesture = "NUMBER_1"

        else:
            # Para os demais casos, identifica a pinça mais próxima.
            # A pinça do indicador fica subordinada ao NUMBER_1,
            # evitando que a aproximação natural do polegar ao indicador
            # roube o reconhecimento da pose de número 1.
            nearest_pinch = min(
                pinch_distances,
                key=pinch_distances.get
            )

            if pinch_distances[nearest_pinch] < self.pinch_threshold:
                gesture = nearest_pinch

            # Mão fechada: os quatro dedos principais recolhidos.
            elif (
                not fingers["index"]
                and not fingers["middle"]
                and not fingers["ring"]
                and not fingers["pinky"]
            ):
                gesture = "CLOSED_FIST"

            else:
                gesture = "UNKNOWN"

        return {
            "gesture": gesture,
            "fingers": fingers,
            "distances": {
                "pinch_index": round(pinch_distances["PINCH_INDEX"], 3),
                "pinch_middle": round(pinch_distances["PINCH_MIDDLE"], 3),
                "pinch_ring": round(pinch_distances["PINCH_RING"], 3),
                "pinch_pinky": round(pinch_distances["PINCH_PINKY"], 3)
            }
        }
