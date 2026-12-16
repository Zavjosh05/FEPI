from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.urls import reverse
from django.utils import timezone

from nucleo import peg_ministraciones as srv


class Command(BaseCommand):
    help = (
        "Script específico de PEG para mover un solo registro entre sus cuatro ministraciones (1, 2, 3, 4) y el cierre "
        "del ejercicio, mostrando el llenado de los 12 reportes mensuales, acuses y pagos. Acciones: "
        "«listar», «estado --folio FOLIO» y «mover --hasta 1|2|3|4|cierre --folio FOLIO "
        "[--modo verificado|enviado|solicitud|reportes]». --folio acepta varios folios o «todos»."
    )

    def add_arguments(self, parser):
        parser.add_argument("accion", choices=["listar", "estado", "mover"])
        parser.add_argument("--folio", nargs="+", default=None,
                            help="Uno o varios folios de PEG, o «todos» (todos los de PEG del ejercicio).")
        parser.add_argument("--hasta", choices=srv.DESTINOS, default=None,
                            help="Ministración destino (1, 2, 3, 4) o «cierre».")
        parser.add_argument("--modo", choices=srv.MODOS, default="verificado",
                            help="Punto de parada dentro de la ministración destino (por omisión: verificado).")

    def handle(self, *args, accion, folio, hasta, modo, **opciones):
        try:
            if accion == "listar":
                self._imprimir_lista(srv.listar_peg())
                return
            folios = srv.folios_de(folio)
            if accion == "estado":
                for i, f in enumerate(folios):
                    if i:
                        self.stdout.write("")
                    self._imprimir_resultado(srv.estado_registro(folio=f), mostrar_pasos=False)
                return
            if not hasta:
                raise CommandError("Indica --hasta 1, 2, 3, 4 o cierre.")
            if len(folios) == 1:
                res = srv.mover_registro(folio=folios[0], hasta=hasta, modo=modo)
                self._imprimir_resultado(res, mostrar_pasos=True)
                return
            self._imprimir_grupo(srv.mover_grupo(folios, hasta, modo), hasta, modo)
        except ValidationError as e:
            raise CommandError("; ".join(e.messages)) from e

    def _imprimir_lista(self, registros):
        if not registros:
            self.stdout.write(self.style.WARNING(
                "No hay expedientes de PEG en la base. Cargue primero con PEG/01_cargar.bat (o registre uno en pantalla)."
            ))
            return
        self.stdout.write("Expedientes de PEG disponibles:")
        for r in registros:
            mins = ",".join(str(m) for m in r["ministraciones_pagadas"]) or "ninguna"
            self.stdout.write(
                f"  {r['folio']} · {r['estado']} · "
                f"firma: {r['fecha_firma']} · reportes: {r['reportes']}/{r['meses']} · pagos: [{mins}]"
            )

    def _imprimir_resultado(self, res, mostrar_pasos=True):
        exp = res.expediente
        contrato = getattr(exp, "contrato", None)
        firma_txt = (
            timezone.localtime(contrato.firmado_en).strftime("%d/%m/%Y")
            if contrato and contrato.firmado else "Sin firma"
        )
        if mostrar_pasos:
            self.stdout.write(self.style.SUCCESS(f"=== Movimiento aplicado a {exp.folio} ==="))
            for linea in res.pasos or ["  Sin cambios: el registro ya había alcanzado ese punto."]:
                self.stdout.write(linea)
            self.stdout.write("")

        self.stdout.write(f"Folio:        {exp.folio}  (estado: {exp.estado.nombre})")
        self.stdout.write(f"Firma del contrato: {firma_txt}")
        self.stdout.write(f"Pagado:       ${res.total_pagado:,.2f} de ${res.total_aprobado:,.2f}")
        self.stdout.write("Expediente digital: " + reverse("nucleo:expediente_digital", args=[exp.folio]))
        self.stdout.write("Descargar ZIP: " + reverse("nucleo:expediente_digital_zip", args=[exp.folio]))
        if not res.filas:
            self.stdout.write(self.style.WARNING("  Sin calendario de reportes todavía (contrato sin firmar)."))
            return
        enc = f"{'Min':<4} {'Periodo':<16} {'Reporte / Acuse':<30} {'Eval. / CASPEG':<20} {'Pago enviado':<22} {'Recepción':<22} {'Importe':>10}"
        self.stdout.write(enc)
        self.stdout.write("-" * len(enc))
        for f in res.filas:
            rep = f["reporte"]
            rep_txt = (f"Sí ({f['acuse_reporte'].folio})" if (rep and f["acuse_reporte"]) else ("Sí" if rep else "Pendiente"))[:29]
            if f["validado_caspeg"]:
                ev_txt = "Validado CASPEG"
            elif f["evaluacion"]:
                ev_txt = f["evaluacion"].get_resultado_display()
            else:
                ev_txt = f["etiqueta_reporte"][:19]
            if f["filas_pago"]:
                pago = f["pago"]
                sol = f["solicitud_pago"]
                if pago:
                    pago_txt = f"Pagado ({pago.referencia})"[:21]
                elif sol:
                    pago_txt = f"Sol. {sol.get_estado_display()}"[:21]
                else:
                    pago_txt = "Sin solicitar"
                rec_txt = f["recepcion_etiqueta"][:21]
                imp_txt = f"${f['importe']:,.2f}"
            else:
                pago_txt = "〃"
                rec_txt = "〃"
                imp_txt = ""
            self.stdout.write(
                f"M{f['numero']:<3} {f['etiqueta']:<16} {rep_txt:<30} {ev_txt:<20} {pago_txt:<22} {rec_txt:<22} {imp_txt:>10}"
            )

    def _imprimir_grupo(self, resultados, hasta, modo):
        movidos = sum(1 for _, res, _ in resultados if res is not None)
        destino = "el cierre" if hasta == "cierre" else f"la ministración {hasta} ({modo})"
        self.stdout.write(self.style.SUCCESS(f"=== {movidos} de {len(resultados)} folio(s) de PEG hacia {destino} ==="))
        for folio, res, motivo in resultados:
            self.stdout.write("")
            if res is None:
                self.stdout.write(self.style.WARNING(f"{folio}: no avanzó. {motivo}"))
                continue
            exp = res.expediente
            self.stdout.write(
                f"{folio} · {exp.estado.nombre} · reportes: {exp.comprobaciones.filter(tipo='reporte_mensual').count()} · "
                f"pagado ${res.total_pagado:,.2f} de ${res.total_aprobado:,.2f}")
            for linea in res.pasos or ["Sin cambios: ya había alcanzado ese punto."]:
                self.stdout.write(f"  {linea}")
        if movidos < len(resultados):
            self.stdout.write("")
            self.stdout.write(self.style.WARNING(
                f"{len(resultados) - movidos} folio(s) no avanzaron; el motivo de cada uno está arriba."))
