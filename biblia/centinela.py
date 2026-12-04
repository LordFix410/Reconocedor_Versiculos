import threading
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

COMANDOS_BIBLIA = {
    "vamonos",
    "vayamonos",
    "miremos",
    "veamos",
    "busquemos",
    "poneme",
    "pongame",
    "leamos",
    "pasemos",
    "saltemos",
    "sigamos",
}

COMANDOS_PRESENTACION = {
    "miramos aqui",
    "vemos aqui",
    "diapositiva",
    "diapositivas",
    "presentacion",
    "regresemos",
    "volvamos",
}

COMANDOS_PRESENTACION_SOLOS = {
    "positiva",
}

MAX_PALABRAS_PRESENTACION = 6

VENTANA_COMANDO = 8.0       # seg que el comando "veamos/leamos" sigue vigente
VENTANA_VERSICULO = 20.0    # seg para ignorar el mismo versículo repetido
PALABRAS_CERCA = 10         # el comando debe estar en las últimas N palabras
TTL_BUFFER = 10.0

# Una cita que repite EXACTAMENTE donde ya se está se ignora durante este tiempo.
VENTANA_POSICION = 25.0

# Tiempo durante el cual se asume que el predicador está LEYENDO el pasaje
# recién abierto: evita que números leídos del propio texto cambien de versículo.
VENTANA_LECTURA_ACTIVA = 14.0

# Espera si un número todavía puede crecer ("treinta" -> "treinta y cinco")
ESTABLE_INCOMPLETO = 0.85

# Ventana en la que basta mandar solo el número de versículo en e-Sword
VENTANA_SOLO_NUMERO = 180.0

CLAVES_ESTRICTAS = {
    "hecho", "cantar", "numeros", "amos",
    "revelacion", "revelaciones", "vivencias",
    "mi",
}

CLAVES_NOMBRES = {
    "marcos", "lucas", "mateo", "daniel", "santiago", "tito",
    "rut", "judas", "ester", "job", "joel", "jonas",
}

NUMEROS_INCOMPLETOS = (
    set(DECENAS) | (set(CENTENAS) - CIEN_EXACTO) | {"veinte"}
)

NUMEROS_ESPERAN_Y = NUMEROS_INCOMPLETOS | {"diez"}

# Borrador corto: evita mezclar palabras de una explicación vieja con una cita nueva
TTL_BORRADOR = 8.0

NEUTRAS = {
    "numero", "en", "su", "eh", "ehh", "em", "mm", "mmm", "hm", "ah",
    "este", "esta", "pues", "bueno", "o", "sea", "digamos", "verdad",
}

CORRECCION = {"no", "perdon", "perdone", "disculpe", "mejor", "digo"}
CONSERVAR = {"no"}

MAX_DESCONOCIDAS_NUMERO = 0
MAX_DESCONOCIDAS_MARCADOR = 4

ESPERA_SIN_LIBRO = 0.9
ESPERA_SOLO_VERSICULO = 0.55

VENTANA_LIBRO_ACTUAL = 600.0

MARCADORES_VERSICULO = {"versiculo", "versiculos", "verso", "versos"}


def _contiene_frase(palabras, frase):
    n = len(frase)
    return any(
        palabras[i:i + n] == frase
        for i in range(len(palabras) - n + 1)
    )


