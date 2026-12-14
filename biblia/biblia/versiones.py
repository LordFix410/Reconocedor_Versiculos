import time
import re
import unicodedata
import pyautogui

from biblia.esword import preparar_ventana
from biblia.acciones import enviar

def normalizar_texto(texto):

    texto = texto.lower()

    texto = unicodedata.normalize(
        "NFD",
        texto
    )

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    return texto.strip()


# ============================================================
# CONFIGURACIÓN DE VERSIONES
# ============================================================

VERSIONES = [

    # --------------------------------------------------------
    # PRIMERA TANDA
    # --------------------------------------------------------

    {
        "comandos": [
            "nacar colunga",
            "nácar",
            "colunga",
            "la biblia nacar colunga",
            "nacar",
            "columba"
        ],
        "pos": (913, 389),
    },

    {
        "comandos": [
            "pablo beso",
            "pablo eso",
            "pablo son",
            "pablo fue son",
            "pablo vez son",
            "nuevo testamento pablo besson",
            "ra opcion pablo vi son",
            "besson"
        ],
        "pos": (973, 385),
    },

    {
        "comandos": [
            "biblia al día",
            "biblia el día",
            "producción biblia el día",
            "bad",
            "be a de",
            "al dia",
            "al día",
            "version al dia",
            "version el dia"
        ],
        "pos": (1031, 391),
    },

    {
        "comandos": [
            "junemann",
            "la biblia version junemann",
            "junemann de la septuaginta",
            "june",
            "junio"
        ],
        "pos": (1109, 386),
    },

    {
        "comandos": [
            "biblia en lenguaje sencillo",
            "biblia el lenguaje sencillo",
            "bls",
            "be ele ese",
            "lenguaje sencillo",
            "sencillo"
        ],
        "pos": (1192, 389),
    },

    {
        "comandos": [
            "reina valera 1960",
            "reina valera",
            "rv 1960",
            "reina valera mil nueve sesenta",
            "reina valera mil novecientos sesenta"
        ],
        "pos": (1247, 386),
    },

    {
        "comandos": [
            "traducción kadosh",
            "kadosh israelita",
            "kadosh",
            "kadosh israelita mesianica",
            "que a dos yo",
            "que a dosh",
            "ka dosh",
            "ka dos"
        ],
        "pos": (1345, 387),
    },

    {
        "comandos": [
            "biblia castillian",
            "castillian",
            "cab",
            "castilla",
            "castillian 2003",
            "castilian"
        ],
        "pos": (1415, 383),
    },

    {
        "comandos": [
            "dios habla hoy",
            "dhh",
            "de hache hache",
            "de ache ache"
        ],
        "pos": (1472, 386),
    },

    {
        "comandos": [
            "jerusalen",
            "biblia de jerusalen",
            "biblia de jerusalén",
            "jerusalén",
            "jerusalem",
            "jerusalem tercera edicion",
            "jerusalen tercera edicion"
        ],
        "pos": (1521, 393),
    },

    {
        "comandos": [
            "arcas fernandez",
            "nuevo testamento arcas fernandez",
            "arcas",
            "fernandez"
        ],
        "pos": (1589, 387),
    },

    {
        "comandos": [
            "serafin de ausejo",
            "serafin",
            "serafina",
            "ausejo",
            "auseja",
            "se"
        ],
        "pos": (1650, 387),
    },

    {
        "comandos": [
            "tla",
            "te ele a",
            "t ele a",
            "traduccion en lenguaje actual",
            "lenguaje actual"
        ],
        "pos": (1703, 390),
    },


    # --------------------------------------------------------
    # SEGUNDA TANDA
    # --------------------------------------------------------

    {
        "comandos": [
            "biblia de navarra",
            "eunsa",
            "navarra",
            "e u n s a",
            "eunsa navarra"
        ],
        "pos": (1106, 409),
    },

    {
        "comandos": [
            "biblia latinoamericana",
            "latinoamericana",
            "la latinoamericana"
        ],
        "pos": (1203, 411),
    },

    {
        "comandos": [
            "biblia textual",
            "textual"
        ],
        "pos": (1282, 411),
    },

    {
        "comandos": [
            "el codigo real",
            "codigo real",
            "ecr",
            "e ce erre",
            "codigo regal",
            "código regal"
        ],
        "pos": (1333, 411),
    },

    {
        "comandos": [
            "la biblia de las americas",
            "biblia de las americas",
            "lbla",
            "ele be ele a",
            "de las americas"
        ],
        "pos": (1394, 414),
    },

    {
        "comandos": [
            "el libro del pueblo de dios",
            "pueblo de dios",
            "lpd",
            "ele pe de",
            "pediste",
            "puede",
        ],
        "pos": (1459, 407),
    },

    {
        "comandos": [
            "la nueva traducción viviente",
            "traducción viviente",
            "ntv",
            "ene te uve",
            "ene te ve",
            "viviente"
        ],
        "pos": (1527, 412),
    },

    {
        "comandos": [
            "nueva versión internacional",
            "versión internacional",
            "nvi",
            "internacional",
            "ene uve i",
            "ene ve i",
            "en eba"
        ],
        "pos": (1596, 411),
    },

    {
        "comandos": [
            "palabra de dios para todos",
            "pdt",
            "pdf",
            "pe de te",
            "para todos",
            "de ti",
            "de te",
            "diste",
            "vedette"
        ],
        "pos": (1693, 414),
    },

    {
        "comandos": [
            "visita",
            "de cita",
            "biblia peshita",
            "peshita",
            "pepita",
            "cita",
            "peseta"
        ],
        "pos": (1761, 406),
    },

    {
        "comandos": [
            "biblia torres amat",
            "torres amat",
            "torres amad",
            "orres amato",
            "torres"
        ],
        "pos": (1865, 410),
    },
]


