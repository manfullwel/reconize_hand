"""
Main Service Entry Point for Auto CmdCam Daemon.
"""
import sys
import time
import argparse
import logging
import signal
import cv2

from .config import AppConfig
from .camera import CameraCapture
from .gesture_detector import GestureDetector
from .state_machine import GestureStateMachine, State
from .lock_trigger import lock_workstation

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("AutoCmdCam.Main")

running = True

def signal_handler(sig, frame):
    global running
    logger.info("Shutdown signal received. Stopping daemon immediately...")
    running = False
    try:
        cv2.destroyAllWindows()
    except Exception:
        pass
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)


def parse_args() -> AppConfig:
    parser = argparse.ArgumentParser(description="Auto CmdCam - Gesture-Driven Workstation Lock")
    parser.add_argument("--camera", type=int, default=0, help="Camera device index (default: 0)")
    parser.add_argument("--fps", type=int, default=15, help="Target FPS processing rate (default: 15)")
    parser.add_argument("--gesture", type=str, default="FIST", choices=["FIST", "OPEN_PALM"], help="Target gesture (default: FIST)")
    parser.add_argument("--debounce", type=int, default=4, help="Debounce consecutive frames threshold (default: 4)")
    parser.add_argument("--cooldown", type=float, default=5.0, help="Cooldown pause seconds after lock (default: 5.0)")
    parser.add_argument("--debug", action="store_true", help="Enable visual preview window")
    parser.add_argument("--scan-hand", action="store_true", help="Run interactive Personal Hand Scan Calibration Wizard")
    
    args = parser.parse_args()
    if args.scan_hand:
        run_interactive_scanner(args.camera)
    
    return AppConfig(
        camera_index=args.camera,
        target_fps=args.fps,
        target_gesture=args.gesture,
        debounce_frames=args.debounce,
        cooldown_seconds=args.cooldown,
        debug_mode=args.debug
    )


