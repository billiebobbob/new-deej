@echo off
echo ========================================
echo  DEEJ Sound Controller - Build .exe
echo ========================================
echo.

:: Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no encontrado. Instala Python desde https://python.org
    pause
    exit /b 1
)

:: Instalar dependencias
echo [1/3] Instalando dependencias...
pip install pyinstaller psutil pycaw comtypes pyserial --quiet

:: Build
echo [2/3] Compilando .exe...
cd /d "%~dp0configurator"
pyinstaller --onefile --windowed --name "DEEJ Sound Controller" --distpath "../dist" --workpath "../build" --specpath "../build" app.py

:: Resultado
echo.
if exist "..\dist\DEEJ Sound Controller.exe" (
    echo [3/3] Listo!
    echo.
    echo El ejecutable esta en:
    echo   %~dp0dist\DEEJ Sound Controller.exe
    echo.
    echo Puedes moverlo a cualquier lugar, pero debe estar en la misma
    echo carpeta que las carpetas "firmware\" y "host\"
) else (
    echo [ERROR] No se pudo generar el .exe. Revisa los errores arriba.
)

echo.
pause
