"""
DEEJ Sound Controller - Host Script
Windows & macOS compatible

Receives UDP packets from ESP32 and maps channels to audio volumes:
  Channel 0 → slider 0 (configurable)
  Channel 1 → slider 1 (configurable)
  Channel 2 → slider 2 (configurable)
  Channel 3 → encoder  (microphone volume)
  Channel 4 → mute flag (1023 = muted, 0 = unmuted)

Requirements:
  pip install pycaw comtypes        # Windows only
  pip install pyobjc-framework-AVFoundation  # macOS only
"""

import socket
import sys
import platform
import time
import logging

# ─── CONFIG ─────────────────────────────────────────────────────────────────
UDP_IP   = "0.0.0.0"   # Escuchar en todas las interfaces
UDP_PORT = 16990        # Mismo puerto que el firmware

# Mapeo de canales 0-2 (sliders) a aplicaciones/dispositivos
# Windows: usar nombre del proceso (.exe) o "master", "system"
# macOS:   usar nombre de la app o "master"
SLIDER_MAPPING = {
    0: "master",        # Slider 0 → volumen maestro
    1: "chrome.exe",    # Slider 1 → Chrome   (Windows: .exe / macOS: "Google Chrome")
    2: "spotify.exe",   # Slider 2 → Spotify  (Windows: .exe / macOS: "Spotify")
    # Canal 3 y 4 son siempre mic volume y mute — no se configuran aquí
}

LOG_LEVEL = logging.INFO   # Cambiar a logging.DEBUG para ver todos los paquetes

# ─── LOGGING ────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=LOG_LEVEL,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("deej")

# ─── PLATFORM DETECTION ─────────────────────────────────────────────────────
IS_WINDOWS = platform.system() == "Windows"
IS_MAC     = platform.system() == "Darwin"

if not IS_WINDOWS and not IS_MAC:
    log.error("Sistema operativo no soportado: %s", platform.system())
    sys.exit(1)

# ─── WINDOWS AUDIO (pycaw) ──────────────────────────────────────────────────
if IS_WINDOWS:
    try:
        from ctypes import POINTER, cast
        import comtypes
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume, ISimpleAudioVolume
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities
    except ImportError:
        log.error("Instala las dependencias: pip install pycaw comtypes")
        sys.exit(1)

    def get_master_volume():
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        return cast(interface, POINTER(IAudioEndpointVolume))

    _master_vol = get_master_volume()

    def set_app_volume_windows(target: str, level: float):
        """level: 0.0 - 1.0"""
        if target == "master":
            _master_vol.SetMasterVolumeLevelScalar(level, None)
            return

        sessions = AudioUtilities.GetAllSessions()
        for session in sessions:
            if session.Process and session.Process.name().lower() == target.lower():
                vol = session._ctl.QueryInterface(ISimpleAudioVolume)
                vol.SetMasterVolume(level, None)
                return
        log.debug("Proceso no encontrado: %s", target)

    def set_mic_volume_windows(level: float):
        """Controla el volumen del micrófono predeterminado. level: 0.0 - 1.0"""
        try:
            mic = AudioUtilities.GetMicrophone()
            interface = mic.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            mic_vol = cast(interface, POINTER(IAudioEndpointVolume))
            mic_vol.SetMasterVolumeLevelScalar(level, None)
        except Exception as e:
            log.error("Error controlando micrófono: %s", e)

    def set_mic_mute_windows(muted: bool):
        try:
            mic = AudioUtilities.GetMicrophone()
            interface = mic.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            mic_vol = cast(interface, POINTER(IAudioEndpointVolume))
            mic_vol.SetMute(int(muted), None)
        except Exception as e:
            log.error("Error en mute del micrófono: %s", e)

