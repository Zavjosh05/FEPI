"""Datos de celebración y anexo de las reglas del programa y ejercicio del modelo."""
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.formats import date_format
from django.utils.translation import override

from .firma import datos_contrato
from .models import TipoModelo


def celebracion(tipo, lugar, fecha_hora):
    if lugar is None:
        lugar = datos_contrato()["celebracion"]["lugar_inicial"]
    lugar = " ".join(lugar.split())
    if not lugar or len(lugar) > 160:
        raise ValidationError("Indique el lugar de celebración en un máximo de 160 caracteres.")
    local = timezone.localtime(fecha_hora)
    with override("es-mx"):
        fecha = date_format(local, r"j \d\e F \d\e Y").lower()
    hora = local.strftime("%H:%M")
    instrumento = TipoModelo(tipo).label
    return {
        "lugar_celebracion": lugar, "fecha_celebracion": fecha, "hora_celebracion": hora,
        "fecha_hora_celebracion": local.isoformat(timespec="minutes"),
        "celebracion": (f"En {lugar}, siendo las {hora} horas del {fecha}, las partes que se identifican "
                        f"a continuación celebran el presente {instrumento}."),
    }


def partes_del_instrumento(ejercicio, tipo):
    """Conserva los numerales de la fuente. No modifica el texto de la versión validada."""
    if tipo == TipoModelo.ADENDUM:
        return []
    cfg = datos_contrato()["partes"]
    clave = ejercicio.programa.clave
    programa = cfg["programas"].get(clave)
    reglas = ejercicio.datos or {}
    pasos = {p.get("paso"): p for p in reglas.get("mecanica_operativa", [])}
    facultades = ("documentacion", "reintegro")
    numerales = {o["numeral"] for o in reglas.get("obligaciones", [])}
    if (not programa or not reglas.get("derechos") or not reglas.get("obligaciones")
            or not all(p in pasos for p in programa["pasos"])
            or not all(programa[f] in numerales for f in facultades)):
        raise ValidationError("Faltan las reglas de derechos y obligaciones del programa y ejercicio. "
                              "Revise su configuración antes de elaborar el documento.")
    partes = [{
        "nombre": "PROBOSQUE",
        "derechos": [{"numeral": programa[f], "texto": cfg[f]} for f in facultades],
        "obligaciones": [pasos[p] for p in programa["pasos"]],
    }]
    if tipo == TipoModelo.CONVENIO_CONCERTACION:
        partes.append(cfg["conafor"])
    if clave == "PEG":
        partes.append(cfg["nucleo_peg"])
    partes.append({
        "nombre": "Persona Guardabosque" if clave == "PEG" else "Persona beneficiaria",
        "derechos": reglas["derechos"], "obligaciones": reglas["obligaciones"],
    })
    return partes


def texto_anexo(partes):
    lineas = ["Anexo normativo · Derechos y obligaciones de las partes"]
    for parte in partes:
        lineas.append(parte["nombre"])
        for seccion in ("derechos", "obligaciones"):
            lineas.append(seccion.capitalize())
            lineas.extend(f'{item["numeral"]} · {item["texto"]}' for item in parte[seccion])
    return "\n".join(lineas)
