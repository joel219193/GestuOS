import math


class GestureRecognizer:

    def __init__(self, pinch_threshold=0.35):

        # Distância máxima normalizada para reconhecer pinça
        self.pinch_threshold = pinch_threshold

        # Índices dos landmarks do MediaPipe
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

    def _distance(self, p1, p2):

        return math.sqrt(
            (p1[0] - p2[0]) ** 2 +
            (p1[1] - p2[1]) ** 2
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
            landmarks,
            self.WRIST,
            width,
            height
        )

        tip_point = self._get_point(
            landmarks,
            tip,
            width,
            height
        )

        pip_point = self._get_point(
            landmarks,
            pip,
            width,
            height
        )

        distance_tip = self._distance(wrist, tip_point)
        distance_pip = self._distance(wrist, pip_point)

        return distance_tip > distance_pip * 1.10

    def _thumb_extended(self, landmarks, width, height):

        thumb_tip = self._get_point(
            landmarks,
            self.THUMB_TIP,
            width,
            height
        )

        thumb_ip = self._get_point(
            landmarks,
            self.THUMB_IP,
            width,
            height
        )

        index_mcp = self._get_point(
            landmarks,
            self.INDEX_MCP,
            width,
            height
        )

        distance_tip = self._distance(thumb_tip, index_mcp)
        distance_ip = self._distance(thumb_ip, index_mcp)

        return distance_tip > distance_ip * 1.15

    def _normalized_distance(
        self,
        landmarks,
        point_a,
        point_b,
        width,
        height
    ):

        a = self._get_point(
            landmarks,
            point_a,
            width,
            height
        )

        b = self._get_point(
            landmarks,
            point_b,
            width,
            height
        )

        wrist = self._get_point(
            landmarks,
            self.WRIST,
            width,
            height
        )

        middle_mcp = self._get_point(
            landmarks,
            self.MIDDLE_MCP,
            width,
            height
        )

        # Distância de referência: comprimento aproximado da palma
        palm_size = self._distance(wrist, middle_mcp)

        if palm_size == 0:
            return float("inf")

        return self._distance(a, b) / palm_size

    def recognize(self, landmarks, image_shape):

        height, width = image_shape[:2]

        # Identificação dos dedos estendidos
        index_extended = self._finger_extended(
            landmarks,
            self.INDEX_TIP,
            self.INDEX_PIP,
            width,
            height
        )

        middle_extended = self._finger_extended(
            landmarks,
            self.MIDDLE_TIP,
            self.MIDDLE_PIP,
            width,
            height
        )

        ring_extended = self._finger_extended(
            landmarks,
            self.RING_TIP,
            self.RING_PIP,
            width,
            height
        )

        pinky_extended = self._finger_extended(
            landmarks,
            self.PINKY_TIP,
            self.PINKY_PIP,
            width,
            height
        )

        thumb_extended = self._thumb_extended(
            landmarks,
            width,
            height
        )

        # Distâncias entre o polegar e outros dedos
        pinch_index = self._normalized_distance(
            landmarks,
            self.THUMB_TIP,
            self.INDEX_TIP,
            width,
            height
        )

        pinch_middle = self._normalized_distance(
            landmarks,
            self.THUMB_TIP,
            self.MIDDLE_TIP,
            width,
            height
        )

        # Identificação dos gestos

        if pinch_index < self.pinch_threshold:

            gesture = "PINCH_INDEX"

        elif pinch_middle < self.pinch_threshold:

            gesture = "PINCH_MIDDLE"

        elif (
            thumb_extended
            and not index_extended
            and not middle_extended
            and not ring_extended
            and not pinky_extended
        ):

            thumb_tip = self._get_point(
                landmarks,
                self.THUMB_TIP,
                width,
                height
            )

            thumb_ip = self._get_point(
                landmarks,
                self.THUMB_IP,
                width,
                height
            )

            palm_size = self._distance(
                self._get_point(
                    landmarks,
                    self.WRIST,
                    width,
                    height
                ),
                self._get_point(
                    landmarks,
                    self.MIDDLE_MCP,
                    width,
                    height
                )
            )

            # Polegar precisa apontar para cima
            if thumb_tip[1] < thumb_ip[1] - (0.05 * palm_size):

                gesture = "THUMBS_UP"

            else:

                gesture = "UNKNOWN"

        elif (
            thumb_extended
            and index_extended
            and middle_extended
            and ring_extended
            and pinky_extended
        ):

            gesture = "OPEN_HAND"

        elif (
            not index_extended
            and not middle_extended
            and not ring_extended
            and not pinky_extended
        ):

            gesture = "CLOSED_FIST"

        else:

            gesture = "UNKNOWN"

        return {
            "gesture": gesture,
            "fingers": {
                "thumb": thumb_extended,
                "index": index_extended,
                "middle": middle_extended,
                "ring": ring_extended,
                "pinky": pinky_extended
            },
            "distances": {
                "pinch_index": round(pinch_index, 3),
                "pinch_middle": round(pinch_middle, 3)
            }
        }