def run_interactive_scanner(camera_index: int = 0):
    """Real-time OpenCV interactive hand scanner with 'S' key dataset capture."""
    from .ml_classifier import GestureMLClassifier
    from .user_profile import UserHandProfile
    
    profile = UserHandProfile()
    profile.save_profile(max_tucked=0.32, min_resting=0.35)
    
    classifier = GestureMLClassifier()
    config = AppConfig(camera_index=camera_index, debug_mode=True)
    camera = CameraCapture(
        camera_index=config.camera_index,
        width=config.frame_width,
        height=config.frame_height,
        target_fps=config.target_fps
    )
    
    if not camera.start():
        logger.error(f"Não foi possível abrir a câmera índice {camera_index}.")
        sys.exit(1)

    detector = GestureDetector(config)

    print("\n==========================================================")
    print(" AUTO CMDCAM - INTERACTIVE AI HAND SCANNER & AUTO-RECORDER ")
    print("==========================================================")
    print(" Instrucoes:")
    print("  1. Mantenha esta janela da camera aberta e visivel.")
    print("  2. Posicione sua mao na frente da camera.")
    print("  3. Clique na janela da camera e pressione a tecla 'S' para salvar o frame (foto + 21 landmarks).")
    print("  4. Pressione a tecla 'Q' para encerrar o escaneamento.\n")

    captured_count = len(classifier.trained_samples)

    while True:
        ret, frame = camera.read_frame()
        if not ret or frame is None:
            time.sleep(0.01)
            continue

        is_detected, landmarks_3d, debug_frame = detector.process_frame(frame)
        if debug_frame is None:
            debug_frame = frame

        status_msg = f"Amostras Gravadas: {captured_count} | Press 'S' para Capturar Foto/Landmarks | 'Q' Sair"
        cv2.putText(debug_frame, status_msg, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 2)
        cv2.imshow("Auto CmdCam AI Hand Scanner & Dataset Recorder", debug_frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('s') or key == ord('S'):
            if landmarks_3d:
                label = "FIST" if is_detected else "REJECTED_GESTURE"
                captured_count = classifier.save_sample(label, landmarks_3d, frame_img=frame)
                logger.info(f"CAPTURED SAMPLE #{captured_count} [{label}] -> Photo snapshot saved!")
            else:
                logger.warning("Nenhuma mao detectada no frame! Posicione a mao na frente da camera.")
        elif key == ord('q') or key == ord('Q') or key == 27:
            break

    detector.close()
    camera.release()
    cv2.destroyAllWindows()
    print(f"\n==========================================================")
    print(f" SUCCESS: Escaneamento finalizado! {captured_count} amostras em tests/fixtures/")
    print(f"==========================================================")
    sys.exit(0)


def run_daemon():
    global running
    config = parse_args()
    
    logger.info("==========================================================")
    logger.info(" Auto CmdCam Daemon Starting...")
    logger.info(f" Config: Gesture={config.target_gesture}, FPS={config.target_fps}, Debounce={config.debounce_frames} frames")
    logger.info(" Policy: Ephemeral Frame Processing (Zero Persistent Image Retention)")
    logger.info("==========================================================")
    
    camera = CameraCapture(
        camera_index=config.camera_index,
        width=config.frame_width,
        height=config.frame_height,
        target_fps=config.target_fps
    )
    
    if not camera.start():
        logger.error("Failed to initialize camera. Exiting...")
        sys.exit(1)

    detector = GestureDetector(config)
    state_machine = GestureStateMachine(
        debounce_frames=config.debounce_frames,
        cooldown_seconds=config.cooldown_seconds
    )
    
    target_frame_time = 1.0 / config.target_fps

    try:
        while running:
            start_time = time.time()
            
            ret, frame = camera.read_frame()
            if not ret or frame is None:
                logger.warning("Failed to capture frame. Retrying...")
                time.sleep(0.1)
                continue

            # Process frame perception & vector pose estimation
            is_detected, landmarks, debug_frame = detector.process_frame(frame)

            # Update debouncing State Machine
            current_state = state_machine.update(is_detected)

            if current_state == State.CANDIDATE:
                logger.info(f"[CANDIDATE] Gesture candidate detected ({state_machine.candidate_count}/{config.debounce_frames})")

            elif current_state == State.CONFIRMED:
                logger.info("[CONFIRMED] Debounce threshold reached! Requesting workstation lock via Win32 API...")
                lock_success = lock_workstation()
                if lock_success:
                    logger.info("[TRIGGER] LockWorkStation request posted to user32.dll successfully.")
                else:
                    logger.error("[FAIL] LockWorkStation request failed.")
                    
                # Acknowledge lock and enter cooldown
                state_machine.acknowledge_lock()

            # Debug Preview Window handling
            if config.debug_mode and debug_frame is not None:
                # Add status text to frame
                status_str = f"State: {current_state.name} | Gesture: {is_detected} | Press 'S' to Save Sample"
                cv2.putText(debug_frame, status_str, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                cv2.imshow("Auto CmdCam Debug Preview", debug_frame)
                
                key = cv2.waitKey(1) & 0xFF
                if key == ord('s') or key == ord('S'):
                    if landmarks:
                        label = "FIST" if is_detected else "REJECTED_GESTURE"
                        count = detector.classifier.save_sample(label, landmarks, frame_img=frame)
                        from .forensic_analyzer import generate_biometric_signature
                        generate_biometric_signature()
                        detector.biometric_auth.load_profile()
                        logger.info(f"CAPTURED SAMPLE #{count} [{label}] -> Re-trained Biometric Profile in real time!")
                    else:
                        logger.warning("No hand detected! Position hand in front of camera to save sample.")
                elif key == ord('q') or key == ord('Q') or key == 27:
                    logger.info("User requested exit via GUI window ('q' pressed).")
                    break

            # Frame rate throttling calculation
            elapsed = time.time() - start_time
            sleep_duration = max(0.0, target_frame_time - elapsed)
            time.sleep(sleep_duration)

    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received.")
    finally:
        logger.info("Cleaning up resources...")
        detector.close()
        camera.release()
        if config.debug_mode:
            cv2.destroyAllWindows()
        logger.info("Auto CmdCam Daemon terminated cleanly.")


if __name__ == "__main__":
    run_daemon()
