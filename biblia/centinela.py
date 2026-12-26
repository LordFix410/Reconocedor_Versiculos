import threading
import time

from biblia.detector import (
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
    "versos",
}

COMANDOS_BIBLIA = {
    "vamonos",
    "vayamonos",
    "vamos",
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

# Cambio a presentación: nunca se activa por "regresemos" o "volvamos"
# aislados. Se requiere una acción junto con un destino explícito.
VERBOS_PRESENTACION = {
    "regresemos", "regrese", "regresamos", "regresabamos",
    "volvamos", "regresar", "miremos", "veamos",
    "miramos", "vemos", "pasemos",
}

DESTINOS_PRESENTACION = {
    "diapositiva", "diapositivas", "presentacion",
    "pantalla", "proyeccion",
    "positiva",  # posible transcripción de Vosk para "diapositiva"
    "aca",  # destino hablado como "regresemos acá"
}

# Estas dos expresiones históricas se conservan como comandos completos.
FRASES_PRESENTACION_DIRECTAS = {
    ("miramos", "aqui"),
    ("vemos", "aqui"),
}

DESTINOS_BIBLIA = {
    "biblia", "bible", "texto", "pasaje", "cita",
    "capitulo", "versiculo", "versiculos", "verso", "versos",
    "escritura",
}

MAX_PALABRAS_PRESENTACION = 6

VENTANA_COMANDO = 8.0
VENTANA_VERSICULO = 20.0
PALABRAS_CERCA = 10
VENTANA_POSICION = 25.0
VENTANA_LECTURA_ACTIVA = 8.0

ESTABLE_INCOMPLETO = 0.45

# Corte duro para que ninguna espera o borrador en construcción se quede pegado:
# si pasa este tiempo o este número de cambios sin cerrar, se rompe/limpia.
MAX_SEGUNDOS_ESPERA = 6.0
MAX_PASOS_ESPERA = 12

VENTANA_SOLO_NUMERO = 180.0

CLAVES_ESTRICTAS = {
    "hecho", "cantar", "numeros", "amos",
    "revelacion", "revelaciones", "vivencias",
    "mi",
}

CLAVES_NOMBRES = {
    "marcos", "lucas", "mateo", "daniel", "santiago", "tito",
    "rut", "ruth", "judas", "ester", "job", "joel", "jonas",
}

NUMEROS_INCOMPLETOS = (
    set(DECENAS) | (set(CENTENAS) - CIEN_EXACTO) | {"veinte"}
)

NUMEROS_ESPERAN_Y = NUMEROS_INCOMPLETOS | {"diez"}

TTL_BORRADOR = 12.0
ESPERA_CAPITULO = 0.65
UN_SOLO_CAPITULO = {"Abdias", "Filemon", "2 Juan", "3 Juan", "Judas"}

NEUTRAS = {
    "numero", "en", "su", "eh", "ehh", "em", "mm", "mmm", "hm", "ah",
    "este", "esta", "pues", "bueno", "o", "sea", "digamos", "verdad",
    "y", "el", "la", "los", "las", "de", "del", "creo", "que",
}

CORRECCION = {"no", "perdon", "perdone", "disculpe", "mejor", "digo"}
CONSERVAR = {"no", "vamos"}

MAX_DESCONOCIDAS_NUMERO = 2
MAX_DESCONOCIDAS_MARCADOR = 4

ESPERA_SIN_LIBRO = 0.8
ESPERA_SOLO_VERSICULO = 0.20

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
    if est["modo"] == "completo" and est["ver"] is None:
        return ESPERA_CAPITULO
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
        # Evita repetir el atajo de OBS mientras Vosk amplía el mismo parcial.
        self.biblia_en_frase = False
        self.necesita_cita_completa = False

        self.posicion_actual = None
        self.tiempo_posicion = 0.0
        self.lectura_hasta = 0.0

    # ==========================================
    # FIN DE FRASE / FALLOS
    # ==========================================

    def fin_de_frase(self):
        with self._lock:
            self.pendiente = None
            self.presentacion_en_frase = False
            self.biblia_en_frase = False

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
        # Si la escena ya cambió al detectar el parcial, no volver a
        # enviar Ctrl+Shift+F11 al ejecutar la cita.
        return activo and not self.biblia_en_frase

    def _hay_comando_cerca(self, palabras):
        """
        Para entrar a Biblia se exige un verbo + destino/contexto bíblico.
        Un verbo aislado ("miremos", "busquemos", "vamos") no cambia OBS.

        Se acepta:
          - "miremos en la Biblia"
          - "busquemos el pasaje"
          - "vámonos a Isaías 2"
          - "vamos a Juan 3:16"

        Se rechaza:
          - "miremos el cielo"
          - "busquemos la paz"
          - "vamos a cantar"
        """
        cola = palabras[-PALABRAS_CERCA:]

        indices = [
            i for i, palabra in enumerate(cola)
            if palabra in COMANDOS_BIBLIA
        ]
        if not indices:
            return False

        for i in indices:
            despues = cola[i + 1:]

            if any(p in DESTINOS_BIBLIA for p in despues):
                return True

            for j in range(i + 1, len(cola)):
                encontrado = _libro_en(cola, j)
                if encontrado is None:
                    continue

                _, inicio, largo, clave = encontrado
                fin = inicio + largo

                # Libros que también son nombres/palabras comunes exigen
                # un número o marcador de capítulo/versículo después.
                if clave in CLAVES_ESTRICTAS or clave in CLAVES_NOMBRES:
                    resto = cola[fin:]
                    tiene_numero = convertir_numero(resto)[0] is not None
                    tiene_marcador = any(
                        p in PALABRAS_CAPITULO or p in MARCADORES_VERSICULO
                        for p in resto
                    )
                    if not (tiene_numero or tiene_marcador):
                        continue

                return True

        return False

    def _en_lectura_activa(self):
        return time.monotonic() < self.lectura_hasta

    def _limpiar_borrador(self):
        self.enunciados.clear()
        self.pendiente = None

    def _romper_espera_si_excede(self, ahora):
        """Rompe la espera si lleva demasiado tiempo o demasiados cambios."""
        pend = self.pendiente
        if pend is None:
            return

        if (
            ahora - pend["inicio_total"] > MAX_SEGUNDOS_ESPERA
            or pend["pasos"] > MAX_PASOS_ESPERA
        ):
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
        self.lectura_hasta = ahora + VENTANA_LECTURA_ACTIVA

    def _resultado_cita(self, libro, capitulo, versiculo, solo_numero):
        self._limpiar_borrador()

        if solo_numero and libro is None:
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
            self.libro_actual is not None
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
            and self.posicion_actual is not None
            and self.posicion_actual[2] == numero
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

            while j < n and saltadas <= 2:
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

            # ---------- número suelto tras libro ("juan 3 16" o "juan 3 no 16") ----------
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
                        

                    if asignado:
                        ult_fin = i + usadas
                        ult_uid = u
                        ult_t = tiempos[u]

                    i += usadas
                    continue

            i += 1

        if libro in UN_SOLO_CAPITULO and cap is None and ver is not None:
            cap = 1

        if libro is not None and cap is not None:
            modo = "completo"
        elif libro is None and cap is not None:
            modo = "implicito"
        elif libro is None and ver is not None and con_ver:
            # REGLA ESTRICTA: un número sin libro solo se trata como versículo
            # si se dijo explícitamente "verso" / "versículo".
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
        if any(n is not None and not 1 <= n <= limite for n, limite in ((est["cap"], 150), (est["ver"], 176))):
            return False
        from biblia.validacion import CAPITULOS
        if est["libro"] in CAPITULOS and est["cap"] is not None and est["cap"] > CAPITULOS[est["libro"]]:
            return False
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
        if est is None or not self._valida(est):
            return None

        ahora = time.monotonic()
        fallo = self.necesita_cita_completa
        actual = self.posicion_actual

        # Protección durante lectura activa: si no hay señal explícita
        # ("versículo", "capítulo", comando activo o corrección), no cambia.
        if (
            self._en_lectura_activa()
            and not self._comando_activo()
            and not est.get("con_ver")
            and not est.get("con_cap")
            and not est.get("corregido")
            and not (est["modo"] == "completo" and est["ver"] is not None)
        ):
            if est["modo"] == "ver_solo":
                return None
            if (
                actual is not None
                and est["libro"] == actual[0]
                and est["cap"] == actual[1]
            ):
                return None

        # ---- versículo explícito ("verso 10" / "versículo 18") ----
        if est["modo"] == "ver_solo":
            if not est.get("con_ver"):
                return None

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
            repetido = mismo

        # ---- solo libro + capítulo ----
        if ver is None:
            if repetido:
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

        # ---- cita completa ("juan 3 16") -> se manda de una ----
        if repetido and (actual[2] or 1) == ver:
            self._limpiar_borrador()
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
        """
        Evita cambios de escena por palabras sueltas.

        Ejemplo:
          "regresemos al Dios verdadero" -> NO cambia.
          "regresemos a la diapositiva" -> cambia.
          "volvamos a la presentación" -> cambia.
        """
        cola = palabras[-MAX_PALABRAS_PRESENTACION:]

        # Frases explícitas que ya se utilizaban como órdenes.
        if any(
            _contiene_frase(cola, list(frase))
            for frase in FRASES_PRESENTACION_DIRECTAS
        ):
            return True

        tiene_verbo = any(p in VERBOS_PRESENTACION for p in cola)
        tiene_destino = any(p in DESTINOS_PRESENTACION for p in cola)

        return tiene_verbo and tiene_destino

    # ==========================================
    # PARCIALES VOSK
    # ==========================================

    def procesar_parcial(self, texto):
        with self._lock:
            ahora = time.monotonic()
            self._romper_espera_si_excede(ahora)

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

                # Cambiar a la escena Biblia apenas se reconoce el comando,
                # sin esperar a que Vosk termine de reconocer libro/capítulo.
                # La bandera evita repetir el atajo en cada parcial posterior.
                if not self.biblia_en_frase:
                    self.biblia_en_frase = True
                    self.pendiente = None
                    return {"tipo": "BIBLIA"}

            pal, uid, tiempos = self._tokens(palabras, ahora)

            largo = self._parsear(pal, uid, tiempos)

            inmediato = largo
            pendiente = None
            espera = 0.0

            # Si el parcial acaba en un número incompleto ("treinta", "treinta y"),
            # espera un momento por si crece antes de cerrar.
            if _termina_incompleto(palabras):
                k = 2 if palabras[-1] == "y" else 1
                corto = self._parsear(pal[:-k], uid[:-k], tiempos)

                if _clave_estado(corto) != _clave_estado(largo):
                    inmediato = None
                    pendiente = largo
                    espera = ESTABLE_INCOMPLETO

            # Si ya viene cita completa ("juan 3 16") o se está corrigiendo ("no, 16"),
            # se manda de inmediato sin retenerla por esperas secundarias.
            if (
                inmediato is not None
                and inmediato.get("modo") == "completo"
                and inmediato.get("ver") is not None
            ):
                pendiente = None
                espera = 0.0
            elif inmediato is not None and _espera_de(inmediato) > 0:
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
                    inicio_total = previo["inicio_total"]
                    pasos = previo["pasos"] + 1
                else:
                    desde = ahora
                    inicio_total = ahora
                    pasos = 1

                if (
                    ahora - inicio_total > MAX_SEGUNDOS_ESPERA
                    or pasos > MAX_PASOS_ESPERA
                ):
                    # Corte duro: se rompe la espera y se ejecuta lo que ya haya
                    self.pendiente = None
                    if self._valida(pendiente):
                        return self._decidir(pendiente, es_parcial=True)
                    return None

                self.pendiente = {
                    "estado": pendiente,
                    "desde": desde,
                    "inicio_total": inicio_total,
                    "pasos": pasos,
                    "espera": espera,
                }
            else:
                self.pendiente = None

            if inmediato is None or not self._valida(inmediato):
                return None

            return self._decidir(inmediato, es_parcial=True)

    def tick(self):
        with self._lock:
            ahora = time.monotonic()
            self._romper_espera_si_excede(ahora)

            pend = self.pendiente

            if pend is None:
                return None

            if ahora - pend["desde"] < pend["espera"]:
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
                self.biblia_en_frase = False
                return None

            # --------------------------------------
            # PRESENTACIÓN
            # --------------------------------------

            es_presentacion = False

            if len(palabras) <= MAX_PALABRAS_PRESENTACION:
                es_presentacion = self._presentacion_en_cola(palabras)

            if es_presentacion and not presentacion_ya:
                self.comando_hasta = 0.0
                self.lectura_hasta = 0.0
                self._limpiar_borrador()
                self.biblia_en_frase = False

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
            self.enunciados = self.enunciados[-6:]

            est = self._resolver(self._parsear(pal, uid, tiempos))

            if est is not None and self._valida(est):
                evento = self._decidir(est, es_parcial=False)

                if evento is not None:
                    return evento
                if est.get("ver") is not None:
                    self._limpiar_borrador()

            return None