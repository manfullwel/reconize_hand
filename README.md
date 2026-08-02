# Auto CmdCam - Sistema de Segurança Biométrica Antropométrica de Mão (Enterprise Edition)

[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10.14-green.svg)](https://google.github.io/mediapipe/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.x-red.svg)](https://opencv.org/)
[![License](https://img.shields.io/badge/License-Enterprise-blue.svg)]()

**Auto CmdCam** é um daemon de segurança em segundo plano para Windows que utiliza **Visão Computacional 3D**, **Física Vetorial Deterministica** e **Biometria Antropométrica Forense** para bloquear a estação de trabalho quando o usuário cadastrado realiza o gesto de **Punho Fechado (✊)** diante da câmera.

---

## 📸 Demonstração Visual & Tutorial de Resultados

| Punho Fechado Válido (✊) - **BLOQUEIO AUTORIZADO** | Gesto Rejeitado / Joinha (👍) - **BLOQUEIO IMPEDIDO** |
| :---: | :---: |
| ![Punho Fechado Autenticado](docs/images/fist_autenticado.png) | ![Joinha Rejeitado](docs/images/joinha_rejeitado.png) |
| **Status**: `PUNHO FECHADO OK` | **Status**: `POLEGAR: REJEITADO` |
| **Biometria**: `BIO: AUTENTICADO (93%)` | **Física 3D**: Rejeição por elevação do polegar |
| **Ação**: Bloqueia a tela (`LockWorkStation`) | **Ação**: Mantém a tela liberada |

---

## 🎓 Tutorial de Uso Passo a Passo

### Passo 1: Calibração da Sua Mão (Scanner Interativo)

Execute o comando interativo para calibrar a matriz antropométrica da sua mão:

```powershell
.venv\Scripts\python.exe -m src.main --scan-hand
```

1. Posicione sua mão aberta ou em punho fechado diante da webcam.
2. Pressione a tecla **`S`** no teclado para salvar fotos e capturar os 21 pontos tridimensionais (landmarks).
3. Pressione a tecla **`Q`** para encerrar. O sistema calcula automaticamente a sua **Assinatura Biométrica Única ($R_1 \dots R_6$)** em `config/user_biometric_signature.json`.

---

### Passo 2: Execução com HUD Visual (Modo Preview e Treinamento)

Para acompanhar o reconhecimento em tempo real com indicador gráfico:

```powershell
.venv\Scripts\python.exe -m src.main --debug --gesture FIST --debounce 4
```

* **Caixa Verde (`BIO: AUTENTICADO`)**: Indica que a biometria reconheceu a sua mão com mais de 85% de correspondência e que o gesto de punho fechado é fisicamente válido.
* **Caixa Vermelha (`POLEGAR: REJEITADO`)**: Indica que o polegar está para fora, a mão está de costas ou o gesto não pertence ao usuário cadastrado.
* **Captura Instantânea**: Pressione a tecla **`S`** durante o preview para adicionar novos quadros e treinar o algoritmo na hora!

---

### Passo 3: Execução em Segundo Plano (Modo Silencioso Daemon)

Para rodar como serviço invisível sem janela do terminal:

```powershell
.venv\Scripts\pythonw.exe run_daemon.pyw
```

---

## 🌟 Principais Recursos Técnicos

1. **Autenticação Biométrica Única por Mão**:
   - Extrai a **Matriz de Razões Osseias Antropométricas ($R_1 \dots R_6$)** exclusivas da mão do usuário.
   - Bloqueia a tela **apenas para a mão do usuário cadastrado**; mãos não autorizadas de terceiros são rejeitadas automaticamente.

2. **Invariância de Rotação 360° e Quiralidade**:
   - Funciona perfeitamente tanto para a **Mão Direita** quanto para a **Mão Esquerda**.
   - Resistente a inclinações e giros de 360° de perfil sem colapso da margem palmar.

3. **Portão Físico Geométrico Inviolável**:
   - Regra física determinística que impede falsos positivos com sinais de **Joinha (Thumbs Up 👍)**, **Costas da Mão (Visão Dorsal)** ou **Mão Aberta**.

4. **Ephemeral Frame Processing Policy**:
   - Os frames da câmera existem exclusivamente em RAM durante a inferência e são descartados imediatamente, garantindo total privacidade do usuário.

---

## 🧪 Suíte de Testes Automatizados

Para validar todos os 17 módulos de testes unitários:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests
```

---

## 📁 Estrutura do Projeto

```text
auto_cmdcam/
├── docs/
│   └── images/                  # Fotos de demonstração visual para o README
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
