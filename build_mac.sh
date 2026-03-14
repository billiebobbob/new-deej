#!/bin/bash
echo "========================================"
echo " DEEJ Sound Controller - Build Mac .app"
echo "========================================"
echo

# Verificar Python
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python3 no encontrado. Instala desde https://python.org"
    exit 1
fi

# Instalar dependencias
echo "[1/3] Instalando dependencias..."
pip3 install pyinstaller psutil pyserial --quiet

# Build
echo "[2/3] Compilando .app..."
cd "$(dirname "$0")/configurator"
python3 -m PyInstaller \
    --onefile \
    --windowed \
    --name "DEEJ Sound Controller" \
    --distpath "../dist" \
    --workpath "../build" \
    --specpath "../build" \
    app.py

echo
if [ -d "../dist/DEEJ Sound Controller.app" ]; then
    echo "[3/3] Listo!"
    echo
    echo "La app está en:"
    echo "  $(cd .. && pwd)/dist/DEEJ Sound Controller.app"
    echo
    echo "Arrastrala a /Applications o ejecutala directo."
else
    echo "[ERROR] No se pudo generar el .app. Revisa los errores arriba."
fi
