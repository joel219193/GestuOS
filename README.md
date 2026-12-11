# GestuOS

## Sistema de Interação Computacional por Gestos e Comandos de Voz

O **GestuOS** é um sistema acadêmico de interação humano-computador que combina reconhecimento de gestos manuais e comandos de voz para controlar aplicações e executar ações no computador.

O projeto utiliza Python, visão computacional e reconhecimento de fala. A proposta é oferecer uma forma alternativa e complementar de interação, na qual os gestos acionam comandos e a voz permite informar conteúdos ou instruções mais elaboradas.

> O GestuOS utiliza o modelo pré-treinado Google MediaPipe Gesture Recognizer. O projeto não desenvolve nem treina um modelo próprio de inteligência artificial.

## Funcionalidades

- Captura de vídeo por webcam e reconhecimento de gestos manuais.
- Estabilização temporal dos gestos: são exigidos 10 quadros consecutivos para validar um gesto; a liberação utiliza 5 quadros.
- Reconhecimento de comandos de voz em português brasileiro (`pt-BR`).
- Gerenciamento de contexto para interpretar os gestos conforme a aplicação ativa.
- Controle de aplicações por gestos e voz.
- Interface gráfica para iniciar, acompanhar e encerrar o runtime do GestuOS.
- Registro de eventos e geração de métricas em arquivos CSV na pasta `data/resultados/`.

## Aplicações e comandos

Os comandos disponíveis dependem do contexto ativo. Os principais fluxos implementados são:

### Troca de aplicação

- `CLOSED_FIST`: solicita a troca de aplicação.
- Em seguida, o usuário informa por voz a aplicação desejada: navegador, Word, PowerPoint ou e-mail.

### Navegador

- `Pointing_Up`: movimenta o cursor.
- `VICTORY`: clique esquerdo.
- `THUMBS_DOWN`: clique direito.
- `OPEN_HAND`: ativa a rolagem vertical.
- `I_LOVE_YOU`: retorna à página anterior.
- `THUMBS_UP`: solicita por voz um endereço ou uma pesquisa.

O sistema trata endereços ditados com a palavra “ponto” e permite solicitar pesquisas por voz.

### Microsoft Word

- `THUMBS_UP`: inicia o ditado.
- `THUMBS_DOWN`: ativa o modo de comandos de voz.
- `OPEN_HAND`: salva o documento.
- `VICTORY`: insere novo parágrafo.
- `I_LOVE_YOU`: executa a tecla `Esc`.

Durante o ditado, há tratamento de comandos de pontuação, incluindo vírgula, ponto, ponto parágrafo, dois-pontos, ponto e vírgula, interrogação, exclamação e parênteses. Entre os comandos de voz disponíveis estão “substituir” e “tecla Tab”.

### PowerPoint

- `THUMBS_DOWN`: ativa o fluxo de seleção de uma apresentação disponível na pasta `apresentacoes`, por comando de voz.
- `THUMBS_UP`: inicia a apresentação que foi aberta.
- `OPEN_HAND`: avança um slide.
- `VICTORY`: retorna ao slide anterior.

### E-mail

- `THUMBS_DOWN`: inicia a composição por voz.
- O usuário informa destinatário, assunto e corpo da mensagem.
- O sistema solicita confirmação dos campos e apresenta uma revisão antes do envio.
- O envio só ocorre após confirmação explícita.

## Tecnologias

| Tecnologia | Utilização |
|---|---|
| Python | Linguagem principal |
| OpenCV | Captura e processamento de imagens |
| Google MediaPipe Gesture Recognizer | Reconhecimento de gestos manuais |
| NumPy | Operações numéricas |
| SpeechRecognition | Interface de reconhecimento de fala |
| SoundDevice | Captura de áudio pelo microfone |
| PyAutoGUI | Automação de teclado e mouse |
| PySide6 | Interface gráfica |
| Git e GitHub | Controle de versão e hospedagem do código |

