from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.urls import reverse

from nucleo import ps_por_folio as srv


class Command(BaseCommand):
    help = (
        "Script específico de PS para mover un solo folio por sus etapas (visita, vale y planta, primera ministración, "
        "aviso de término, verificación, segunda ministración y cierre) sin tocar los demás expedientes. Acciones: "
        "«listar», «estado --folio FOLIO» y «mover --folio FOLIO --hasta ETAPA»."
    )

    def add_arguments(self, parser):
        parser.add_argument("accion", choices=["listar", "estado", "mover"])
        parser.add_argument("--folio", default=None, help="Folio del expediente de PS.")
        parser.add_argument("--hasta", choices=srv.DESTINOS, default=None, help="Etapa a la que se lleva el folio.")

    def handle(self, *args, accion, folio, hasta, **opciones):
        try:
            if accion == "listar":
                self._imprimir_lista(srv.listar_ps())
                return
            if accion == "estado":
                self._imprimir_resultado(srv.estado_registro(folio), mostrar_pasos=False)
                return
            if not hasta:
                raise CommandError(f"Indica --hasta: {', '.join(srv.DESTINOS)}.")
            self._imprimir_resultado(srv.mover_registro(folio, hasta), mostrar_pasos=True)
        except ValidationError as e:
            raise CommandError("; ".join(e.messages)) from e

    def _imprimir_lista(self, registros):
        if not registros:
            self.stdout.write(self.style.WARNING(
                "No hay expedientes de PS en la base. Cargue primero con PS/01_cargar.bat (o registre uno en pantalla)."))
            return
        self.stdout.write("Expedientes de PS disponibles:")
        for r in registros:
            pagadas = ",".join(str(n) for n in r["pagadas"]) or "ninguna"
            self.stdout.write(
                f"  {r['folio']} · {r['estado']} · firma: {r['firma']} · vale: {r['vale']} · pagos: [{pagadas}]")

    def _imprimir_resultado(self, res, mostrar_pasos=True):
        exp, r = res.expediente, res.resumen
        if mostrar_pasos:
            self.stdout.write(self.style.SUCCESS(f"=== Movimiento aplicado a {exp.folio} ==="))
            for linea in res.pasos or ["  Sin cambios: el folio ya había alcanzado esa etapa."]:
                self.stdout.write(linea)
            self.stdout.write("")
        self.stdout.write(f"Folio:        {exp.folio}  (estado: {r['estado']})")
        if r["modalidad"]:
            self.stdout.write(f"Modalidad:    {r['modalidad']}")
        self.stdout.write(f"Firma:        {r['firma']}")
        self.stdout.write(f"Vale:         {r['vale']}")
        if r["sin_recurso"]:
            self.stdout.write("Ministraciones: sin recurso monetario (apoyo solo en planta)")
        for m in r["ministraciones"]:
            self.stdout.write(f"Ministración {m['numero']}: ${m['importe']:,.2f} · {'pagada' if m['pagada'] else 'pendiente'}")
        if r["ministraciones"]:
            self.stdout.write(f"Pagado:       ${r['total_pagado']:,.2f} de ${r['total_aprobado']:,.2f}")
        self.stdout.write(f"Aviso:        {r['aviso']}")
        self.stdout.write(f"Verificación: {r['verificacion']}")
        self.stdout.write("Expediente digital: " + reverse("nucleo:expediente_digital", args=[exp.folio]))
