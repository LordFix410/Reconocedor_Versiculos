from biblia.centinela import Centinela
from biblia.esword import buscar
from biblia.obs import mostrar_presentacion, mostrar_biblia
from biblia.acciones import enviar


class Controlador:


    def __init__(self):

        self.centinela = Centinela()

    def procesar(self, texto):

        evento = self.centinela.procesar(
            texto
        )

        self._ejecutar(
            evento,
            rapido=False
        )

    def procesar_parcial(self, texto):

        evento = (
            self.centinela.procesar_parcial(
                texto
            )
        )

        self._ejecutar(
            evento,
            rapido=True
        )

    def tick(self):
        """
        Se llama con cada bloque de audio: envía capítulos sueltos
        que ya llevan un momento estables (sin esperar al final).
        """
        evento = self.centinela.tick()

        self._ejecutar(
            evento,
            rapido=True
        )

    def fin_de_frase(self):
        """Vosk cerró una frase sin texto."""
        self.centinela.fin_de_frase()

    def _buscar_y_avisar(self, cita, mostrar_obs=False):
        """
        Corre en el hilo de acciones. Si e-Sword falla, se le avisa al
        centinela para que el siguiente versículo vaya con cita completa.
        """
        ok = buscar(cita, mostrar_obs=mostrar_obs)

        if not ok:
            self.centinela.marcar_fallo()

    def _ejecutar(
        self,
        evento,
        rapido=False
    ):

        if evento is None:
            return

        tipo = evento["tipo"]

        # -------------------------
        # PRESENTACIÓN
        # -------------------------

        if tipo == "PRESENTACION":

            print("🖥️ Presentación")

            enviar("presentación", mostrar_presentacion)
            return

        # -------------------------
        # ENTRAR A LA ESCENA BIBLIA
        # -------------------------

        if tipo == "BIBLIA":

            print("📺 Escena Biblia")

            enviar("biblia", mostrar_biblia)
            return

        # -------------------------
        # CAPÍTULO
        # -------------------------

        if tipo == "CAPITULO":

            cita = (
                f'{evento["libro"]} '
                f'{evento["capitulo"]}'
            )

        # -------------------------
        # CITA COMPLETA
        # -------------------------

        elif tipo == "REFERENCIA":

            cita = (
                f'{evento["libro"]} '
                f'{evento["capitulo"]}:'
                f'{evento["versiculo"]}'
            )

        # -------------------------
        # VERSÍCULO
        # -------------------------

        elif tipo == "VERSICULO":

            cita = str(
                evento["versiculo"]
            )

        else:
            return

        if rapido:
            print("⚡", cita)
        else:
            print("📖", cita)

        # Se ejecuta en el hilo de acciones: Vosk no espera a e-Sword.
        enviar(
            f"buscar {cita}",
            self._buscar_y_avisar,
            cita,
            mostrar_obs=evento["mostrar_obs"],
            clave=(cita, evento["mostrar_obs"]),
        )
