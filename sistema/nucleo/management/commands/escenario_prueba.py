from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from nucleo import escenario
from nucleo.demo import CONTRASENA_DEMO


class Command(BaseCommand):
    help = ("Escenario corto para probar el Comité y lo que sigue: «preparar» deja usuarios y catálogos sin solicitudes, "
            "«cargar --programa CLAVE» inyecta las solicitudes de un programa, «avanzar --hasta ETAPA --programa CLAVE» "
            "las lleva a esa etapa, «estado [--programa CLAVE]» muestra dónde va cada una y «plazos» abre hasta el 31 de "
            "diciembre las fechas límite de conclusión.")

    def add_arguments(self, parser):
        parser.add_argument("accion", choices=["preparar", "cargar", "avanzar", "estado", "plazos"])
        parser.add_argument("--hasta", choices=escenario.ETAPAS, help="Etapa a la que se avanza.")
        parser.add_argument("--programa", nargs="+", choices=escenario.PROGRAMAS, default=None,
                            help="Programas sobre los que actúa (p. ej. --programa CC).")

    def handle(self, *args, accion, hasta, programa, **opciones):
        try:
            if accion == "preparar":
                escenario.preparar()
                self.stdout.write(self.style.SUCCESS(
                    f"Base lista para probar por programa (0 solicitudes de 2026). "
                    f"Contraseña de prueba de los usuarios: {CONTRASENA_DEMO}"
                ))
                return
            if accion == "plazos":
                for texto in escenario.abrir_plazos() or ["Las fechas límite de prueba ya estaban abiertas."]:
                    self.stdout.write(f"  {texto}")
                return
            if accion == "cargar":
                elegidos = programa or list(escenario.PROGRAMAS)
                n = escenario.cargar(elegidos)
                etiqueta = ", ".join(elegidos)
                self.stdout.write(self.style.SUCCESS(
                    f"Escenario listo ({etiqueta}): {n} solicitudes. Contraseña de prueba de los usuarios: {CONTRASENA_DEMO}"
                    if n else f"El escenario de {etiqueta} ya estaba cargado."))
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
            filas = escenario.resumen(programa)
            if not filas:
                sufijo = f" para {', '.join(programa)}" if programa else ""
                ej = programa[0] if programa else "CC"
                self.stdout.write(
                    f"No hay solicitudes del escenario cargadas{sufijo}. "
                    f"Inyecte un programa con: python manage.py escenario_prueba cargar --programa {ej}"
                )
                return
            for folio, _, persona, perfil, estado in filas:
                self.stdout.write(f"  {folio} · {persona} ({perfil}) · {estado}")
        except ValidationError as e:
            raise CommandError("; ".join(e.messages)) from e
