# GestuOS

### Sistema de Interação Computacional por Reconhecimento de Gestos Manuais

O **GestuOS** é um projeto acadêmico de desenvolvimento de um sistema de interação humano-computador baseado no reconhecimento de gestos manuais por meio de visão computacional.

A proposta é permitir que usuários executem comandos e interajam com o computador utilizando movimentos e posições das mãos capturados por uma câmera.

O projeto utiliza Python e bibliotecas de visão computacional e aprendizado de máquina para detectar mãos, identificar gestos e, futuramente, associá-los a ações configuráveis no sistema operacional.

---

## Objetivo

Desenvolver um sistema modular de reconhecimento de gestos manuais capaz de interpretar movimentos realizados diante de uma câmera e transformá-los em comandos computacionais.

O desenvolvimento busca avaliar aspectos como:

- Precisão no reconhecimento dos gestos.
- Tempo de resposta do sistema.
- Estabilidade durante a execução.
- Desempenho computacional.
- Influência das condições de iluminação e posicionamento das mãos.
- Possibilidades de aplicação em interfaces de interação humano-computador.

## Tecnologias utilizadas

| Tecnologia | Aplicação |
|---|---|
| Python | Linguagem principal |
| OpenCV | Captura e processamento de imagens |
| MediaPipe | Detecção e rastreamento das mãos |
| NumPy | Operações numéricas |
| Git | Controle de versão |
| GitHub | Hospedagem e gerenciamento do código |

## Arquitetura do projeto

O GestuOS está sendo desenvolvido com uma arquitetura modular, buscando separar as responsabilidades de captura de imagens, rastreamento das mãos, reconhecimento de gestos e execução de comandos.

Estrutura atual:

```text
GestuOS/
├── docs/
│   ├── pesquisa/
│   ├── fundamentacao/
│   ├── arquitetura/
│   └── resultados/
├── src/
│   ├── __init__.py
│   ├── hand_tracking.py
│   └── gesture_recognition.py
├── tests/
│   ├── teste_camera.py
│   ├── teste_hand_tracking.py
│   └── teste_gesture_recognition.py
├── data/
├── requirements.txt
├── README.md
└── main.py
```

## Funcionalidades implementadas

Até o momento, foram desenvolvidos:

- Captura de imagens em tempo real por webcam.
- Detecção e rastreamento das mãos utilizando MediaPipe.
- Identificação dos 21 pontos de referência (landmarks) da mão.
- Reconhecimento inicial de gestos manuais:
  - Mão aberta (`OPEN_HAND`).
  - Punho fechado (`CLOSED_FIST`).
  - Polegar para cima (`THUMBS_UP`).
  - Pinça entre polegar e indicador (`PINCH_INDEX`).
  - Pinça entre polegar e dedo médio (`PINCH_MIDDLE`).
  - Gesto não identificado (`UNKNOWN`).

## Etapas futuras

O desenvolvimento seguirá uma abordagem incremental, contemplando:

1. Aprimoramento da precisão e estabilidade do reconhecimento de gestos.
2. Implementação de mecanismos de estabilização temporal.
3. Associação dos gestos a comandos do sistema operacional.
4. Desenvolvimento de uma interface de configuração.
5. Avaliação de desempenho e realização de testes experimentais.
6. Documentação dos resultados e elaboração da monografia.

## Avaliação experimental

O desempenho do sistema será investigado por meio de experimentos e métricas como:

- Frames por segundo (FPS).
- Latência de processamento.
- Tempo de inferência.
- Taxa de reconhecimento correto.
- Ocorrência de falsos positivos.
- Consumo de recursos computacionais.

Os resultados serão registrados e analisados ao longo do desenvolvimento.

## Contexto acadêmico

O GestuOS dá continuidade a uma experiência acadêmica anterior com reconhecimento de gestos manuais por visão computacional.

O protótipo anterior serve como referência para a evolução da solução, que está sendo reorganizada e ampliada com uma arquitetura modular, novos mecanismos de reconhecimento e uma metodologia de avaliação experimental.

## Status do projeto

**Em desenvolvimento.**

Este repositório registra a evolução do projeto, suas implementações e os resultados obtidos durante as etapas de desenvolvimento.

---

*GestuOS — Interação computacional por meio de gestos manuais.*