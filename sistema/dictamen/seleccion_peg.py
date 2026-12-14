"""Selección de una persona por núcleo agrario (ROP PEG 8.1.2 k, 10.1 XXI y 10.2)."""
import re

from django.core.exceptions import ValidationError

from nucleo.models import Ejercicio, Expediente
from recepcion.continuidad import clave_nucleo
from recepcion.formularios_dinamicos import normalizar_texto

from .tecnico import ESTADOS_CON_APOYO


def _clave(texto):
    return re.sub("[^A-Z0-9]", "", normalizar_texto(texto or ""))


class Nucleos:
    """Identidad cotejada con el RAN. Sin clave se previenen coincidencias de RFC o nombre y municipio.

    Dos homónimos se distinguen por sus claves del RAN. Un error en un RFC no invalida la coincidencia de claves.
    """

    def __init__(self):
        self.claves = set()
        self.fiscales = set()
        self.nombres = {}

    def reservar(self, exp):
        clave = clave_nucleo(exp.datos_solicitud)
        rfc = _clave(exp.solicitante.rfc)
        if rfc in {"XAXX010101000", "XEXX010101000"}:
            rfc = ""
        nombre = (exp.predio.municipio_id, _clave(exp.solicitante.nombre))
        if clave and clave in self.claves or rfc and rfc in self.fiscales:
            return False
        if nombre in self.nombres and (not clave or not self.nombres[nombre]):
            return False
        if clave:
            self.claves.add(clave)
        if rfc:
            self.fiscales.add(rfc)
        self.nombres[nombre] = clave
        return True


def ocupados(ejercicio, salen=(), *, bloquear=False):
    if ejercicio.programa.clave != "PEG":
        return None
    if bloquear:
        # La misma fila serializa registros, actas y reasignaciones incluso entre sesiones distintas.
        Ejercicio.objects.select_for_update(no_key=True).get(pk=ejercicio.pk)
    estados = (ESTADOS_CON_APOYO - {"recurso_liberado"}) | {
        "sin_firma_en_plazo", "suspendida", "omisiones_por_subsanar", "caso_fortuito", "sustitucion",
    }
    titulares = (Expediente.objects.filter(ejercicio=ejercicio, estado__clave__in=estados)
                 .exclude(pk__in=[e.pk for e in salen]).select_related("solicitante", "predio"))
    nucleos = Nucleos()
    for exp in titulares:
        nucleos.reservar(exp)
    return nucleos


def exigir_cupo(ejercicio, entran, salen=()):
    """Dentro de la transacción del acta o acuerdo. Solo se libera la baja de esta misma operación."""
    nucleos = ocupados(ejercicio, salen, bloquear=True)
    if nucleos is not None:
        for exp in entran:
            if not nucleos.reservar(exp):
                raise ValidationError(
                    f"{exp.folio}: ya hay una persona seleccionada para el núcleo agrario (ROP PEG 8.1.2 k). "
                    "Revise la clave del RAN si se trata de dos núcleos distintos."
                )


def candidatos_de_espera(ejercicio, lista, salen=()):
    """Conservar el orden de quienes sí pueden incorporarse, sin alterar la lista que aprobó el CASPEG."""
    nucleos = ocupados(ejercicio, salen)
    if nucleos is None:
        return lista
    return [fila for fila in lista if nucleos.reservar(fila["expediente"])]
