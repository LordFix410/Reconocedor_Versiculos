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
    # Primera tanda: conservar nombres cortos y variantes fonéticas de Vosk.
    {"comandos": ["nacar colunga", "nacar", "colunga", "columba"], "pos": (913, 389)},
    {"comandos": ["pablo beso", "pablo eso", "paulo eso", "paulo besson", "pablo son", "pablo besson", "besson"], "pos": (973, 385)},
    {"comandos": ["bad", "be a de", "al dia", "al", "aldea", "del dia", "el dia"], "pos": (1031, 391)},
    {"comandos": ["junemann", "june", "junio"], "pos": (1109, 386)},
    {"comandos": ["bls", "be ele ese", "lenguaje sencillo", "sencillo"], "pos": (1192, 389)},
    {"comandos": ["reina valera", "rv 1960", "rv", "sesenta"], "pos": (1247, 386)},
    {"comandos": ["kadosh", "que a dos yo", "que a dosh", "ka dosh", "ka dos", "cada dos", "que dos", "dos", "aca dos", "a cada dos", "caduco"], "pos": (1345, 387)},
    {"comandos": ["castillian", "castilian", "castillian 2003", "castellana", "castilla", "cab"], "pos": (1415, 383)},
    {"comandos": ["dhh", "dios habla hoy", "de hache hache", "de ache ache"], "pos": (1472, 386)},
    {"comandos": ["jerusalen", "jerusalem", "jota e erre"], "pos": (1521, 393)},
    {"comandos": ["arcas", "arcas fernandez", "fernandez"], "pos": (1589, 387)},
    {"comandos": ["serafin", "serafina", "ausejo", "auseja", "hauser"], "pos": (1650, 387)},
    {"comandos": ["tla", "te ele a", "t ele a", "lenguaje actual", "la actual", "actual"], "pos": (1703, 390)},

    # Segunda tanda: siglas y nombres breves que Vosk suele entregar.
    # "pdf" y "pe de efe" se asignan a PDT porque así la pide el pastor.
    {"comandos": ["eunsa", "e u n s a", "navarra"], "pos": (1106, 409)},
    {"comandos": ["latinoamericana", "latinoamerica", "latina"], "pos": (1203, 411)},
    {"comandos": ["textual"], "pos": (1282, 411)},
    {"comandos": ["ecr", "e ce erre", "codigo real", "codigo regal"], "pos": (1333, 411)},
    {"comandos": ["lbla", "ele be ele a", "las americas"], "pos": (1394, 414)},
    {"comandos": ["lpd", "ele pe de", "pediste", "puede", "pueblo de dios"], "pos": (1459, 407)},
    {"comandos": ["ntv", "ene te uve", "ene te ve", "viviente"], "pos": (1527, 412)},
    {"comandos": ["nvi", "ene uve i", "ene ve i", "internacional", "ebay"], "pos": (1596, 411)},
    {"comandos": ["pdt", "pdf", "pe de efe", "pe de te", "palabra de dios para todos", "para todos", "valores para todos", "de ti", "de te", "diste", "vedette"], "pos": (1693, 414)},
    {"comandos": ["peshita", "peseta", "pepita", "visita", "cita", "de cita", "pequenita"], "pos": (1761, 406)},
    {"comandos": ["torres amat", "torres amad", "orres amato", "torres"], "pos": (1865, 410)},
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
# AJUSTES DE DETECCIÓN
# ============================================================

# Vosk puede transcribir "versión" como "aversión". Se acepta como
# palabra clave únicamente si después aparece un alias de versión.
# "atracción" es un error recurrente de Vosk para "traducción".
# "bible" aparece ocasionalmente como transcripción de "Biblia".
# Solo producen cambio si después se reconoce un alias de versión.
PALABRAS_CLAVE = {"version", "traduccion", "aversion", "atraccion", "biblia", "bible"}
CLAVES_VERSION = PALABRAS_CLAVE
MAX_PALABRAS_ENTRE = 2
RELLENO_CLAVE = {"de", "la", "del", "el", "en", "una", "un"}

