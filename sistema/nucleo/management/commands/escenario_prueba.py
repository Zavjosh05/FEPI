from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from nucleo import escenario
from nucleo.demo import CONTRASENA_DEMO


class Command(BaseCommand):
    help = ("Escenario corto para probar el Comité y lo que sigue: «cargar» en una base limpia, «avanzar --hasta ETAPA» para "
            "llevar las demás solicitudes a la etapa de la que se tramita a mano y «estado» para ver dónde va cada una.")

    def add_arguments(self, parser):
        parser.add_argument("accion", choices=["cargar", "avanzar", "estado"])
        parser.add_argument("--hasta", choices=escenario.ETAPAS, help="Etapa a la que se avanza.")
        parser.add_argument("--programa", nargs="+", choices=escenario.PROGRAMAS, default=list(escenario.PROGRAMAS),
                            help="Programas que avanzan (por omisión, los seis).")

    def handle(self, *args, accion, hasta, programa, **opciones):
        try:
            if accion == "cargar":
                n = escenario.cargar()
                self.stdout.write(self.style.SUCCESS(
                    f"Escenario corto listo: {n} solicitudes. Contraseña de prueba de los usuarios: {CONTRASENA_DEMO}"
                    if n else "El escenario corto ya estaba cargado."))
                return
            if accion == "avanzar":
                if not hasta:
                    raise CommandError("Indique la etapa: --hasta " + "|".join(escenario.ETAPAS))
                hechas, detenidas = escenario.avanzar(hasta, programa)
                for texto in hechas or ["Nada por avanzar: las solicitudes ya están en esa etapa."]:
                    self.stdout.write(f"  {texto}")
                if detenidas:
                    self.stdout.write("\nEstas no avanzan:")
                    for folio, _, persona, perfil, estado in detenidas:
                        self.stdout.write(f"  {folio} · {persona} ({perfil}) · {estado}")
                return
            for folio, _, persona, perfil, estado in escenario.resumen():
                self.stdout.write(f"  {folio} · {persona} ({perfil}) · {estado}")
        except ValidationError as e:
            raise CommandError("; ".join(e.messages)) from e
