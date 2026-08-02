# Auto CmdCam - Enterprise Anthropometric Hand Biometric Security Daemon

[![Python 3.11](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10.14-green.svg)](https://google.github.io/mediapipe/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.x-red.svg)](https://opencv.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-Welcome-brightgreen.svg)](https://github.com/manfullwel/reconize_hand/pulls)

> 🌐 **Language / Idioma**: [ **English 🇺🇸** ] | [ **Português 🇧🇷** (#-versão-em-português-br) ]

**Auto CmdCam** is an enterprise-grade Windows security daemon engineered with **3D Computer Vision**, **Deterministic Vector Physics**, and **Forensic Anthropometric Biometrics**. It automatically locks your workstation when the authorized user executes a **Closed Fist (✊)** gesture in front of a standard webcam.

---

## 📸 Visual Demo & Real-Time Performance

| Authorized Closed Fist (✊) - **LOCK EXECUTED** | Rejected Gesture / Thumbs Up (👍) - **LOCK PREVENTED** |
| :---: | :---: |
| ![Authorized Closed Fist](docs/images/fist_autenticado.png) | ![Rejected Thumbs Up](docs/images/joinha_rejeitado.png) |
| **Status**: `CLOSED FIST VERIFIED` | **Status**: `THUMB REJECTED` |
| **Biometrics**: `BIO: AUTHENTICATED (93%)` | **3D Physics**: Rejected via Thumb Elevation Gate |
| **Action**: Triggers `LockWorkStation()` | **Action**: Workstation remains unlocked |

---

## 🚀 Key Technical Innovations

1. **User-Exclusive Anthropometric Biometric Matrix ($R_1 \dots R_6$)**:
   - Extracts unique bone length ratios ($R_1 \dots R_6$) of your hand.
   - **Anti-Trolling Protection**: Responds **ONLY** to the registered user's hand. Coworkers or unauthorized third parties attempting the gesture are automatically rejected (`BIO: REJECTED`).

2. **360° Spherical & Chirality Invariance**:
   - Fully supports both **Right Hand** and **Left Hand**.
   - Highly resilient against diagonal tilts, edge-on rotations, and 360° profile twists without bounding box collapse.

3. **Deterministic Hard Physics Gate**:
   - Strict vector constraints prevent false positive triggers caused by **Thumbs Up (👍)**, **Back of Hand (Dorsal View)**, or casual hand movements.

4. **Zero-Trust Ephemeral Edge Privacy (GDPR / LGPD Compliant)**:
   - Frames are processed 100% locally in RAM and discarded immediately in milliseconds. Zero video recording or cloud data streaming.

---

## 🎓 Step-by-Step Usage Guide

### Step 1: Calibrate Your Hand (Interactive AI Scanner)

Calibrate your unique hand matrix by running:

```powershell
.venv\Scripts\python.exe -m src.main --scan-hand
```

1. Hold your hand in front of the webcam.
2. Press the **`S`** key to capture hand landmarks and save calibration snapshots.
3. Press **`Q`** to finish. The system automatically computes your unique **Biometric Signature ($R_1 \dots R_6$)** stored in `config/user_biometric_signature.json`.

---

### Step 2: Live Visual HUD Preview & Real-Time Training

Launch the interactive HUD mode to monitor real-time perception:

```powershell
.venv\Scripts\python.exe -m src.main --debug --gesture FIST --debounce 4
```

* **Green HUD Box (`BIO: AUTHENTICATED`)**: Indicates >85% biometric match and valid physical closed fist geometry.
* **Red HUD Box (`THUMB: REJECTED`)**: Indicates extended thumb, back-of-hand orientation, or unauthorized hand proportions.
* **On-the-Fly Training**: Press **`S`** at any time during preview to record new frames and fine-tune the algorithm instantly!

---

### Step 3: Run as Background Daemon

Run silently as a background service without a console window:

```powershell
.venv\Scripts\pythonw.exe run_daemon.pyw
```

---

## 🔮 Version 2.0 Roadmap & Call for Collaborators

We are expanding **Auto CmdCam** into a next-generation **Touchless Biosafety & Computer Vision Framework**. We are actively seeking **AI Researchers**, **Computer Vision Engineers**, and **Cybersecurity Contributors** to collaborate on Version 2.0!

### 🌟 Planned V2.0 R&D Goals:

- [ ] **Touchless Palmprint & Line Extraction**: High-resolution principal palm line recognition (Life, Head, Heart lines) using Gabor filters and Canny edge algorithms for contactless 2D/3D palm biometrics.
- [ ] **Remote Photoplethysmography (rPPG Liveness Detection)**: Micro-coloration blood pulse tracking via RGB webcam to prevent 2D photo, video playback, and silicone mask spoofing.
- [ ] **Dynamic Gesture MFA (Multi-Factor Passcodes)**: Sequential gesture passcodes (e.g., *Open Palm $\rightarrow$ Closed Fist $\rightarrow$ Peace Sign*) for authorizing sensitive financial or infrastructure commands.
- [ ] **Proximity & Active Depth Auto-Lock**: Automatic workstation lock upon user step-away detection (>1.5m distance).

🤝 **Want to contribute?** Open an Issue, submit a Pull Request, or join the discussion in [GitHub Issues](https://github.com/manfullwel/reconize_hand/issues)!

---

## 🧪 Automated Unit Test Suite

Run the comprehensive unit test suite:

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests
```

---

## 📄 License

Distributed under the **MIT License**. Open-source for personal and enterprise security applications.

---
---

# Versão em Português (BR)

**Auto CmdCam** é um daemon de cibersegurança em segundo plano para Windows que utiliza **Visão Computacional 3D**, **Física Vetorial Deterministica** e **Biometria Antropométrica Forense** para bloquear a estação de trabalho quando o usuário cadastrado realiza o gesto de **Punho Fechado (✊)** diante da câmera.

---

## 🎓 Tutorial Rápido de Uso

1. **Calibração Biométrica**:
   ```powershell
   .venv\Scripts\python.exe -m src.main --scan-hand
   ```
   Pressione **`S`** para salvar quadros da sua mão e **`Q`** para encerrar.

2. **Modo Preview com HUD Gráfico**:
   ```powershell
   .venv\Scripts\python.exe -m src.main --debug --gesture FIST --debounce 4
   ```

3. **Modo Silencioso (Daemon)**:
   ```powershell
   .venv\Scripts\pythonw.exe run_daemon.pyw
   ```
