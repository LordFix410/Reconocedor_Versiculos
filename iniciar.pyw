"""
Vigilante de "Biblia por voz".

Abre main.py oculto (sin ventana de consola), lo vuelve a abrir si se
cae o si le toca el reinicio de cada hora, y guarda todo lo que antes
salía en la consola en  logs/biblia.log

Para que arranque con Windows: acceso directo en shell:startup que
apunte a pythonw.exe con este archivo como argumento, e "Iniciar en"
la carpeta del proyecto.  Para apagarlo a propósito: detener.bat

Va en la MISMA carpeta que main.py.
"""

import atexit
import ctypes
import os
import signal
import socket
import subprocess
import sys
import threading
import time
import traceback
from datetime import datetime


# ============================================================
# AJUSTES
# ============================================================

CARPETA = os.path.dirname(os.path.abspath(__file__))
SCRIPT = "main.py"

CARPETA_LOGS = os.path.join(CARPETA, "logs")
LOG = os.path.join(CARPETA_LOGS, "biblia.log")
MAX_LOG_BYTES = 5 * 1024 * 1024        # al pasar de esto: biblia.log.1

ARCHIVO_PID = os.path.join(CARPETA, "biblia.pid")
PUERTO_UNICO = 47653                   # solo para evitar dos vigilantes

ESPERA_INICIAL = 5.0     # al iniciar sesión, dar tiempo a audio/e-Sword
ESPERA_CAIDA = 2.0       # pausa tras una caída
CAIDAS_SEGUIDAS = 5      # si hay tantas caídas dentro de...
VENTANA_CAIDAS = 60.0    # ...estos segundos, la pausa se alarga a:
ESPERA_CAIDAS_REPETIDAS = 30.0

# Código con el que voz.py se cierra en el reinicio horario
CODIGO_REINICIO = 3


_detener = threading.Event()
_socket_unico = None


# ============================================================
# LOG
# ============================================================

def _log(mensaje):
    try:
        os.makedirs(CARPETA_LOGS, exist_ok=True)
        hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"[{hora}] vigilante: {mensaje}\n")
    except Exception:
        pass


def _rotar_log():
    """Solo se llama con el hijo apagado (nadie tiene el archivo abierto)."""
    try:
        if os.path.getsize(LOG) > MAX_LOG_BYTES:
            os.replace(LOG, LOG + ".1")
    except OSError:
        pass


# ============================================================
# UNA SOLA COPIA
# ============================================================

def _instancia_unica():
    """Reserva un puerto local; si ya está ocupado, ya hay un vigilante."""
    global _socket_unico

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        s.bind(("127.0.0.1", PUERTO_UNICO))
    except OSError:
        s.close()
        return False

    _socket_unico = s       # mientras viva el proceso, el puerto es suyo
    return True


# ============================================================
# EL HIJO NO DEBE SOBREVIVIR AL VIGILANTE (solo Windows)
# ============================================================
# Si alguien cierra el vigilante desde el Administrador de tareas,
# main.py se cerraría con él. Si no, quedaría suelto y el siguiente
# vigilante abriría una segunda copia: dos micrófonos y teclas dobles.

class _Job:

    def __init__(self, k32, manejador):
        self.k32 = k32
        self.manejador = manejador

    def asignar(self, proceso):
        ok = self.k32.AssignProcessToJobObject(
            self.manejador, int(proceso._handle)
        )

        if not ok:
            raise OSError(ctypes.get_last_error())