def _termina_incompleto(palabras):
    if not palabras:
        return False

    if palabras[-1] in NUMEROS_INCOMPLETOS:
        return True

    return (
        palabras[-1] == "y"
        and len(palabras) > 1
        and palabras[-2] in NUMEROS_ESPERAN_Y
    )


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
        self._lock = threading.Lock()
        self.max_palabras = max_palabras
        self.buffer = []

        self.comando_hasta = 0.0
        self.ultimo_evento = None
        self.tiempo_ultimo_evento = 0.0
        self.bloqueo_duplicado = 2.0

        self.ultimo_versiculo = None
        self.tiempo_versiculo = 0.0

        self.libro_actual = None
        self.capitulo_actual = None
        self.tiempo_capitulo = 0.0

        self.enunciados = []
        self.pendiente = None
        self.presentacion_en_frase = False
        self.necesita_cita_completa = False

        self.posicion_actual = None
        self.tiempo_posicion = 0.0

        # Marca hasta cuándo estamos en medio de una lectura recién proyectada
        self.lectura_hasta = 0.0

    # ==========================================
    # FIN DE FRASE / FALLOS
    # ==========================================

    def fin_de_frase(self):
        with self._lock:
            self.pendiente = None
            self.presentacion_en_frase = False

    def marcar_fallo(self):
        with self._lock:
            self.necesita_cita_completa = True
            self.lectura_hasta = 0.0

    # ==========================================
    # COMANDO DE BIBLIA Y LECTURA ACTIVA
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

    def _en_lectura_activa(self):
        return time.monotonic() < self.lectura_hasta

    def _limpiar_borrador(self):
        """Evita que frases ya ejecutadas contaminen lo que el predicador lea después."""
        self.enunciados.clear()
        self.pendiente = None

    # ==========================================
    # POSICIÓN
    # ==========================================

    def _registrar_posicion(self, libro, capitulo, versiculo):
        ahora = time.monotonic()
        self.posicion_actual = (libro, capitulo, versiculo)
        self.tiempo_posicion = ahora
        self.libro_actual = libro
        self.capitulo_actual = capitulo
        self.tiempo_capitulo = ahora
        # Al abrir una cita o versículo, protegemos los siguientes segundos de lectura
        self.lectura_hasta = ahora + VENTANA_LECTURA_ACTIVA

    def _resultado_cita(self, libro, capitulo, versiculo, solo_numero):
        self._limpiar_borrador()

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
        self._limpiar_borrador()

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
        n = len(pal)
        libro = cap = ver = clave = None
        con_cap = False
        con_ver = False
        corregido = False
        ult_fin = -1
        ult_uid = None
        ult_t = None
        i = 0

        def hueco(j):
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

            if ult_t is not None and tiempos[u] - ult_t > TTL_BORRADOR:
                libro = cap = ver = clave = None
                con_cap = False
                con_ver = False
                corregido = False
                ult_fin = -1
                ult_uid = ult_t = None

            palabra = pal[i]

            # ---------- libro ----------
            enc = _libro_en(pal, i)

            if enc is not None:
                lib, ini, largo, cl = enc

                junta = (
                    libro is None
                    and (cap is not None or ver is not None)
                    and ult_uid == u
                    and hueco(i) <= 3
                )

                if not junta:
                    cap = ver = None
                    con_cap = False
                    con_ver = False
                    corregido = False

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
                            con_ver = False
                    else:
                        ver = num
                        con_ver = True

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
                        if ver is not None:
                            ver = num
                        else:
                            cap = num
                        asignado = True
                        corregido = True

                    elif hueco(i) <= limite:
                        if cap is None:
                            cap = num
                            asignado = True
                        elif ver is None:
                            ver = num
                            asignado = True
                        elif ver == cap:
                            ver = num
                            asignado = True

                    if asignado:
                        ult_fin = i + usadas
                        ult_uid = u
                        ult_t = tiempos[u]

                    i += usadas
                    continue

            i += 1

        if libro is not None and cap is not None:
            modo = "completo"
        elif libro is None and cap is not None:
            modo = "implicito"
        elif libro is None and ver is not None:
            modo = "ver_solo"
        else:
            return None

        return {
            "libro": libro,
            "cap": cap,
            "ver": ver,
            "clave": clave,
            "con_cap": con_cap,
            "con_ver": con_ver,
            "corregido": corregido,
            "modo": modo,
        }

    def _valida(self, est):
        clave = est["clave"]

        if clave in CLAVES_ESTRICTAS:
            exigir = True
        elif clave in CLAVES_NOMBRES and est["ver"] is None:
            exigir = True
        else:
            return True

        return est["con_cap"] or self._comando_activo()

    def _resolver(self, est):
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

    def _decidir(self, est, es_parcial=False):
        if est is None:
            return None

        ahora = time.monotonic()
        fallo = self.necesita_cita_completa
        actual = self.posicion_actual

        # Protección durante lectura activa:
        # Si ya estamos leyendo un pasaje, no cambiamos por números sueltos
        # a menos que haya intención explícita ("versículo...", "capítulo...",
        # comando activo como "veamos/leamos/sigamos", o corrección "no, el 17").
        if (
            self._en_lectura_activa()
            and not self._comando_activo()
            and not est.get("con_ver")
            and not est.get("con_cap")
            and not est.get("corregido")
        ):
            if est["modo"] == "ver_solo":
                return None
            if (
                actual is not None
                and est["libro"] == actual[0]
                and est["cap"] == actual[1]
            ):
                return None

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

        if fallo:
            if mismo and actual[2] == ver and edad < 1.5:
                return None
            repetido = False
        else:
            repetido = mismo and edad <= VENTANA_POSICION

        # ---- solo libro + capítulo ----
        if ver is None:
            # Si estamos leyendo ese mismo libro, en parcial no saltamos de capítulo
            # sin palabra "capítulo" o comando activo (evita saltos por números leídos).
            if (
                es_parcial
                and actual is not None
                and actual[0] == libro
                and not est.get("con_cap")
                and not self._comando_activo()
            ):
                return None

            if repetido:
                # No reiniciamos tiempo_posicion para no alargar artificialmente
                # la ventana de solo-número mientras lee.
                return None

            self.ultimo_versiculo = None
            self._registrar_posicion(libro, cap, None)
            self.necesita_cita_completa = False
            self._limpiar_borrador()

            return {
                "tipo": "CAPITULO",
                "libro": libro,
                "capitulo": cap,
                "mostrar_obs": self._consumir_comando(),
            }

        # ---- con versículo ----
        if repetido and actual[2] == ver:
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
        with self._lock:
            palabras = normalizar_palabras(texto, conservar=CONSERVAR)

            if not palabras:
                return None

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

            if _termina_incompleto(palabras):
                k = 2 if palabras[-1] == "y" else 1
                corto = self._parsear(pal[:-k], uid[:-k], tiempos)

                if _clave_estado(corto) != _clave_estado(largo):
                    inmediato = corto
                    pendiente = largo
                    espera = ESTABLE_INCOMPLETO

            if inmediato is not None and _espera_de(inmediato) > 0:
                if pendiente is None:
                    pendiente = inmediato
                    espera = _espera_de(inmediato)
                inmediato = None

            if pendiente is not None:
                espera = max(espera, _espera_de(pendiente))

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

            return self._decidir(inmediato, es_parcial=True)

    def tick(self):
        with self._lock:
            pend = self.pendiente

            if pend is None:
                return None

            if time.monotonic() - pend["desde"] < pend["espera"]:
                return None

            self.pendiente = None

            return self._decidir(self._resolver(pend["estado"]), es_parcial=True)

    # ==========================================
    # RESULTADOS FINALES VOSK
    # ==========================================

    def procesar(self, texto):
        with self._lock:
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

            if es_presentacion and not presentacion_ya:
                self.comando_hasta = 0.0
                self.lectura_hasta = 0.0
                self._limpiar_borrador()

                return {"tipo": "PRESENTACION"}

            # --------------------------------------
            # COMANDO BIBLIA
            # --------------------------------------

            if self._hay_comando_cerca(palabras):
                self._armar_comando()

            # --------------------------------------
            # BORRADOR
            # --------------------------------------

            ahora = time.monotonic()
            pal, uid, tiempos = self._tokens(palabras, ahora)

            self.enunciados.append((palabras, ahora))
            self.enunciados = self.enunciados[-8:]

            est = self._resolver(self._parsear(pal, uid, tiempos))

            if est is not None and self._valida(est):
                evento = self._decidir(est, es_parcial=False)

                if evento is not None:
                    return evento

            # --------------------------------------
            # "MIREMOS EL 18": solo con comando vigente, sin libro,
            # y solo si la frase es corta (evita párrafos largos con números).
            # --------------------------------------

            if (
                self._comando_activo()
                and len(palabras) <= 7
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