import time

from biblia.detector import (
    contiene_libro,
    PALABRAS_CAPITULO,
    _libro_en,
)
from biblia.normalizador import normalizar_palabras
from biblia.numeros import (
    convertir_numero, DECENAS, CENTENAS, CIEN_EXACTO
)


PALABRAS_VERSICULO = {
    "versiculo",
    "versiculos",
    "verso",
    "versos"
}

# Quité "vamos": es demasiado común al hablar normal.
COMANDOS_BIBLIA = {
    "vamonos",
    "vayamonos",
    "miremos",
    "veamos",
    "busquemos",
    "poneme",
    "pongame"
}

COMANDOS_PRESENTACION = {
    "miramos aqui",
    "vemos aqui",
    "diapositiva",
    "diapositivas",
    "presentacion",
}

# "positiva" es como Vosk suele oír "diapositiva", pero también existe
# "una actitud positiva". Solo cuenta si es TODO lo que se dijo.
COMANDOS_PRESENTACION_SOLOS = {
    "positiva",
}

# El comando de presentación se dice corto. Si la frase es larga
# ("...y la representación de la diapositiva que...") se ignora.
MAX_PALABRAS_PRESENTACION = 6

VENTANA_COMANDO = 8.0       # seg que el comando "veamos" sigue vigente
VENTANA_VERSICULO = 20.0    # seg para ignorar el mismo versículo repetido
PALABRAS_CERCA = 10         # el comando debe estar en las últimas N palabras
TTL_BUFFER = 10.0           # seg que una palabra vive en el buffer

# Una cita que repite EXACTAMENTE donde ya se está (mismo versículo,
# o el mismo capítulo) se ignora durante este tiempo; se alarga
# mientras la sigan repitiendo. Evita que volver a decir "Juan 3:16"
# o "Salmos cien" te regrese al inicio y arruine la lectura.
VENTANA_POSICION = 25.0

# Libro + capítulo ("salmos cien") se manda DE INMEDIATO, sin esperar
# versículo ni final de Vosk: e-Sword lo abre y cualquier versículo que
# se diga después se aplica ahí mismo (se manda solo el número).
#
# Única excepción: si el número todavía puede crecer ("treinta" ->
# "treinta y cinco", "ciento" -> "ciento diecinueve"), se espera a que
# el parcial lleve este tiempo sin cambiar antes de mandarlo.
ESTABLE_INCOMPLETO = 0.9

# Si ya mandamos ese mismo libro y capítulo hace menos de este tiempo,
# la cita completa ("juan tres dieciseis") se manda solo como número
# ("16"): es más rápido y e-Sword lo aplica en el capítulo en que está.
# Pasado este tiempo se vuelve a mandar la cita completa por seguridad.
VENTANA_SOLO_NUMERO = 180.0

# ------------------------------------------------------------
# PALABRAS AMBIGUAS: nombres de libro que también son palabras
# o nombres comunes en una prédica ("vamos a cantar dos canciones",
# "Marcos tres veces dijo").
#
#  - ESTRICTAS: solo cuentan si el predicador dijo "capítulo" o
#    hay un comando de Biblia vigente ("veamos...", "miremos...").
#  - NOMBRES: igual, pero SOLO cuando no traen versículo.
#    "Marcos tres dieciseis" sí pasa; "Marcos tres veces" no.
#
# Las claves son la palabra tal como se dijo (como en libros.py).
# ------------------------------------------------------------
CLAVES_ESTRICTAS = {
    "hecho", "cantar", "numeros", "amos",
    "revelacion", "revelaciones", "vivencias",
    # "mi" (Miqueas mal oído) es una palabra demasiado común.
    "mi",
}

CLAVES_NOMBRES = {
    "marcos", "lucas", "mateo", "daniel", "santiago", "tito",
    "rut", "judas", "ester", "job", "joel", "jonas",
}

# Números que pueden seguir creciendo mientras Vosk aún habla
# ("treinta" -> "treinta y cinco").
# ('cien' ya no puede crecer: 101 es 'ciento uno')
NUMEROS_INCOMPLETOS = (
    set(DECENAS) | (set(CENTENAS) - CIEN_EXACTO) | {"veinte"}
)

