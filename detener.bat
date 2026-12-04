@echo off
rem Apaga el vigilante de Biblia por voz y el programa que vigila.
rem (Si no usas este archivo, solo queda el Administrador de tareas.)

set "PIDFILE=%~dp0biblia.pid"

if not exist "%PIDFILE%" (
    echo No hay ningun vigilante registrado. Quiza ya esta apagado.
    timeout /t 3 >nul
    exit /b 0
)

for /f "usebackq delims=" %%p in ("%PIDFILE%") do (
    rem Solo se cierra si ese PID es de verdad un Python (por si el
    rem numero quedo viejo y Windows se lo dio a otro programa).
    tasklist /FI "PID eq %%p" /NH 2>nul | find /I "python" >nul
    if not errorlevel 1 (
        taskkill /PID %%p /T /F >nul 2>&1
        echo Biblia por voz detenido.
    ) else (
        echo El vigilante ya no estaba en marcha.
    )
)

del "%PIDFILE%" >nul 2>&1
timeout /t 3 >nul