# ============================================================
# PREPARAR COMANDOS NORMALIZADOS
# ============================================================

COMANDOS_NORMALIZADOS = {}

for version in VERSIONES:

    for comando in version["comandos"]:

        comando_normalizado = normalizar_texto(
            comando
        )

        anterior = COMANDOS_NORMALIZADOS.get(comando_normalizado)

        if anterior is not None and anterior is not version:
            # Mismo comando en dos versiones: gana la última.
            print(
                f"⚠️ Comando repetido en VERSIONES: "
                f"'{comando_normalizado}' (gana la última)"
            )

        COMANDOS_NORMALIZADOS[
            comando_normalizado
        ] = version

COMANDOS_PALABRAS = {
    comando: comando.split()
    for comando in COMANDOS_NORMALIZADOS
}

# Más largos primero (para que "reina valera 1960" gane a "reina valera")
COMANDOS_ORDENADOS = sorted(
    COMANDOS_NORMALIZADOS.keys(),
    key=len,
    reverse=True
)

# ============================================================
# AJUSTES DE DETECCIÓN: EXPLÍCITO + NOMBRES CLAROS DE VERSIÓN
# ============================================================

PALABRAS_CLAVE = {"version", "traduccion"}
CLAVES_VERSION = PALABRAS_CLAVE

MAX_PALABRAS_ENTRE = 2
RELLENO_CLAVE = {"de", "la", "del", "el", "en", "una", "un"}

# Palabras sueltas o muletillas demasiado propensas a falsos positivos
# cuando se habla o lee sin pedir explícitamente ese alias.
# Los alias "al dia", "latinoamericana", "internacional", "textual",
# "navarra" y "viviente" solo se aceptan después de versión/traducción.
# Nota: "june" NO está aquí para que "versión june" active Junemann.
ALIAS_INSEGUROS = {
    "te", "su", "aun", "au", "actual", "pelea", "de lear",
    "te elia", "te el dia", "fin de", "cero",
    "sesenta", "cita", "de cita", "visita", "pepita",
    "puede", "pediste", "vedette", "diste", "de ti", "de te",
    "peseta", "bad", "be a de", "cab", "castilla",
    "sencillo", "para todos",
}