# Números que pueden seguir tras una "y" colgando
# ("treinta y ...", "diez y seis").
NUMEROS_ESPERAN_Y = NUMEROS_INCOMPLETOS | {"diez"}


def _contiene_frase(palabras, frase):
    """True si la lista de palabras contiene la frase completa
    (por palabras, no por subcadena)."""
    n = len(frase)
    return any(
        palabras[i:i + n] == frase
        for i in range(len(palabras) - n + 1)
    )


def _termina_incompleto(palabras):
    """
    True si el parcial acaba en un número que aún puede crecer:
    "... treinta"  o  "... treinta y"  (Vosk emite ese 'y' colgando).
    """
    if not palabras:
        return False

    if palabras[-1] in NUMEROS_INCOMPLETOS:
        return True

    return (
        palabras[-1] == "y"
        and len(palabras) > 1
        and palabras[-2] in NUMEROS_ESPERAN_Y
    )



# ------------------------------------------------------------
# BORRADOR DE CITA
# ------------------------------------------------------------
# Las citas se arman como un "borrador" (libro, capítulo, versículo)
# que se va llenando con lo que se oiga durante TTL_BORRADOR segundos,
# aunque llegue en frases distintas, con pausas o con muletillas:
#   "juan" ... (pausa) ... "tres" ... "dieciseis"  ->  Juan 3:16
# Cada parcial se vuelve a leer completo, así que repetir el mismo
# parcial nunca manda nada dos veces.
TTL_BORRADOR = 15.0

# Palabras de relleno que no cuentan como "palabras de por medio".
NEUTRAS = {
    "numero", "en", "su", "eh", "ehh", "em", "mm", "mmm", "hm", "ah",
    "este", "esta", "pues", "bueno", "o", "sea", "digamos", "verdad",
}

# Corrigen el número anterior: "dieciseis, NO, diecisiete".
CORRECCION = {"no", "perdon", "perdone", "disculpe", "mejor", "digo"}
CONSERVAR = {"no"}      # el normalizador las descartaría

# Palabras desconocidas permitidas entre el libro (o el último número)
# y un número suelto. Con un comando de Biblia vigente ("veamos") se
# permite una más ("juan, hermanos, tres").
MAX_DESCONOCIDAS_NUMERO = 0
# ...y entre el último elemento y la palabra "capítulo"/"versículo"
# ("juan creo que en el capitulo tres").
MAX_DESCONOCIDAS_MARCADOR = 4

# Esperas (seg) antes de actuar cuando todavía puede venir más:
ESPERA_SIN_LIBRO = 0.9      # "capitulo veinte" (¿seguirá "de exodo"?)
ESPERA_SOLO_VERSICULO = 0.6 # "versiculo tres" (¿seguirá "del capitulo..."?)

# Un "capítulo veinte" sin libro se aplica al último libro usado si
# fue hace menos de este tiempo.
VENTANA_LIBRO_ACTUAL = 600.0

MARCADORES_VERSICULO = {"versiculo", "versiculos", "verso", "versos"}


def _clave_estado(est):
    if est is None:
        return None
    return (est["libro"], est["cap"], est["ver"], est["modo"])


def _espera_de(est):
    if est["modo"] == "implicito":
        return ESPERA_SIN_LIBRO
    if est["modo"] == "ver_solo":
        return ESPERA_SOLO_VERSICULO
    return 0.0


