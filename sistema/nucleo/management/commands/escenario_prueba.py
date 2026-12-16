from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from nucleo import escenario
from nucleo.demo import CONTRASENA_DEMO


class Command(BaseCommand):
    help = ("Escenario corto para probar el Comité y lo que sigue: «preparar» deja usuarios y catálogos sin solicitudes, "
            "«cargar --programa CLAVE» inyecta las solicitudes de un programa, «avanzar --hasta ETAPA --programa CLAVE» "
            "las lleva a esa etapa, «estado [--programa CLAVE]» muestra dónde va cada una y «plazos» mantiene vigentes las "
            "fechas límite del ejercicio, las convocatorias de demostración y todos los plazos de etapa. «cargar --inicio» registra los cinco casos de cada programa recién recibidos "
            "en la ventanilla, para subirlos juntos desde el registro (visita, validada, dictaminada y las demás etapas). «agregar --programa CLAVE [--cuantas N] [--destino D]» registra "
            "solicitudes adicionales en cualquier momento.")

    def add_arguments(self, parser):
        parser.add_argument("accion", choices=["preparar", "cargar", "agregar", "avanzar", "estado", "plazos", "programas"])
        parser.add_argument("--hasta", choices=escenario.ETAPAS_ACEPTADAS, help="Etapa o hito granular al que se avanza.")
        parser.add_argument("--programa", nargs="+", type=str.upper, choices=escenario.PROGRAMAS, default=None,
                            help="Programas sobre los que actúa (p. ej. --programa CC).")
        parser.add_argument("--inicio", action="store_true",
                            help="Al cargar, los cinco casos de cada programa desde el registro (nucleo/casos_inicio).")
        parser.add_argument("--extra", type=int, default=0,
                            help="Al cargar un programa, cuántas solicitudes adicionales factibles se registran además.")
        parser.add_argument("--cuantas", type=int, default=2, help="Cuántas solicitudes registra «agregar».")
        parser.add_argument("--destino", choices=escenario.DESTINOS_EXTRA, default=escenario.FACTIBLE,
                            help="Hasta dónde llegan las que registra «agregar» (por omisión, factible).")

    def handle(self, *args, accion, hasta, programa, extra, cuantas, destino, inicio=False, **opciones):
        try:
            if accion == "preparar":
                escenario.preparar()
                self.stdout.write(self.style.SUCCESS(
                    f"Base lista para probar por programa (0 solicitudes de 2026). "
                    f"Contraseña de prueba de los usuarios: {CONTRASENA_DEMO}"
                ))
                return
            if accion == "programas":       # los que ya tienen escenario, para los scripts que corren uno por programa
                self.stdout.write(" ".join(c for c in escenario.PROGRAMAS if escenario.cargado(c)))
                return
            if accion == "plazos":
                for texto in escenario.abrir_plazos() or ["Las fechas límite de prueba ya estaban abiertas."]:
                    self.stdout.write(f"  {texto}")
                return
            if accion == "cargar" and inicio:
                folios = escenario.cargar_inicio(programa)
                for texto in folios or ["Los casos desde el registro ya estaban cargados."]:
                    self.stdout.write(f"  Nueva: {texto}" if folios else f"  {texto}")
                if folios:
                    self.stdout.write(self.style.SUCCESS(
                        f"{len(folios)} casos registrados. Contraseña de prueba de los usuarios: {CONTRASENA_DEMO}"))
                return
            if accion == "cargar":
                elegidos = programa or list(escenario.PROGRAMAS)
                nuevos = [c for c in elegidos if not escenario.cargado(c)]
                n = escenario.cargar(elegidos)
                etiqueta = ", ".join(elegidos)
                self.stdout.write(self.style.SUCCESS(
                    f"Escenario listo ({etiqueta}): {n} solicitudes. Contraseña de prueba de los usuarios: {CONTRASENA_DEMO}"
                    if n else f"El escenario de {etiqueta} ya estaba cargado."))
                for clave in nuevos if extra else []:
                    self._agregados(*escenario.agregar(clave, extra))
                return
            if accion == "agregar":
                if not programa or len(programa) != 1:
                    raise CommandError("Indique un programa: --programa CC")
                self._agregados(*escenario.agregar(programa[0], cuantas, destino))
                return
            if accion == "avanzar":
                if not hasta:
                    raise CommandError("Indique la etapa: --hasta " + "|".join(escenario.ETAPAS_ACEPTADAS))
                hechas, detenidas, problemas = escenario.avanzar(hasta, programa)
                for texto in hechas or ["Nada por avanzar: las solicitudes ya están en esa etapa."]:
                    self.stdout.write(f"  {texto}")
                if problemas:
                    self.stdout.write(self.style.WARNING(
                        "\nNo avanzaron (las reglas no lo permiten o falta algo hecho a mano; las demás sí siguieron):"))
                    for texto in problemas:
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

    def _agregados(self, folios, problemas):
        for texto in folios:
            self.stdout.write(f"  Nueva: {texto}")
        for texto in problemas:
            self.stdout.write(self.style.WARNING(f"  No se registró: {texto}"))
