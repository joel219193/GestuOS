from src.gesture_stabilizer import GestureStabilizer


stabilizer = GestureStabilizer(
    stable_frames=5,
    release_frames=5
)

# Simulação de uma sequência de quadros.
sequence = [
    "OPEN_HAND",
    "OPEN_HAND",
    "UNKNOWN",
    "OPEN_HAND",
    "OPEN_HAND",
    "OPEN_HAND",
    "OPEN_HAND",
    "OPEN_HAND",
    "OPEN_HAND",
    "OPEN_HAND",
    "UNKNOWN",
    "UNKNOWN",
    "UNKNOWN",
    "UNKNOWN",
    "UNKNOWN",
    "OPEN_HAND",
    "OPEN_HAND",
    "OPEN_HAND",
    "OPEN_HAND",
    "OPEN_HAND"
]

print("\nINICIANDO TESTE DE ESTABILIZAÇÃO\n")

for frame, detected in enumerate(sequence, start=1):

    result = stabilizer.update(detected)

    print(
        f"Frame: {frame:02d} | "
        f"Detectado: {detected:12} | "
        f"Ativo: {str(result['active_gesture']):12} | "
        f"Evento: {result['event']}"
    )

print("\nTESTE FINALIZADO.")