def _crear_job():

    if os.name != "nt":
        return None

    try:
        from ctypes import wintypes

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)

        class BASICA(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", wintypes.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", wintypes.DWORD),
                ("SchedulingClass", wintypes.DWORD),
            ]

        class CONTADORES(ctypes.Structure):
            _fields_ = [
                (n, ctypes.c_uint64) for n in (
                    "ReadOperationCount", "WriteOperationCount",
                    "OtherOperationCount", "ReadTransferCount",
                    "WriteTransferCount", "OtherTransferCount",
                )
            ]

        class EXTENDIDA(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", BASICA),
                ("IoInfo", CONTADORES),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        k32.CreateJobObjectW.restype = wintypes.HANDLE
        k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        k32.SetInformationJobObject.argtypes = [
            wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD
        ]
        k32.AssignProcessToJobObject.argtypes = [
            wintypes.HANDLE, wintypes.HANDLE
        ]

        job = k32.CreateJobObjectW(None, None)

        if not job:
            raise OSError(ctypes.get_last_error())

        info = EXTENDIDA()
        info.BasicLimitInformation.LimitFlags = 0x2000   # KILL_ON_JOB_CLOSE

        if not k32.SetInformationJobObject(
            job, 9, ctypes.byref(info), ctypes.sizeof(info)
        ):
            raise OSError(ctypes.get_last_error())

        return _Job(k32, job)

    except Exception as e:
        _log(f"aviso: no se pudo crear el job (el hijo podría "
             f"sobrevivir si se mata al vigilante a la fuerza): {e!r}")
        return None


# ============================================================
# LANZAR main.py
# ============================================================

def _python_hijo():
    """python.exe (con CREATE_NO_WINDOW no abre ventana); su salida
    redirigida a un archivo funciona mejor que con pythonw."""

    exe = sys.executable

    if os.path.basename(exe).lower() == "pythonw.exe":
        candidato = os.path.join(os.path.dirname(exe), "python.exe")

        if os.path.exists(candidato):
            return candidato

    return exe


def _lanzar(args):

    os.makedirs(CARPETA_LOGS, exist_ok=True)

    entorno = dict(os.environ)
    entorno["BIBLIA_VIGILADO"] = "1"
    entorno["PYTHONIOENCODING"] = "utf-8"    # los emojis del log
    entorno["PYTHONUTF8"] = "1"

    banderas = 0

    if os.name == "nt":
        banderas = 0x08000000                # CREATE_NO_WINDOW

    with open(LOG, "ab") as salida:
        return subprocess.Popen(
            [_python_hijo(), "-u", SCRIPT, *args],
            cwd=CARPETA,
            env=entorno,
            stdin=subprocess.DEVNULL,
            stdout=salida,
            stderr=subprocess.STDOUT,
            creationflags=banderas,
        )


def _esperar(proceso):
    """Espera a que termine; si piden detener, lo cierra."""

    while True:
        try:
            return proceso.wait(timeout=1)

        except subprocess.TimeoutExpired:

            if _detener.is_set():
                proceso.terminate()

                try:
                    proceso.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proceso.kill()

                return None


# ============================================================
# BUCLE PRINCIPAL
# ============================================================

def ejecutar(args=()):

    job = _crear_job()
    caidas = []

    if _detener.wait(ESPERA_INICIAL):
        return

    while not _detener.is_set():

        _rotar_log()

        inicio = time.monotonic()

        try:
            proceso = _lanzar(list(args))
        except Exception as e:
            _log(f"no se pudo abrir {SCRIPT}: {e!r}")
            proceso = None

        codigo = None

        if proceso is not None:

            if job is not None:
                try:
                    job.asignar(proceso)
                except Exception as e:
                    _log(f"aviso: no se pudo asignar al job: {e!r}")

            _log(f"{SCRIPT} iniciado (PID {proceso.pid})")

            codigo = _esperar(proceso)

            if _detener.is_set():
                break

            duracion = time.monotonic() - inicio

            if codigo == CODIGO_REINICIO:
                _log("reinicio programado; se vuelve a abrir")
                continue

            _log(f"{SCRIPT} terminó con código {codigo} "
                 f"tras {duracion:.0f} s")

        ahora = time.monotonic()
        caidas = [t for t in caidas if ahora - t < VENTANA_CAIDAS]
        caidas.append(ahora)

        espera = (
            ESPERA_CAIDAS_REPETIDAS
            if len(caidas) >= CAIDAS_SEGUIDAS
            else ESPERA_CAIDA
        )

        _log(f"reintentando en {espera:g} s")

        if _detener.wait(espera):
            break

    _log("vigilante detenido")


def _quitar_pid():
    try:
        with open(ARCHIVO_PID, encoding="utf-8") as f:
            if f.read().strip() == str(os.getpid()):
                os.remove(ARCHIVO_PID)
    except OSError:
        pass


def main():

    os.chdir(CARPETA)

    if not _instancia_unica():
        _log("ya hay un vigilante en marcha; esta copia se cierra")
        return

    try:
        with open(ARCHIVO_PID, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))

        atexit.register(_quitar_pid)
    except OSError:
        pass

    def _señal(*_):
        _detener.set()

    for nombre in ("SIGTERM", "SIGBREAK"):
        if hasattr(signal, nombre):
            try:
                signal.signal(getattr(signal, nombre), _señal)
            except (ValueError, OSError):
                pass

    _log(f"iniciado (PID {os.getpid()}, Python {sys.version.split()[0]})")

    try:
        ejecutar(sys.argv[1:])

    except Exception:
        _log("error inesperado:\n" + traceback.format_exc())
        raise


if __name__ == "__main__":
    main()