## Estrutura do projeto

```text
GestuOS/
├── gui/                         # Componentes da interface gráfica
├── models/                      # Modelo MediaPipe utilizado pelo sistema
├── src/                         # Reconhecimento, voz e controladores
├── data/
│   └── resultados/              # Métricas geradas durante a execução
├── gui_main.py                  # Ponto de entrada oficial da interface gráfica
├── main.py                      # Runtime e lógica principal do GestuOS
├── requirements.txt             # Dependências Python
├── .env                         # Credenciais locais (não versionar)
├── .gitignore
├── .gitattributes
└── README.md
```

O arquivo `gui_main.py` é o inicializador recomendado para uso. Ele apresenta a interface gráfica e aciona o runtime implementado em `main.py`. O arquivo `main.py` é mantido como núcleo do sistema e também possui ponto de entrada próprio para execução independente.

## Requisitos

- Windows 10 ou 11.
- Python 3.11.
- Webcam.
- Microfone.
- Conexão com a internet para o reconhecimento de fala do Google.
- Microsoft Word e PowerPoint instalados para utilizar as respectivas integrações.
- Modelo `models/gesture_recognizer.task` presente no caminho esperado pelo projeto.

## Instalação

Abra o PowerShell na pasta raiz do projeto e execute:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Se o PowerShell impedir a ativação do ambiente virtual por política de execução, utilize o comando abaixo para liberar a execução apenas na sessão atual:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Configuração do envio de e-mail

O envio de e-mails utiliza o Gmail SMTP. Crie um arquivo `.env` na raiz do projeto com as seguintes variáveis:

```dotenv
GESTUOS_EMAIL_USER=seu_email@gmail.com
GESTUOS_EMAIL_APP_PASSWORD=sua_senha_de_aplicativo
```

Utilize uma senha de aplicativo do Google, quando exigida pela configuração da conta. **Não compartilhe nem versione o arquivo `.env`**. O `.gitignore` do projeto deve mantê-lo fora do Git.

## Execução

Para iniciar a interface gráfica oficial:

```powershell
python gui_main.py
```

O runtime principal também pode ser iniciado diretamente:

```powershell
python main.py
```

## Métricas e resultados

Durante a execução, o GestuOS gera arquivos CSV na pasta `data/resultados/`. Esses arquivos registram informações de execução, reconhecimento, estabilização, eventos e comandos. Os resultados são utilizados para acompanhamento e análise experimental.

Os arquivos CSV gerados localmente são ignorados pelo Git conforme a configuração atual do `.gitignore`. Preserve separadamente os resultados que forem selecionados para análise ou anexos acadêmicos.

## Limitações conhecidas

- O reconhecimento de fala utiliza o serviço Google e depende de conexão com a internet.
- A qualidade do reconhecimento de gestos pode variar conforme iluminação, enquadramento, distância e posicionamento da mão.
- As automações de teclado, mouse e aplicações foram desenvolvidas para o ambiente Windows e dependem da disponibilidade e configuração dos aplicativos controlados.
- O envio de e-mail depende de credenciais válidas e da configuração de segurança da conta Gmail.
- O sistema foi validado funcionalmente em ambiente controlado; os testes realizados não equivalem a uma avaliação formal de usabilidade com participantes.

## Contexto acadêmico

O GestuOS foi desenvolvido como trabalho acadêmico na área de interação humano-computador. Sua contribuição está na integração funcional de reconhecimento de gestos e comandos de voz em uma arquitetura modular, com estabilização temporal, gerenciamento de contexto e controladores para aplicações de uso cotidiano.

O projeto não propõe um novo algoritmo de reconhecimento nem um modelo próprio de inteligência artificial. Ele demonstra a viabilidade técnica de combinar tecnologias existentes em uma solução integrada.

---

**GestuOS — Sistema de Interação Computacional por Gestos e Comandos de Voz.**
