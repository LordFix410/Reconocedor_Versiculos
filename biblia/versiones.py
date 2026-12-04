# ============================================================
# AJUSTES DE DETECCIÓN: MODO EXPLÍCITO Y ROBUSTO EN LECTURA
# ============================================================

PALABRAS_CLAVE = {"version", "traduccion"}
CLAVES_VERSION = PALABRAS_CLAVE

MAX_PALABRAS_ENTRE = 2
RELLENO_CLAVE = {"de", "la", "del", "el"}

# Palabras demasiado frecuentes al hablar o leer que NO deben disparar
# cambio de versión aunque aparezcan cerca de "versión" o "traducción".
ALIAS_INSEGUROS = {
    "te", "su", "aun", "au", "actual", "pelea", "de lear",
    "te elia", "te el dia", "fin de", "cero",
    "sesenta", "cita", "de cita", "visita", "pepita",
    "puede", "pediste", "vedette", "diste", "de ti", "de te",
    "peseta", "june", "bad", "be a de", "cab", "castilla",
    # Adjetivos/palabras genéricas frecuentes en predicación:
    "sencillo", "internacional", "para todos", "latinoamericana",
    "textual", "navarra", "al dia", "al día", "viviente",
}

# Alias cortos o siglas de 1 sola palabra: se aceptan solo cuando Vosk
# cierra la frase o si van seguidos sin más texto ambiguo, evitando clics
# prematuros en medio de una oración parcial.
ALIAS_SOLO_FINAL = {
    "se", "tla", "nvi", "ntv", "rv", "dhh", "bls", "lbla", "lpd", "pdt", "ecr",
}


def _norm(lista):
    return {normalizar_texto(x) for x in lista}


def _buscar_sublista(palabras, frase):
    n = len(frase)
    for j in range(len(palabras) - n + 1):
        if palabras[j:j + n] == frase:
            return j
    return None


def _buscar_tras_clave(palabras, indice_clave, final=False):
    resto = palabras[indice_clave + 1:]
    if not resto:
        return None

    candidatos = []

    for comando in COMANDOS_ORDENADOS:
        frase = COMANDOS_PALABRAS[comando]
        j = _buscar_sublista(resto, frase)
        if j is None or j > MAX_PALABRAS_ENTRE:
            continue

        if j > 0 and any(p not in RELLENO_CLAVE for p in resto[:j]):
            continue

        if comando in ALIAS_INSEGUROS:
            continue

        # Siglas cortas (como "se", "nvi", "tla") solo en frase final
        # y sin que la oración siga con más palabras detrás.
        if comando in ALIAS_SOLO_FINAL:
            if not final or j + len(frase) != len(resto):
                continue

        fin = j + len(frase)
        candidatos.append((j, -len(comando), fin, comando))

    if not candidatos:
        return None

    _, _, _, mejor = min(candidatos)
    return COMANDOS_NORMALIZADOS[mejor], mejor


def _buscar_sin_clave(palabras):
    return None


_ultimo_log = ""


def buscar_version(texto, final=False):
    global _ultimo_log

    texto = normalizar_texto(texto)
    palabras = texto.split()
    if not palabras:
        return None

    indices_clave = [
        i for i, palabra in enumerate(palabras)
        if palabra in PALABRAS_CLAVE
    ]

    for indice in reversed(indices_clave):
        resultado = _buscar_tras_clave(
            palabras, indice, final=final
        )
        if resultado is not None:
            return resultado

    if indices_clave and final:
        despues = " ".join(palabras[indices_clave[-1] + 1:])
        if despues and despues != _ultimo_log:
            _ultimo_log = despues
            print(
                f"🔎 Después de {palabras[indices_clave[-1]]}: "
                f"{despues}"
            )

    return None


class ControladorVersiones:

    def __init__(self):
        self.click_en_bloque = None
        self.ultima_version = None
        self.tiempo_ultima_version = 0.0

    def procesar(self, texto, final=False):
        resultado = buscar_version(texto, final=final)

        if resultado is None:
            if final:
                self.click_en_bloque = None
            return

        version, comando_detectado = resultado
        clave = version["pos"]
        ahora = time.monotonic()

        # Si ya se seleccionó esta misma versión hace menos de 4 segundos,
        # no repetir el clic aunque Vosk emita el parcial y luego el final.
        if (
            clave == self.ultima_version
            and ahora - self.tiempo_ultima_version < 4.0
        ):
            if final:
                self.click_en_bloque = None
            return

        if clave == self.click_en_bloque:
            if final:
                self.click_en_bloque = None
            return

        print(f"🎯 Versión: {comando_detectado}")

        self.click_en_bloque = None if final else clave
        self.ultima_version = clave
        self.tiempo_ultima_version = ahora

        enviar(
            f"clic versión {comando_detectado}",
            self._hacer_click,
            clave
        )

    def _hacer_click(self, clave):
        if preparar_ventana() is None:
            print("⚠️ Sin e-Sword al frente: no se hace clic")

            if self.click_en_bloque == clave:
                self.click_en_bloque = None
            return

        pyautogui.click(*clave)