# ─── MACOS AUDIO (osascript / CoreAudio) ────────────────────────────────────
if IS_MAC:
    import subprocess
    import re

    def _run(cmd: list[str]) -> str:
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.stdout.strip()

    def set_app_volume_mac(target: str, level: float):
        """level: 0.0 - 1.0"""
        vol_0_100 = int(level * 100)
        if target == "master":
            script = f"set volume output volume {vol_0_100}"
            subprocess.run(["osascript", "-e", script], capture_output=True)
            return
        # Intentar controlar volumen de una app específica por AppleScript
        script = f'tell application "{target}" to set sound volume to {vol_0_100}'
        result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
        if result.returncode != 0:
            log.debug("No se pudo controlar volumen de '%s': %s", target, result.stderr.strip())

    def set_mic_volume_mac(level: float):
        """Controla el volumen de entrada (micrófono). level: 0.0 - 1.0"""
        vol_0_100 = int(level * 100)
        script = f"set volume input volume {vol_0_100}"
        subprocess.run(["osascript", "-e", script], capture_output=True)

    def set_mic_mute_mac(muted: bool):
        """Toggle mute del micrófono en macOS."""
        # macOS no tiene mute nativo de mic por AppleScript puro,
        # lo simulamos poniendo volumen a 0 o restaurando
        if muted:
            set_mic_volume_mac(0.0)
        # Si unmute, no restauramos automáticamente — el encoder lo hará

# ─── UNIFIED API ────────────────────────────────────────────────────────────
def set_volume(target: str, level: float):
    level = max(0.0, min(1.0, level))
    if IS_WINDOWS:
        set_app_volume_windows(target, level)
    else:
        set_app_volume_mac(target, level)

def set_mic_volume(level: float):
    level = max(0.0, min(1.0, level))
    if IS_WINDOWS:
        set_mic_volume_windows(level)
    else:
        set_mic_volume_mac(level)

def set_mic_mute(muted: bool):
    if IS_WINDOWS:
        set_mic_mute_windows(muted)
    else:
        set_mic_mute_mac(muted)

# ─── STATE ──────────────────────────────────────────────────────────────────
last_values = {}   # canal → último valor recibido (0-1023)
last_muted  = None

# ─── PROCESS PACKET ─────────────────────────────────────────────────────────
def process_packet(data: str):
    global last_muted

    parts = data.strip().split("|")
    if len(parts) != 5:
        log.warning("Paquete inválido (esperaba 5 valores): %s", data.strip())
        return

    try:
        values = [int(p) for p in parts]
    except ValueError:
        log.warning("Paquete con valores no numéricos: %s", data.strip())
        return

    log.debug("Recibido: %s", "|".join(map(str, values)))

    # Sliders (canales 0-2)
    for ch, raw in enumerate(values[:3]):
        if target := SLIDER_MAPPING.get(ch):
            if last_values.get(ch) != raw:
                last_values[ch] = raw
                level = raw / 1023.0
                set_volume(target, level)
                log.info("Slider %d → %s: %.0f%%", ch, target, level * 100)

    # Encoder → mic volume (canal 3)
    enc_raw = values[3]
    if last_values.get(3) != enc_raw:
        last_values[3] = enc_raw
        level = enc_raw / 1023.0
        set_mic_volume(level)
        log.info("Encoder (mic): %.0f%%", level * 100)

    # Mute toggle (canal 4)
    muted = values[4] >= 512  # 1023 = muted, 0 = unmuted
    if muted != last_muted:
        last_muted = muted
        set_mic_mute(muted)
        log.info("Micrófono: %s", "SILENCIADO" if muted else "ACTIVO")

# ─── MAIN ───────────────────────────────────────────────────────────────────
def main():
    log.info("DEEJ Sound Controller iniciando...")
    log.info("Sistema: %s", platform.system())
    log.info("Escuchando UDP en %s:%d", UDP_IP, UDP_PORT)
    log.info("Mapeo de sliders: %s", SLIDER_MAPPING)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((UDP_IP, UDP_PORT))
    sock.settimeout(2.0)  # Para poder Ctrl+C limpiamente

    log.info("Listo. Esperando datos del ESP32...")
    last_heartbeat = time.time()

    try:
        while True:
            try:
                data, addr = sock.recvfrom(256)
                process_packet(data.decode("utf-8", errors="ignore"))
                last_heartbeat = time.time()
            except socket.timeout:
                elapsed = time.time() - last_heartbeat
                if elapsed > 10:
                    log.warning("Sin datos del ESP32 por %.0f segundos. ¿Está encendido y conectado?", elapsed)
    except KeyboardInterrupt:
        log.info("Detenido por el usuario.")
    finally:
        sock.close()

if __name__ == "__main__":
    main()
