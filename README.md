# DEEJ Sound Controller — ESP32 WiFi

Controlador de volumen inalámbrico con 3 sliders y 1 encoder rotatorio para el micrófono.

## Hardware

| Componente       | Cantidad | Notas                              |
|------------------|----------|------------------------------------|
| ESP32            | 1        | Cualquier variante con WiFi        |
| Slider (potenciómetro lineal) | 3 | 10kΩ recomendado          |
| Encoder rotatorio KY-040 | 1  | Incluye pulsador para mute         |
| Batería LiPo 1S 650mAh   | 1  |                                    |
| TP4056 (cargador LiPo)   | 1  | Con protección de batería          |

## Conexiones ESP32

### Sliders
```
Slider 0:  GND — wiper → GPIO34 — 3.3V
Slider 1:  GND — wiper → GPIO35 — 3.3V
Slider 2:  GND — wiper → GPIO32 — 3.3V
```
> Usar 3.3V (NO 5V) en el ESP32 para el ADC.

### Encoder KY-040
```
CLK → GPIO25
DT  → GPIO26
SW  → GPIO27
VCC → 3.3V
GND → GND
```

### Batería
```
LiPo (+) → TP4056 BAT+
LiPo (-) → TP4056 BAT-
TP4056 OUT+ → ESP32 VIN (o pin de batería si tiene)
TP4056 USB  → cable micro-USB para cargar
```

## Firmware (ESP32)

1. Abrir `firmware/deej_esp32.ino` en Arduino IDE
2. Instalar librería (si no la tienes): no necesita librerías extra, WiFi y WiFiUdp vienen con el core ESP32
3. Editar las primeras líneas:
   ```cpp
   const char* WIFI_SSID     = "TU_SSID";
   const char* WIFI_PASSWORD = "TU_PASSWORD";
   const char* HOST_IP       = "192.168.1.100";  // IP de tu PC o Mac
   ```
4. Seleccionar placa: **ESP32 Dev Module**
5. Subir el firmware

> La IP de tu PC/Mac la ves con `ipconfig` (Windows) o `ifconfig` (macOS).

## Script Host (PC / Mac)

### Instalar dependencias

**Windows:**
```bash
pip install pycaw comtypes
```

**macOS:**
```bash
# No necesita dependencias extra, usa osascript nativo
```

### Configurar mapeo de sliders

Editar `host/deej_host.py`:
```python
SLIDER_MAPPING = {
    0: "master",        # Slider 0 → volumen maestro
    1: "chrome.exe",    # Slider 1 → Chrome (Windows) o "Google Chrome" (macOS)
    2: "spotify.exe",   # Slider 2 → Spotify
}
```

El encoder (canal 3) y el mute (canal 4) siempre controlan el micrófono.

### Ejecutar

```bash
python host/deej_host.py
```

## Protocolo UDP

El ESP32 envía paquetes al puerto **16990** con el formato:
```
slider0|slider1|slider2|encoder|mute\n
```
Ejemplo: `512|1023|0|768|0`

Valores de 0 a 1023. Canal 4: `0` = activo, `1023` = silenciado.

## Ahorro de batería

El firmware solo envía datos cuando hay cambios (threshold de ruido configurable con `NOISE_THRESHOLD`). Con 650mAh y envíos esporádicos, la autonomía es de varias horas. Para mayor duración se puede implementar deep sleep cuando no hay movimiento por X minutos.
