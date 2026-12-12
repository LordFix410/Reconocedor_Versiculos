import unicodedata
import re


REEMPLAZOS = {
    "primera": "1",
    "primer": "1",
    "primero": "1",
    "segunda": "2",
    "segundo": "2",
    # Vosk a veces oye "segunda" como "segun" ("segun timoteo tres dieciseis").
    # Solo se convierte si lo que sigue es un libro numerado (ver abajo).
    "segun": "2",
    "tercera": "3",
    "tercer": "3",
    "tercero": "3",
}

# "segun juan 3:16" casi siempre es "según Juan" (el evangelio),
# no "2 Juan", así que con "segun" no se convierte antes de estos libros.
EXCEPCIONES_SEGUN = {"juan"}


PALABRAS_RELLENO = {
    "libro",
    "carta",
    "epistola",
    "apostol",
    "san",
    "santo",
    "de",
    "del",
    "la",
    "las",
    "el",
    "los",
    "a",
    "pablo",
    "apostoles",
    "es",
    "y",
    "no",
    "estoy",
    "mal",
    "vamos",
    "a",
    "ver",
    "el"
}


def quitar_tildes(texto):

    texto = unicodedata.normalize(
        "NFD",
        texto.lower()
    )

    return "".join(
        letra
        for letra in texto
        if unicodedata.category(letra) != "Mn"
    )


# La "y" solo se conserva cuando forma parte de un número compuesto
# ("cuarenta y cinco", "treinta y" colgando al final de un parcial).
# En cualquier otro lugar se sigue descartando, como antes.
DECENAS_Y = {
    "diez", "veinte", "treinta", "cuarenta", "cincuenta",
    "sesenta", "setenta", "ochenta", "noventa",
}
UNIDADES_Y = {
    "uno", "dos", "tres", "cuatro", "cinco",
    "seis", "siete", "ocho", "nueve",
}


LIBROS_NUMERADOS = {
    "samuel", "reyes", "cronicas", "corintios",
    "tesalonicenses", "timoteo", "pedro", "juan",
}


def normalizar_palabras(texto, conservar=()):

    texto = re.sub(r"(?<=\d)[:.](?=\d)", " ", texto)
    palabras = re.sub(r"[,;!?¿¡]", " ", quitar_tildes(texto)).split()
    resultado = []

    for i, palabra in enumerate(palabras):

        if palabra in REEMPLAZOS:

            # Solo convertir si lo que sigue es un libro numerado
            siguiente = next(
                (p for p in palabras[i + 1:]
                 if p not in PALABRAS_RELLENO),
                None
            )

            convertir = siguiente in LIBROS_NUMERADOS

            if palabra == "segun" and siguiente in EXCEPCIONES_SEGUN:
                convertir = False

            resultado.append(
                REEMPLAZOS[palabra]
                if convertir
                else palabra
            )
            continue

        if palabra == "y":

            anterior = resultado[-1] if resultado else None
            siguiente = palabras[i + 1] if i + 1 < len(palabras) else None

            if (
                anterior in DECENAS_Y
                and (siguiente is None or siguiente in UNIDADES_Y)
            ):
                resultado.append("y")

            continue

        # `conservar`: palabras que NO se descartan aunque sean relleno
        # (el centinela conserva "no" para detectar correcciones).
        if palabra in PALABRAS_RELLENO and palabra not in conservar:
            continue

        resultado.append(palabra)

    return resultado