class Centinela:

    def __init__(self, max_palabras=30):

        self.max_palabras = max_palabras
        self.buffer = []                 # (compatibilidad)

        self.comando_hasta = 0.0
        self.ultimo_evento = None
        self.tiempo_ultimo_evento = 0.0
        self.bloqueo_duplicado = 2.0

        self.ultimo_versiculo = None
        self.tiempo_versiculo = 0.0

        self.libro_actual = None
        self.capitulo_actual = None
        self.tiempo_capitulo = 0.0

        # Frases terminadas que siguen vigentes: [(palabras, momento)]
        self.enunciados = []

        # Estado que espera unos segundos estable antes de ejecutarse
        self.pendiente = None

        # True si ya se mandó "presentación" en la frase en curso
        self.presentacion_en_frase = False

        # True si e-Sword falló: el siguiente versículo va con cita
        # completa y no se ignora como repetido.
        self.necesita_cita_completa = False

        # Última posición enviada a e-Sword: (libro, capitulo, versiculo)
        self.posicion_actual = None
        self.tiempo_posicion = 0.0

    # ==========================================
    # FIN DE FRASE / FALLOS
    # ==========================================

    def fin_de_frase(self):
        """Vosk cerró la frase sin texto."""
        self.pendiente = None
        self.presentacion_en_frase = False

    def marcar_fallo(self):
        """e-Sword no pudo ejecutar una búsqueda (se llama desde el
        hilo de acciones)."""
        self.necesita_cita_completa = True

    # ==========================================
    # COMANDO DE BIBLIA (con caducidad)
    # ==========================================

    def _armar_comando(self):
        self.comando_hasta = time.monotonic() + VENTANA_COMANDO

    def _comando_activo(self):
        return time.monotonic() < self.comando_hasta

    def _consumir_comando(self):
        activo = self._comando_activo()
        self.comando_hasta = 0.0
        return activo

    def _hay_comando_cerca(self, palabras):
        return any(
            p in COMANDOS_BIBLIA
            for p in palabras[-PALABRAS_CERCA:]
        )

    # ==========================================
    # POSICIÓN
    # ==========================================

    def _registrar_posicion(self, libro, capitulo, versiculo):
        self.posicion_actual = (libro, capitulo, versiculo)
        self.tiempo_posicion = time.monotonic()
        self.libro_actual = libro
        self.capitulo_actual = capitulo
        self.tiempo_capitulo = self.tiempo_posicion

    def _resultado_cita(self, libro, capitulo, versiculo, solo_numero):
        """Evento a ejecutar: cita completa, o solo el versículo."""

        if solo_numero:
            return {
                "tipo": "VERSICULO",
                "versiculo": versiculo,
                "mostrar_obs": self._consumir_comando(),
            }

        self.necesita_cita_completa = False

        return {
            "tipo": "REFERENCIA",
            "libro": libro,
            "capitulo": capitulo,
            "versiculo": versiculo,
            "mostrar_obs": self._consumir_comando(),
        }

    def _resultado_versiculo(self, numero):
        """Versículo suelto, sin saber (o sin fiarse de) el capítulo."""

        if (
            self.necesita_cita_completa
            and self.libro_actual is not None
            and self.capitulo_actual is not None
        ):
            return self._resultado_cita(
                self.libro_actual, self.capitulo_actual, numero, False
            )

        return {
            "tipo": "VERSICULO",
            "versiculo": numero,
            "mostrar_obs": self._consumir_comando(),
        }

    def _versiculo_repetido(self, numero):
        """Mismo versículo suelto repetido en 20 s (solo "miremos el 18")."""
        ahora = time.monotonic()

        if (
            numero == self.ultimo_versiculo
            and ahora - self.tiempo_versiculo < VENTANA_VERSICULO
            and not self.necesita_cita_completa
        ):
            self.tiempo_versiculo = ahora
            return True

        self.ultimo_versiculo = numero
        self.tiempo_versiculo = ahora

        if self.libro_actual is not None:
            self._registrar_posicion(
                self.libro_actual, self.capitulo_actual, numero
            )

        return False

    # ==========================================
    # LECTURA DEL BORRADOR
    # ==========================================

    def _tokens(self, palabras_parcial, ahora):
        """Palabras de las frases vigentes + la frase en curso."""

        self.enunciados = [
            (p, t) for p, t in self.enunciados
            if ahora - t <= TTL_BORRADOR
        ]

        pal, uid, tiempos = [], [], {}

        for n, (palabras, t) in enumerate(self.enunciados):
            tiempos[n] = t
            pal.extend(palabras)
            uid.extend([n] * len(palabras))

        n = len(self.enunciados)
        tiempos[n] = ahora
        pal.extend(palabras_parcial)
        uid.extend([n] * len(palabras_parcial))

        return pal, uid, tiempos

    def _parsear(self, pal, uid, tiempos):
        """
        Lee todas las palabras como UNA sola cita en construcción.
        Devuelve un estado {libro, cap, ver, clave, con_cap, modo} o None.
        Ignora lo que no sea libro, número, "capítulo", "versículo" o
        una corrección ("no, el diecisiete").
        """

        n = len(pal)
        libro = cap = ver = clave = None
        con_cap = False
        ult_fin = -1
        ult_uid = None
        ult_t = None
        i = 0

        def hueco(j):
            """Palabras desconocidas entre el último elemento y j."""

            if ult_fin < 0:
                return 0

            u = uid[j]
            cuenta = 0

            if u == ult_uid:
                rango = range(ult_fin, j)
            else:
                k = j
                while k > 0 and uid[k - 1] == u:
                    k -= 1
                rango = range(k, j)

            for k in rango:
                if pal[k] not in NEUTRAS and pal[k] not in CORRECCION:
                    cuenta += 1

            return cuenta

        def numero_desde(j):
            """Número que empieza en j (o tras UNA palabra desconocida)."""

            saltadas = 0

            while j < n and saltadas <= 1:

                num, usadas = convertir_numero(pal[j:j + 4])

                if num is not None and usadas > 0:
                    return j, num, usadas

                if pal[j] not in NEUTRAS:
                    saltadas += 1

                j += 1

            return None

        while i < n:

            u = uid[i]

            # Borrador caducado: empezar de cero
            if ult_t is not None and tiempos[u] - ult_t > TTL_BORRADOR:
                libro = cap = ver = clave = None
                con_cap = False
                ult_fin = -1
                ult_uid = ult_t = None

            palabra = pal[i]

            # ---------- libro ----------
            enc = _libro_en(pal, i)

            if enc is not None:

                lib, ini, largo, cl = enc

                # "versiculo tres del capitulo cinco de EXODO": el libro
                # llega al final de la misma frase.
                junta = (
                    libro is None
                    and (cap is not None or ver is not None)
                    and ult_uid == u
                    and hueco(i) <= 3
                )

                if not junta:
                    cap = ver = None
                    con_cap = False

                libro, clave = lib, cl
                ult_fin = i + largo
                ult_uid = u
                ult_t = tiempos[u]
                i += largo
                continue

            # ---------- "capitulo N" / "versiculo N" ----------
            es_cap = palabra in PALABRAS_CAPITULO
            es_ver = palabra in MARCADORES_VERSICULO

            if es_cap or es_ver:

                encontrado = numero_desde(i + 1)

                if encontrado is not None and not (
                    libro is not None and hueco(i) > MAX_DESCONOCIDAS_MARCADOR
                ):

                    j, num, usadas = encontrado

                    if es_cap:
                        cap = num
                        con_cap = True
                        if libro is not None:
                            ver = None
                    else:
                        ver = num

                    ult_fin = j + usadas
                    ult_uid = uid[j]
                    ult_t = tiempos[uid[j]]
                    i = j + usadas
                    continue

                i += 1
                continue

            # ---------- número suelto ----------
            if libro is not None:

                num, usadas = convertir_numero(pal[i:i + 4])

                if num is not None and usadas > 0:

                    asignado = False
                    limite = (
                        MAX_DESCONOCIDAS_NUMERO
                        + (1 if self._comando_activo() else 0)
                    )

                    if i > 0 and pal[i - 1] in CORRECCION and cap is not None:
                        # "dieciseis, NO, diecisiete"
                        if ver is not None:
                            ver = num
                        else:
                            cap = num
                        asignado = True

                    elif hueco(i) <= limite:

                        if cap is None:
                            cap = num
                            asignado = True
                        elif ver is None:
                            ver = num
                            asignado = True
                        elif ver == cap:
                            # "isaias uno ... uno dieciocho"
                            ver = num
                            asignado = True

                    if asignado:
                        ult_fin = i + usadas
                        ult_uid = u
                        ult_t = tiempos[u]

                    i += usadas
                    continue

            i += 1

        # ---------- resultado ----------
        if libro is not None and cap is not None:
            modo = "completo"
        elif libro is None and cap is not None:
            modo = "implicito"          # "capitulo veinte" (sin libro)
        elif libro is None and ver is not None:
            modo = "ver_solo"           # "versiculo ocho"
        else:
            return None

        return {
            "libro": libro, "cap": cap, "ver": ver,
            "clave": clave, "con_cap": con_cap, "modo": modo,
        }

    def _valida(self, est):
        """Filtra libros ambiguos (ver CLAVES_ESTRICTAS / CLAVES_NOMBRES)."""

        clave = est["clave"]

        if clave in CLAVES_ESTRICTAS:
            exigir = True
        elif clave in CLAVES_NOMBRES and est["ver"] is None:
            exigir = True
        else:
            return True

        return est["con_cap"] or self._comando_activo()

    def _resolver(self, est):
        """"capitulo veinte" sin libro -> se aplica al último libro usado."""

        if est is None or est["modo"] != "implicito":
            return est

        if (
            self.libro_actual is None
            or time.monotonic() - self.tiempo_capitulo
            > VENTANA_LIBRO_ACTUAL
        ):
            return None

        est = dict(est)
        est["libro"] = self.libro_actual
        est["modo"] = "completo"

        return est

    # ==========================================
    # DECIDIR QUÉ ENVIAR
    # ==========================================

    def _decidir(self, est):
        """Convierte el estado del borrador en un evento (o None)."""

        if est is None:
            return None

        ahora = time.monotonic()
        fallo = self.necesita_cita_completa
        actual = self.posicion_actual

        # ---- versículo suelto, sin saber el capítulo ----
        if est["modo"] == "ver_solo":

            ver = est["ver"]

            if self._versiculo_repetido(ver):
                return None

            return self._resultado_versiculo(ver)

        libro, cap, ver = est["libro"], est["cap"], est["ver"]

        mismo = (
            actual is not None
            and actual[0] == libro
            and actual[1] == cap
        )

        edad = ahora - self.tiempo_posicion

        # Tras un fallo se puede reintentar, pero no en cada parcial.
        if fallo:
            if mismo and actual[2] == ver and edad < 1.5:
                return None
            repetido = False
        else:
            repetido = mismo and edad <= VENTANA_POSICION

        # ---- solo libro + capítulo ----
        if ver is None:

            if repetido:
                self.tiempo_posicion = ahora
                return None

            self.ultimo_versiculo = None
            self._registrar_posicion(libro, cap, None)
            self.necesita_cita_completa = False

            return {
                "tipo": "CAPITULO",
                "libro": libro,
                "capitulo": cap,
                "mostrar_obs": self._consumir_comando(),
            }

        # ---- con versículo ----
        if repetido and actual[2] == ver:
            self.tiempo_posicion = ahora
            return None

        solo = (
            mismo
            and not fallo
            and edad <= VENTANA_SOLO_NUMERO
        )

        self.ultimo_versiculo = ver
        self.tiempo_versiculo = ahora
        self._registrar_posicion(libro, cap, ver)

        return self._resultado_cita(libro, cap, ver, solo)

    # ==========================================
    # PRESENTACIÓN
    # ==========================================

    def _presentacion_en_cola(self, palabras):
        cola = palabras[-MAX_PALABRAS_PRESENTACION:]
        return any(
            _contiene_frase(cola, c.split())
            for c in COMANDOS_PRESENTACION
        )

    # ==========================================
    # PARCIALES VOSK
    # ==========================================

    def procesar_parcial(self, texto):

        palabras = normalizar_palabras(texto, conservar=CONSERVAR)

        if not palabras:
            return None

        # Presentación: se revisa en las últimas palabras de cada parcial
        # (sirve en párrafos largos). La bandera evita repetirla mientras
        # el mismo parcial sigue creciendo.
        if not self.presentacion_en_frase and self._presentacion_en_cola(
            palabras
        ):
            self.presentacion_en_frase = True
            self.comando_hasta = 0.0
            self.pendiente = None

            return {"tipo": "PRESENTACION"}

        if self._hay_comando_cerca(palabras):
            self._armar_comando()

        ahora = time.monotonic()
        pal, uid, tiempos = self._tokens(palabras, ahora)

        largo = self._parsear(pal, uid, tiempos)

        inmediato = largo
        pendiente = None
        espera = 0.0

        # Si el parcial acaba en un número que aún puede crecer
        # ("treinta", "treinta y"), se manda lo anterior y se espera.
        if _termina_incompleto(palabras):

            k = 2 if palabras[-1] == "y" else 1
            corto = self._parsear(pal[:-k], uid[:-k], tiempos)

            if _clave_estado(corto) != _clave_estado(largo):
                inmediato = corto
                pendiente = largo
                espera = ESTABLE_INCOMPLETO

        # Estados que siempre esperan un momento ("capitulo veinte"...)
        if inmediato is not None and _espera_de(inmediato) > 0:
            if pendiente is None:
                pendiente = inmediato
                espera = _espera_de(inmediato)
            inmediato = None

        if pendiente is not None:
            espera = max(espera, _espera_de(pendiente))

        # El que espera: se conserva el reloj mientras siga igual
        previo = self.pendiente

        if pendiente is not None and self._valida(pendiente):

            if (
                previo is not None
                and _clave_estado(previo["estado"])
                == _clave_estado(pendiente)
            ):
                desde = previo["desde"]
            else:
                desde = ahora

            self.pendiente = {
                "estado": pendiente,
                "desde": desde,
                "espera": espera,
            }

        else:
            self.pendiente = None

        if inmediato is None or not self._valida(inmediato):
            return None

        return self._decidir(inmediato)

    def tick(self):
        """
        Se llama con cada bloque de audio: ejecuta lo que ya lleva
        suficiente tiempo estable ("treinta", "capitulo veinte"...).
        """
        pend = self.pendiente

        if pend is None:
            return None

        if time.monotonic() - pend["desde"] < pend["espera"]:
            return None

        self.pendiente = None

        return self._decidir(self._resolver(pend["estado"]))

    # ==========================================
    # RESULTADOS FINALES VOSK
    # ==========================================

    def procesar(self, texto):

        presentacion_ya = self.presentacion_en_frase
        self.presentacion_en_frase = False
        self.pendiente = None

        palabras = normalizar_palabras(texto, conservar=CONSERVAR)

        if not palabras:
            return None

        # --------------------------------------
        # PRESENTACIÓN
        # --------------------------------------

        es_presentacion = False

        if len(palabras) <= MAX_PALABRAS_PRESENTACION:
            es_presentacion = any(
                _contiene_frase(palabras, c.split())
                for c in COMANDOS_PRESENTACION
            )

        if not es_presentacion:
            es_presentacion = (
                len(palabras) == 1
                and palabras[0] in COMANDOS_PRESENTACION_SOLOS
            )

        # Si el parcial ya la mandó no se repite, pero el resto de la
        # frase (citas, versículos...) se sigue procesando.
        if es_presentacion and not presentacion_ya:
            self.comando_hasta = 0.0
            self.enunciados.clear()

            return {"tipo": "PRESENTACION"}

        # --------------------------------------
        # COMANDO BIBLIA
        # --------------------------------------

        if self._hay_comando_cerca(palabras):
            self._armar_comando()

        # --------------------------------------
        # BORRADOR: esta frase pasa a ser parte de lo vigente
        # --------------------------------------

        ahora = time.monotonic()
        pal, uid, tiempos = self._tokens(palabras, ahora)

        self.enunciados.append((palabras, ahora))
        self.enunciados = self.enunciados[-12:]

        est = self._resolver(self._parsear(pal, uid, tiempos))

        if est is not None and self._valida(est):

            evento = self._decidir(est)

            if evento is not None:
                return evento

        # --------------------------------------
        # "MIREMOS EL 18": solo con comando vigente, sin libro, y el
        # número al inicio de la frase.
        # --------------------------------------

        if (
            self._comando_activo()
            and not contiene_libro(" ".join(palabras))
        ):

            for i in range(min(3, len(palabras))):

                numero, _ = convertir_numero(palabras[i:])

                if numero is None:
                    continue

                if self._versiculo_repetido(numero):
                    return None

                return self._resultado_versiculo(numero)

        return None
