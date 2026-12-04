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
            "al día"
        ],
        "pos": (1031, 391),
    },

    {
        "comandos": [
            "junemann",
            "la biblia version junemann",
            "junemann de la septuaginta",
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
            "kadosh israelita mesianica"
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
            "jerusalén"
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
# AJUSTES DE DETECCIÓN: MODO EXPLÍCITO
# ============================================================
#
# REGLA DE SEGURIDAD:
# Ninguna versión se selecciona por mencionar su nombre o alias
# de forma aislada. Siempre debe aparecer "version" o "traduccion"
# antes del nombre completo o acrónimo.
#
# Ejemplos:
#   "version TLA"                  -> TLA
#   "traduccion te ele a"          -> TLA
#   "version de Jerusalen"         -> Jerusalén
#   "vi la nueva Jerusalen"        -> NO cambia
#   "se va deteriorando"           -> NO cambia
#   "version Serafin de Ausejo"    -> Serafín de Ausejo
#   "version Auseja"               -> Serafín de Ausejo
#
# "biblia", "lenguaje" y "aversion" NO se consideran palabra clave:
# aparecen en frases normales y no identifican inequívocamente
# una petición de cambio de versión.

PALABRAS_CLAVE = {"version", "traduccion"}
CLAVES_VERSION = PALABRAS_CLAVE

# Se permiten conectores naturales: "versión de Reina Valera",
# "traducción de Serafín de Ausejo".
MAX_PALABRAS_ENTRE = 2
RELLENO_CLAVE = {"de", "la", "del", "el"}

# Alias de una sola palabra que son demasiado ambiguos incluso en
# reconocimiento de voz. Se excluyen aunque estén junto a "versión".
# La abreviatura "SE" se conserva como comando exacto, pero solo se
# acepta al FINAL de una frase final de Vosk (nunca en parciales ni
# cuando continúa una oración como "versión se va...").
ALIAS_INSEGUROS = {
    "te", "su", "aun", "au", "actual", "pelea", "de lear",
    "te elia", "te el dia", "fin de", "cero",
    "sesenta", "cita", "de cita", "visita", "pepita",
    "puede", "pediste", "vedette", "diste", "de ti", "de te",
    "peseta", "june", "bad", "be a de", "cab", "castilla",
}

# Solo se permiten aliases de una palabra para SE si la frase final
# termina exactamente en "version se" / "traduccion se".
ALIAS_CORTO_SOLO_FINAL = {"se"}


def _norm(lista):
    return {normalizar_texto(x) for x in lista}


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
    No se permite detectar una versión sin palabra clave explícita.
    """
    clave = palabras[indice_clave]
    resto = palabras[indice_clave + 1:]
    if not resto:
        return None

    candidatos = []

    for comando in COMANDOS_ORDENADOS:
        frase = COMANDOS_PALABRAS[comando]
        j = _buscar_sublista(resto, frase)
        if j is None or j > MAX_PALABRAS_ENTRE:
            continue

        # Evita aceptar conectores arbitrarios entre clave y nombre.
        if j > 0 and any(p not in RELLENO_CLAVE for p in resto[:j]):
            continue

        # Nunca aceptar alias clasificados como palabras normales o
        # aproximaciones demasiado cortas/ambiguas.
        if comando in ALIAS_INSEGUROS:
            continue

        # "SE" es ambiguo en español: solo se admite si Vosk cerró
        # la frase exactamente después del acrónimo.
        if comando in ALIAS_CORTO_SOLO_FINAL:
            if not final or j + len(frase) != len(resto):
                continue

        fin = j + len(frase)
        candidatos.append((j, -len(comando), fin, comando))

    if not candidatos:
        return None

    _, _, _, mejor = min(candidatos)
    return COMANDOS_NORMALIZADOS[mejor], mejor


def _buscar_sin_clave(palabras):
    """
    Desactivado intencionalmente: ninguna mención aislada de un nombre,
    sigla o palabra parecida puede cambiar la versión.
    """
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

    # Probar desde la última palabra clave, para respetar la intención
    # de cambio más reciente dentro de la frase.
    for indice in reversed(indices_clave):
        resultado = _buscar_tras_clave(
            palabras, indice, final=final
        )
        if resultado is not None:
            return resultado

    if indices_clave:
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

    def procesar(self, texto, final=False):

        resultado = buscar_version(texto, final=final)

        if resultado is None:
            if final:
                self.click_en_bloque = None
            return

        version, comando_detectado = resultado
        clave = version["pos"]

        if clave == self.click_en_bloque:
            if final:
                self.click_en_bloque = None
            return

        print(f"🎯 Versión: {comando_detectado}")

        # Si fue en el final, el bloque ya terminó
        self.click_en_bloque = None if final else clave

        # El clic se hace en el hilo de acciones (en orden con las
        # búsquedas de e-Sword, sin bloquear la escucha).
        enviar(
            f"clic versión {comando_detectado}",
            self._hacer_click,
            clave
        )

    def _hacer_click(self, clave):

        # Las coordenadas son de la ventana de e-Sword: buscarla
        # (con reintentos) y ponerla al frente ANTES de hacer clic.
        if preparar_ventana() is None:
            print("⚠️ Sin e-Sword al frente: no se hace clic")

            # Permitir reintentar el mismo clic en este bloque
            if self.click_en_bloque == clave:
                self.click_en_bloque = None
            return

        pyautogui.click(*clave)
