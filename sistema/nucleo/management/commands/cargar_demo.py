import os

from django.core.management import call_command
from django.core.management.base import BaseCommand

from nucleo import demo_calendario
from nucleo.demo import CONTRASENA_DEMO, cargar_demo
from nucleo.models import Ejercicio, Estado, Municipio


class Command(BaseCommand):
    help = ("Carga usuarios de ejemplo por unidad, solicitudes de demostración de Capturando Carbono 2026 en "
            "distintos estados y solicitudes aprobadas de PS, RHF y PSAHEM, y de MFS y Guardabosques. Idempotente (no duplica).")

    def handle(self, *args, **opciones):
        from nucleo import escenario

        modo = os.environ.get("DEMO_ESCENARIO", "completo").strip().lower()
        if os.environ.get("PREPARAR_SITIO") == "1" and modo in ("por_programa", "programa"):
            if not Municipio.objects.exists() or not Estado.objects.exists():
                call_command("cargar_catalogos")
            if Ejercicio.objects.filter(
                programa__clave__in=escenario.PROGRAMAS, reglas_cargadas__isnull=True
            ).exists():
                call_command("cargar_reglas")
            escenario.preparar()
            self.stdout.write(self.style.SUCCESS(
                "Base lista para probar por programa (sin solicitudes precargadas de 2026). "
                "Cargue un programa con: python manage.py escenario_prueba cargar --programa CLAVE. "
                f"Contraseña de prueba de los usuarios: {CONTRASENA_DEMO}"
            ))
            return

        if escenario.cargado():   # no se mezclan: el escenario corto sustituye a la demostración completa (W-63)
            self.stdout.write("La base tiene el escenario corto de prueba: no se carga la demostración completa.")
            return
        if not Municipio.objects.exists() or not Estado.objects.exists():
            call_command("cargar_catalogos")
        # Las reglas de los seis programas deben estar cargadas.
        if Ejercicio.objects.filter(programa__clave__in=["CC", "MFS", "PS", "RHF", "PSA", "PEG"], reglas_cargadas__isnull=True).exists():
            call_command("cargar_reglas")
        from nucleo.extensiones import DEMOS

        # Una sola fecha de corte para toda la carga: por omisión el día de hoy (D-32; ver nucleo/demo_calendario.py).
        with demo_calendario.carga() as corte:
            n = cargar_demo()
            for demo in DEMOS:
                n += demo()
        self.stdout.write(self.style.SUCCESS(
            f"Demostración lista: {n} solicitudes nuevas (fecha de corte {corte:%d/%m/%Y}). "
            f"Contraseña de prueba de los usuarios: {CONTRASENA_DEMO}"))
