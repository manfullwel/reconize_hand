# Auto CmdCam - Sistema de Segurança Biométrica Antropométrica de Mão (Enterprise Edition)

[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10.14-green.svg)](https://google.github.io/mediapipe/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.x-red.svg)](https://opencv.org/)

**Auto CmdCam** é um daemon de segurança em segundo plano para Windows que utiliza **Visão Computacional**, **Física Vetorial Deterministica** e **Biometria Antropométrica Forense 3D** para bloquear a estação de trabalho quando o usuário cadastrado realiza o gesto de **Punho Fechado (✊)** diante da câmera.

---

## 🌟 Principais Recursos

1. **Autenticação Biométrica Única por Mão**:
   - Extrai a **Matriz de Razões Osseias Antropométricas ($R_1 \dots R_6$)** exclusivas da mão do usuário.
   - Bloqueia a tela **apenas para a mão do usuário cadastrado**; mãos não autorizadas de terceiros são rejeitadas automaticamente.

2. **Invariância de Rotação 360° e Quiralidade**:
   - Funciona perfeitamente tanto para a **Mão Direita** quanto para a **Mão Esquerda**.
   - Resistente a inclinações e giros de 360° de perfil sem colapso da margem palmar.

3. **Portão Físico Geométrico Inviolável**:
   - Regra física determinística que impede falsos positivos com sinais de **Joinha (Thumbs Up 👍)**, **Costas da Mão (Visão Dorsal)** ou **Mão Aberta**.

4. **Scanner Visual com Captura em Tempo Real (Tecla `S`)**:
   - Assistente interativo da câmera (`--scan-hand` ou `--debug`) que permite capturar snapshots e landmarks pressionando a tecla **`S`** com retreinamento biométrico instantâneo.

5. **Ephemeral Frame Processing Policy**:
   - Os frames da câmera existem exclusivamente em RAM durante a inferência e são descartados imediatamente, garantindo total privacidade do usuário.

---

## 🚀 Instalação e Configuração

### 1. Criar o Ambiente Virtual

Execute o script PowerShell fornecido:

```powershell
.\setup_env.ps1
```

Ou crie manualmente via Python 3.11:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## 💻 Como Usar

### 1. Rodar o Scanner da Mão (Calibração Biométrica)

```powershell
.venv\Scripts\python.exe -m src.main --scan-hand
```

* Mantenha a mão diante da câmera e pressione a tecla **`S`** para salvar amostras da sua mão.
* Pressione **`Q`** para encerrar e gerar a assinatura biométrica.

---

### 2. Rodar o Daemon no Modo Preview Visual (Debug HUD)

```powershell
.venv\Scripts\python.exe -m src.main --debug --gesture FIST --debounce 4
```

* Mostra o HUD visual com Bounding Box, indicador do polegar e pontuação da Biometria em tempo real.
* Pressione **`S`** a qualquer momento para salvar novos quadros e re-treinar a biometria na hora!

---

### 3. Rodar o Daemon em Segundo Plano (Silencioso)

```powershell
.venv\Scripts\pythonw.exe run_daemon.pyw
```

---

## 🧪 Executando os Testes Automatizados

Suíte completa com 17 testes unitários:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests
```

---

## 📁 Estrutura do Projeto

```text
auto_cmdcam/
├── src/
│   ├── main.py                  # Ponto de entrada do serviço e CLI
│   ├── geometry.py              # Geometria 3D, invariância palmar e pose
│   ├── gesture_detector.py      # Integração MediaPipe e HUD gráfico
│   ├── ml_classifier.py         # Classificador KNN por embeddings 3D
│   ├── forensic_analyzer.py     # Analisador biométrico de falanges
│   ├── biometric_authenticator.py# Autenticador por matriz antropométrica
│   ├── dataset_cleaner.py       # Sanitizador e auditor de datasets
│   ├── camera.py                # Captura da webcam (RAM ephemere)
│   ├── lock_trigger.py          # Chamada à Win32 API LockWorkStation()
│   ├── state_machine.py         # Máquina de estados finitos (Debouncing)
│   └── user_profile.py          # Gerenciador de perfil calibrado
├── config/                      # Perfis e assinaturas biométricas salvas
├── tests/                       # Suíte completa de testes unitários
├── requirements.txt             # Versões travadas das dependências
├── setup_env.ps1                # Setup automático em PowerShell
└── run_daemon.pyw               # Script de execução em segundo plano
```

---

## 📄 Licença

Desenvolvido para uso pessoal e enterprise com foco em segurança biométrica avançada.