# Estos alias no se aceptan cuando aparecen solos en una conversación.
# Sí se pueden usar después de una palabra clave explícita ("versión ...").
# Así funcionan, por ejemplo, "versión sesenta", "versión peseta" y
# "versión de cita", sin cambiar la Biblia al mencionar esas palabras normalmente.
ALIAS_INSEGUROS = {
    "te", "su", "aun", "au", "cero", "se",
}

# No se incluye "se": es demasiado ambiguo y no aporta una identificación fiable.
ALIAS_SOLO_FINAL = set()

# Solo estas formas breves pueden activar un cambio sin decir antes
# "versión" o "traducción". Se eliminan aquí los nombres completos para
# evitar cambios accidentales durante la lectura o el sermón.
COMANDOS_EXPLICITOS_CLAROS = {
    "reina valera", "nacar colunga", "kadosh", "dhh", "bls", "tla",
    "nvi", "ntv", "pdt", "pdf", "pe de efe", "peshita", "lbla", "lpd", "ecr", "ebay",
}



def _norm(lista):
    return {normalizar_texto(x) for x in lista}


_EXPLICITOS_NORM = _norm(COMANDOS_EXPLICITOS_CLAROS)

# Nombres que pueden venir precedidos por el artículo "la" sin que
# se confundan fácilmente con una expresión normal del sermón.
# Se mantiene una lista blanca: no se acepta cualquier alias fonético
# después de "la" (por ejemplo, "la pepita" no debe activar Peshita).
ALIAS_CON_LA = {
    "dios habla hoy": "dios habla hoy",
    "peshita": "peshita",
    "codigo real": "codigo real",
    "nacar colunga": "nacar colunga",
    "reina valera": "reina valera",
    "kadosh": "kadosh",
    "cada dos": "cada dos",
    "aca dos": "aca dos",
    "castillian": "castillian",
    "lenguaje sencillo": "lenguaje sencillo",
    "arcas fernandez": "arcas fernandez",
    "serafin ausejo": "serafin",
    "torres amat": "torres amat",
    "junemann": "junemann",
    "navarra": "navarra",
    "latinoamericana": "latinoamericana",
    "textual": "textual",
    "las americas": "las americas",
    "pueblo de dios": "pueblo de dios",
    "nueva version internacional": "nvi",
    "nueva traduccion viviente": "ntv",
}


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

    # BAD (Biblia al Día): Vosk a veces corta la frase y entrega
    # solamente "al" después de "versión" o "traducción".
    # En ese contexto, "al" identifica BAD sin exigir "día".
    if resto[0] == "al":
        bad = COMANDOS_NORMALIZADOS.get("al dia")
        if bad is not None:
            return bad, "al"

    # Serafín de Ausejo: Vosk puede transcribir "versión A"
    # como "versión a usted". En ese contexto, la inicial "a"
    # se interpreta como Ausejo. No se acepta "a" sin palabra clave.
    if resto[0] == "a":
        ausejo = COMANDOS_NORMALIZADOS.get("ausejo")
        if ausejo is not None:
            return ausejo, "ausejo"

    candidatos = []

    for comando in COMANDOS_ORDENADOS:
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


def _buscar_con_articulo_la(palabras):
    """Detecta "la + nombre de versión" usando solo alias seguros."""
    for indice, palabra in enumerate(palabras[:-1]):
        if palabra != "la":
            continue
        resto = palabras[indice + 1:]
        candidatos = []
        for alias, comando_destino in ALIAS_CON_LA.items():
            frase = normalizar_texto(alias).split()
            if resto[:len(frase)] == frase:
                candidatos.append((len(frase), alias, comando_destino))
        if candidatos:
            _, alias, comando_destino = max(candidatos, key=lambda x: x[0])
            version = COMANDOS_NORMALIZADOS.get(comando_destino)
            if version is not None:
                return version, alias
    return None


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

    con_articulo = _buscar_con_articulo_la(palabras)
    if con_articulo is not None:
        return con_articulo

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