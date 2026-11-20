import cv2
import time

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

if not camera.isOpened():
    print("Erro ao abrir a webcam.")
    exit()

print("Teste iniciado. Pressione ESC para sair.")

inicio = time.time()
contador = 0
fps = 0

while True:

    sucesso, frame = camera.read()

    if not sucesso:
        print("Falha na captura.")
        break

    contador += 1
    tempo_atual = time.time()

    if tempo_atual - inicio >= 1:
        fps = contador / (tempo_atual - inicio)
        contador = 0
        inicio = tempo_atual

    cv2.putText(
        frame,
        f"FPS: {fps:.1f}",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 0),
        2
    )

    cv2.imshow("GestuOS - Teste de Camera", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

camera.release()
cv2.destroyAllWindows()