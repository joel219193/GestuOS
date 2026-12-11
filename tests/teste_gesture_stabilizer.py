from src.gesture_stabilizer import GestureStabilizer


stabilizer = GestureStabilizer(
    stable_frames=10,
    release_frames=5
)

sequence = [

    # Reconhecimento inicial da mão aberta
    "OPEN_HAND",
    "OPEN_HAND",
    "OPEN_HAND",
    "OPEN_HAND",
    "OPEN_HAND",

    # Pequena oscilação
    "CLOSED_FIST",
    "OPEN_HAND",
    "OPEN_HAND",

    # Transição para punho fechado
    "CLOSED_FIST",
    "CLOSED_FIST",
    "CLOSED_FIST",
    "CLOSED_FIST",
    "CLOSED_FIST",

    # Transição para polegar para cima
    "THUMBS_UP",
    "THUMBS_UP",
    "THUMBS_UP",
    "THUMBS_UP",
    "THUMBS_UP",

    # Mão desaparece da câmera
    "UNKNOWN",
    "UNKNOWN",
    "UNKNOWN",
    "UNKNOWN",
    "UNKNOWN",

    # Novo reconhecimento
    "PINCH_INDEX",
    "PINCH_INDEX",
    "PINCH_INDEX",
    "PINCH_INDEX",
    "PINCH_INDEX"
]

print("\nTESTE DE TRANSICAO ENTRE GESTOS\n")

for frame, detected in enumerate(sequence, start=1):

    result = stabilizer.update(detected)

    print(
        f"Frame: {frame:02d} | "
        f"Detectado: {detected:12} | "
        f"Ativo: {str(result['active_gesture']):12} | "
        f"Candidato: {str(result['candidate']):12} | "
        f"Contagem: {result['count']} | "
        f"Evento: {result['event']}"
    )

print("\nTESTE FINALIZADO.")