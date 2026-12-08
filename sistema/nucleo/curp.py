"""Validación, extracción de sugerencias y comprobación de iniciales de la CURP (Paso 10, Punto 11).

Opera 100 % en local con la estructura pública de RENAPO (sin consultar servicios externos, regla 5 de AGENTS.md).
"""
from datetime import date
import re
import unicodedata

DICCIONARIO_DV = "0123456789ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"

ENTIDADES = {
    "AS": "Aguascalientes",
    "BC": "Baja California",
    "BS": "Baja California Sur",
    "CC": "Campeche",
    "CL": "Coahuila",
    "CM": "Colima",
    "CS": "Chiapas",
    "CH": "Chihuahua",
    "DF": "Ciudad de México",
    "DG": "Durango",
    "GT": "Guanajuato",
    "GR": "Guerrero",
    "HG": "Hidalgo",
    "JC": "Jalisco",
    "MC": "Estado de México",
    "MN": "Michoacán",
    "MS": "Morelos",
    "NT": "Nayarit",
    "NL": "Nuevo León",
    "OC": "Oaxaca",
    "PL": "Puebla",
    "QT": "Querétaro",
    "QR": "Quintana Roo",
    "SP": "San Luis Potosí",
    "SL": "Sinaloa",
    "SR": "Sonora",
    "TC": "Tabasco",
    "TS": "Tamaulipas",
    "TL": "Tlaxcala",
    "VZ": "Veracruz",
    "YN": "Yucatán",
    "ZS": "Zacatecas",
    "NE": "Nacido en el extranjero",
}

SEXOS = {
    "H": "Hombre",
    "M": "Mujer",
    "X": "No binario",
}

PREPOSICIONES = {
    "DA", "DAS", "DE", "DEL", "DER", "DI", "DIE", "DD", "EL", "LA", "LOS", "LAS",
    "LE", "LES", "MAC", "MC", "VAN", "VON", "Y",
}

NOMBRES_OMITIBLES = {"MARIA", "MA", "MA.", "JOSE", "J", "J."}

ALTISONANTES = {
    "BACA", "BAKA", "BUEI", "BUEY", "CACA", "CACO", "CAGA", "CAGO", "CAKA", "CAKO",
    "COGE", "COGI", "COJA", "COJE", "COJI", "COJO", "COLA", "CULO", "FALO", "FETO",
    "GETA", "GUEI", "GUEY", "JETA", "JOTO", "KACA", "KACO", "KAGA", "KAGO", "KAKA",
    "KAKO", "KOGE", "KOGI", "KOJA", "KOJE", "KOJI", "KOJO", "KOLA", "KULO", "LILO",
    "LOCA", "LOCO", "LOKA", "LOKO", "MAME", "MAMO", "MEAR", "MEAS", "MEON", "MIAR",
    "MION", "MOCO", "MOKO", "MULA", "MULO", "NACA", "NACO", "PEDA", "PEDO", "PENE",
    "PIPI", "PITO", "POPO", "PUTA", "PUTO", "QULO", "RATA", "ROBA", "ROBE", "ROBO",
    "RUIN", "SENO", "TETA", "VACA", "VAGA", "VAGO", "VAKA", "VUEI", "VUEY", "WUEI",
    "WUEY",
}

RE_CURP = re.compile(r"^[A-Z][AEIOUX][A-Z]{2}\d{6}[HMX][A-Z]{2}[B-DF-HJ-NP-TV-Z]{3}[0-9A-Z]\d$")


def normalizar_curp(valor):
    return (valor or "").strip().upper()


def _limpiar_palabra(texto):
    texto = unicodedata.normalize("NFKD", (texto or "").upper())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^A-Z\s.]", " ", texto)
    return " ".join(texto.split())


def calcular_digito_verificador(curp17):
    """Calcula el dígito verificador RENAPO (posición 18) a partir de los primeros 17 caracteres."""
    curp17 = normalizar_curp(curp17)[:17]
    suma = 0
    for idx, ch in enumerate(curp17):
        pos = DICCIONARIO_DV.find(ch)
        if pos < 0:
            pos = 0
        suma += pos * (18 - idx)
    digito = (10 - (suma % 10)) % 10
    return str(digito)


