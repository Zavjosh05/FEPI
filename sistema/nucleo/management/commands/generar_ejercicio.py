from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from nucleo.ejercicios import generar_ejercicio
from nucleo.models import Programa


class Command(BaseCommand):
    help = ("Genera el ejercicio de un año futuro de un programa copiando las reglas del año anterior, con las fechas "
            "recorridas (por ejemplo: generar_ejercicio CC 2027). Con «todos» genera el año para los seis programas. "
            "Queda en preparación (no aparece en el registro de solicitudes) salvo con --vigente.")

    def add_arguments(self, parser):
        parser.add_argument("programa", help="Clave del programa (CC, MFS, PS, RHF, PSA, PEG) o «todos».")
        parser.add_argument("anio", type=int, help="Año del ejercicio nuevo.")
        parser.add_argument("--desde", type=int, help="Año del que se copian las reglas (por omisión, el más reciente anterior).")
        parser.add_argument("--vigente", action="store_true", help="Lo deja vigente: aparece en el registro de solicitudes.")

    def handle(self, *args, **o):
        claves = list(Programa.objects.values_list("clave", flat=True)) if o["programa"] == "todos" else [o["programa"]]
        errores = []
        for clave in claves:
            try:
                ej = generar_ejercicio(clave, o["anio"], desde=o.get("desde"), vigente=o["vigente"])
            except (ValidationError, Programa.DoesNotExist) as e:
                errores.append(f"{clave}: {' '.join(getattr(e, 'messages', [str(e)]))}")
                continue
            self.stdout.write(self.style.SUCCESS(
                f"{ej}: del {ej.fecha_inicio:%d/%m/%Y} al {ej.fecha_fin:%d/%m/%Y}, desde {ej.generado_de} "
                f"({ej.requisitos.count()} requisitos, {ej.plazos.count()} plazos); "
                f"{'vigente' if ej.vigente else 'en preparación'}."))
        for error in errores:
            self.stdout.write(self.style.WARNING(error))
        if errores and len(errores) == len(claves):
            raise CommandError("No se generó ningún ejercicio.")