# Siglas muy cortas que en español coinciden con palabras comunes:
# se aceptan tras "version"/"traduccion" al cierre de la frase o bloque.
ALIAS_SOLO_FINAL = {
    "se",
}

# Comandos explícitos y claros que identifican directamente una versión
# incluso si la frase se dice de forma natural sin repetir "versión".
COMANDOS_EXPLICITOS_CLAROS = {
    "reina valera 1960",
    "reina valera",
    "rv 1960",
    "la biblia version junemann",
    "junemann de la septuaginta",
    "junemann",
    "biblia en lenguaje sencillo",
    "biblia el lenguaje sencillo",
    "bls",
    "traducción kadosh",
    "kadosh israelita",
    "biblia castillian",
    "castillian 2003",
    "dios habla hoy",
    "dhh",
    "biblia de jerusalen",
    "biblia de jerusalén",
    "arcas fernandez",
    "nuevo testamento arcas fernandez",
    "serafin de ausejo",
    "tla",
    "traduccion en lenguaje actual",
    "biblia de navarra",
    "biblia latinoamericana",
    "biblia textual",
    "el codigo real",
    "codigo real",
    "ecr",
    "la biblia de las americas",
    "biblia de las americas",
    "lbla",
    "el libro del pueblo de dios",
    "pueblo de dios",
    "lpd",
    "la nueva traducción viviente",
    "traducción viviente",
    "ntv",
    "nueva versión internacional",
    "versión internacional",
    "nvi",
    "palabra de dios para todos",
    "pdt",
    "biblia peshita",
    "peshita",
    "biblia torres amat",
    "torres amat",
    "nacar colunga",
    "la biblia nacar colunga",
    "pablo beso",
    "nuevo testamento pablo besson",
    "biblia al día",
    "biblia el día",
}


def _norm(lista):
    return {normalizar_texto(x) for x in lista}


_EXPLICITOS_NORM = _norm(COMANDOS_EXPLICITOS_CLAROS)


def _buscar_sublista(palabras, frase):
    """Posición donde empieza `frase` dentro de `palabras`, o None."""
    n = len(frase)
    for j in range(len(palabras) - n + 1):
        if palabras[j:j + n] == frase:
            return j
    return None


def _buscar_tras_clave(palabras, indice_clave, final=False):
    """
    Busca un nombre o acrónimo DESPUÉS de "version"/"traduccion".
    """
    resto = palabras[indice_clave + 1:]
    if not resto:
        return None

    candidatos = []

    for comando in COMANDOS_ORDENADOS:
        if comando in ALIAS_INSEGUROS:
            continue

        frase = COMANDOS_PALABRAS[comando]
        j = _buscar_sublista(resto, frase)
        if j is None or j > MAX_PALABRAS_ENTRE:
            continue

        if j > 0 and any(p not in RELLENO_CLAVE for p in resto[:j]):
            continue

        if comando in ALIAS_SOLO_FINAL:
            if not final or j + len(frase) != len(resto):
                continue

        fin = j + len(frase)
        candidatos.append((j, -len(comando), fin, comando))

    if not candidatos:
        return None

    _, _, _, mejor = min(candidatos)
    return COMANDOS_NORMALIZADOS[mejor], mejor


def _buscar_explicito_directo(palabras):
    """
    Detecta nombres explícitos claros de versión cuando el usuario
    nombra directamente la versión sin anteponer "versión".
    """
    for comando in COMANDOS_ORDENADOS:
        if comando not in _EXPLICITOS_NORM:
            continue
        if comando in ALIAS_INSEGUROS:
            continue

        frase = COMANDOS_PALABRAS[comando]
        pos = _buscar_sublista(palabras, frase)
        if pos is not None:
            return COMANDOS_NORMALIZADOS[comando], comando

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

    directo = _buscar_explicito_directo(palabras)
    if directo is not None:
        return directo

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

        if (
            clave == self.ultima_version
            and ahora - self.tiempo_ultima_version < 2.5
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