def extraer_datos(curp):
    """Valida formato + dígito verificador y extrae fecha de nacimiento, sexo, entidad y nacionalidad.

    Devuelve ``{"valida": bool, "errores": [...], "fecha_nacimiento": date|None, "sexo": str, "sexo_etiqueta": str,
    "entidad_clave": str, "entidad_nombre": str, "nacionalidad": str}``.
    """
    c = normalizar_curp(curp)
    errores = []
    if len(c) != 18:
        errores.append("La CURP debe tener exactamente 18 caracteres.")
        return {"valida": False, "errores": errores}
    if not RE_CURP.match(c):
        errores.append("La CURP no cumple con la estructura oficial de 18 caracteres de RENAPO.")
        return {"valida": False, "errores": errores}

    entidad_clave = c[11:13]
    if entidad_clave not in ENTIDADES:
        errores.append(f"La clave de entidad «{entidad_clave}» en la CURP no es válida.")

    aa, mm, dd = int(c[4:6]), int(c[6:8]), int(c[8:10])
    siglo = 1900 if c[16].isdigit() else 2000
    fecha_nac = None
    try:
        fecha_nac = date(siglo + aa, mm, dd)
    except ValueError:
        errores.append(f"La fecha de nacimiento ({c[4:10]}) codificada en la CURP no es válida.")

    esperado = calcular_digito_verificador(c[:17])
    if c[17] != esperado:
        errores.append(f"El dígito verificador de la CURP es incorrecto (se esperaba «{esperado}», llegó «{c[17]}»).")

    sexo = c[10]
    nacionalidad = "" if entidad_clave == "NE" else "Mexicana"
    return {
        "valida": len(errores) == 0,
        "errores": errores,
        "curp": c,
        "fecha_nacimiento": fecha_nac,
        "fecha_nacimiento_iso": fecha_nac.isoformat() if fecha_nac else "",
        "sexo": sexo,
        "sexo_etiqueta": SEXOS.get(sexo, sexo),
        "entidad_clave": entidad_clave,
        "entidad_nombre": ENTIDADES.get(entidad_clave, ""),
        "nacionalidad": nacionalidad,
    }


def _parte_significativa(texto, es_nombre=False):
    palabras = [p for p in _limpiar_palabra(texto).split() if p]
    filtradas = [p for p in palabras if p.rstrip(".") not in PREPOSICIONES]
    if not filtradas:
        filtradas = palabras
    if es_nombre and len(filtradas) > 1 and filtradas[0] in NOMBRES_OMITIBLES:
        filtradas = filtradas[1:]
    return (filtradas[0].replace(".", "") if filtradas else "")


def iniciales_esperadas(nombre, primer_apellido, segundo_apellido=""):
    """Calcula las 4 iniciales de la CURP aplicando reglas RENAPO (MARIA/JOSE, preposiciones, altisonantes)."""
    ap1 = _parte_significativa(primer_apellido)
    ap2 = _parte_significativa(segundo_apellido)
    nom = _parte_significativa(nombre, es_nombre=True)
    if not ap1 or not nom:
        return ""
    l1 = ap1[0]
    l2 = next((ch for ch in ap1[1:] if ch in "AEIOU"), "X")
    l3 = ap2[0] if ap2 else "X"
    l4 = nom[0]
    prefijo = f"{l1}{l2}{l3}{l4}"
    if prefijo in ALTISONANTES:
        prefijo = f"{prefijo[0]}X{prefijo[2:]}"
    return prefijo


def comprobar_iniciales(curp, nombre, primer_apellido, segundo_apellido=""):
    """Comprueba si las 4 iniciales de la CURP coinciden con el nombre y apellidos capturados.

    Devuelve un texto de aviso (no bloqueante) si no coinciden, o cadena vacía si coinciden o faltan datos.
    """
    c = normalizar_curp(curp)
    if len(c) < 4:
        return ""
    esperadas = iniciales_esperadas(nombre, primer_apellido, segundo_apellido)
    if not esperadas:
        return ""
    if c[:4] != esperadas:
        return (
            f"Aviso: las iniciales de la CURP ({c[:4]}) no coinciden con las esperadas para el nombre capturado "
            f"({esperadas}). Verifique que no haya un error de captura (no bloquea el registro)."
        )
    return ""


def aplicar_sugerencias_sin_sobrescribir(destino: dict, curp: str):
    """Devuelve un dict nuevo rellenando solo los campos vacíos con las sugerencias extraídas de la CURP."""
    info = extraer_datos(curp)
    resultado = dict(destino or {})
    if not info.get("valida"):
        return resultado, info
    propuestas = {
        "fecha_nacimiento": info["fecha_nacimiento_iso"],
        "sexo": info["sexo"],
        "entidad_nacimiento": info["entidad_nombre"],
        "nacionalidad": info["nacionalidad"],
    }
    for clave, valor in propuestas.items():
        if valor and not (resultado.get(clave) or "").strip():
            resultado[clave] = valor
    return resultado, info
