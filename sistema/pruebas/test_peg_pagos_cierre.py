"""W-69, parte 3 (PEG), etapas 07 y 08 · Pagos 1 a 4 con obligaciones pendientes, cierre anual y continuidad de la cuenta
del portal, fuera del modo piloto y con el reloj del sistema controlado.

El ciclo de cada periodo (entrega, revisión de la Delegación, evaluación de la Dirección de Protección Forestal y validación
del CASPEG) se prepara con los servicios: lo recorren las etapas 05 y 06. Aquí se comprueba lo que depende de él:

- HU-5.1: la ministración N no se envía mientras un periodo que cubre esté sin evaluar, sin enviar al CASPEG o sin validar;
  el mensaje dice qué periodo falta y quién lo resuelve. Al cumplirlo se repite y se envía. Montos de ``reglas/PEG.json``.
- HU-5.1: solo el área responsable del PEG (Dirección de Protección Forestal) envía la solicitud.
- HU-6.3: el expediente no se cierra con una ministración sin pagar (ni solicitada ni en trámite) y se cierra con las cuatro
  pagadas y los siete periodos validados; los resultados finales concilian lo pagado con lo aprobado.
- HU-4.1: la contraseña elegida en el primer acceso sigue sirviendo tras cada pago y tras el cierre, y el código del acuse ya
  usado sigue rechazado.
"""
import json
from datetime import date, datetime, time, timedelta
from decimal import Decimal

import pytest
from django.conf import settings as django_settings
from django.contrib.auth import authenticate
from django.contrib.messages import get_messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from dictamen import seguimiento, sesiones
from dictamen.models import TipoSesion
from ejecucion import comprobaciones, reportes
from nucleo import montos, reloj
from nucleo.demo import pdf_prueba
from pagos import pagos, solicitudes
from pagos.models import EstadoSolicitud
from portal import cuentas
from seguimiento import cierre

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m2 import documento_sesion, fecha_sesion
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m3 import delegado_de
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m4 import CONTRASENA_PORTAL, _codigos
from .fixtures_m5 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db
FIRMA = "2026-01-16 10:00"       # firma del Contrato de Adhesión en enero para cubrir los 12 meses del ejercicio (4×3)
# Ministración → periodos que cubre (supuesto R-18 / D-170 de datos/ejecucion.json: 3 meses por ministración)
MINISTRACIONES = {
    1: ["2026-01", "2026-02", "2026-03"],
    2: ["2026-04", "2026-05", "2026-06"],
    3: ["2026-07", "2026-08", "2026-09"],
    4: ["2026-10", "2026-11", "2026-12"],
}


@pytest.fixture
def guardabosque(contratadas, usuarios, pdf, settings, request, peg):
    """Guardabosque con el contrato firmado el 16-jun, el comprobante de su cuenta y su cuenta del portal activa."""
    settings.PILOTO_SIN_FECHAS = False
    firma = getattr(request, "param", FIRMA)
    if date.fromisoformat(firma[:10]) < date(2026, 3, 1):
        # Ejercicio sintético anual. La convocatoria real de 2026 se abre en marzo.
        from convocatorias.models import Convocatoria
        peg.fecha_inicio = date(2026, 1, 1)
        peg.save(update_fields=["fecha_inicio"])
        Convocatoria.objects.filter(ejercicio=peg).update(apertura_recepcion=peg.fecha_inicio)
    with reloj.en(firma):
        _, (exp,) = contratadas("PEG")
        solicitudes.adjuntar_comprobante(delegado_de(usuarios, exp), exp, pdf("cuenta.pdf"))
    with reloj.en(_momento(date.fromisoformat(firma[:10]) + timedelta(days=1), 9)):
        curp = exp.accesos_portal.get().cuenta.usuario.username
        codigo = _codigos(exp.acuses.get(tipo="alta_portal"))[0]
        cuentas.primer_acceso(curp, codigo, CONTRASENA_PORTAL)
    exp.refresh_from_db()
    exp.portal = {"curp": curp, "codigo": codigo}
    return exp


# ----------------------------------------------------------------------------- ayudantes
def _momento(dia, hora=10):
    return timezone.make_aware(datetime.combine(dia, time(hora, 0)))


def _periodo(exp, clave):
    return next(p for p in reportes.periodos(exp) if p["clave"] == clave)


def _despues_del_plazo(exp, clave):
    """Primer día después del plazo de entrega del periodo: ya se puede enviar su evaluación al CASPEG."""
    return reportes.fecha_limite_periodo(_periodo(exp, clave)) + timedelta(days=1)


def _ciclo(usuarios, exp, clave, hasta="validado"):
    """Etapas 05 y 06 por servicios: entrega en la Delegación y revisión, evaluación «cumple» y envío al CASPEG, y validación
    con el acuerdo de su sesión de seguimiento. ``hasta``: «revisado», «enviado» o «validado»."""
    fin = date.fromisoformat(_periodo(exp, clave)["fin"])
    deleg, dpf = delegado_de(usuarios, exp), usuarios["dir_dpf"]
    with reloj.en(_momento(fin + timedelta(days=1))):
        doc = SimpleUploadedFile(f"reporte_{clave}.pdf", pdf_prueba(f"Reporte {clave}"), content_type="application/pdf")
        c = comprobaciones.registrar_envio(deleg, exp, "reporte_mensual", doc, periodo=clave)
        reportes.revisar(deleg, c, "revisado")
    if hasta == "revisado":
        return
    dia = _despues_del_plazo(exp, clave)
    with reloj.en(_momento(dia)):
        reportes.evaluar_periodo(dpf, exp, clave, "cumple")
        reportes.enviar_evaluacion(dpf, exp.ejercicio, clave, expedientes=[exp])
    if hasta == "enviado":
        return
    with reloj.en(_momento(dia, 12)):
        _validar(usuarios, exp, clave)


def _validar(usuarios, exp, clave):
    st = usuarios["comite"]
    s = sesiones.crear_sesion(st, exp.ejercicio, TipoSesion.SEGUIMIENTO, fecha_sesion(8), "Sala", "Quórum\nValidación")
    sesiones.agregar_documento(st, s, documento_sesion(), "Reportes")
    sesiones.enviar_convocatoria(st, s)
    return seguimiento.registrar_acuerdo(st, s, "validacion_reportes", f"Se valida la evaluación de {clave}", [exp],
                                         periodo=clave)


def _evaluacion(exp, n):
    return {s["clave"]: s for s in solicitudes.soportes(exp, n)}["evaluacion_reportes"]


def _pagar(usuarios, exp, n, dia):
    """La Dirección de Protección Forestal envía la solicitud; Administración y Finanzas la acepta y registra el depósito."""
    with reloj.en(_momento(dia, 9)):
        sol = solicitudes.enviar_solicitud(usuarios["dir_dpf"], exp, n)
        pagos.revisar_solicitud(usuarios["finanzas"], sol, "aceptada")
        pagos.registrar_pago(usuarios["finanzas"], sol, f"DEP-PEG-{n:04d}", dia)
    exp.refresh_from_db()
    return sol


def _sigue_la_cuenta(exp, client):
    """La contraseña del primer acceso sigue entrando y el código del acuse ya usado sigue rechazado."""
    curp, codigo = exp.portal["curp"], exp.portal["codigo"]
    assert authenticate(username=curp, password=CONTRASENA_PORTAL) is not None
    with pytest.raises(ValidationError, match="ya se usó"):
        cuentas.primer_acceso(curp, codigo, "Otra-Clave-Distinta-2027")
    assert authenticate(username=curp, password="Otra-Clave-Distinta-2027") is None
    client.logout()
    r = client.post(reverse("portal:entrar"), {"curp": curp, "contrasena": CONTRASENA_PORTAL})
    assert r.status_code == 302 and r.url == reverse("portal:inicio")
    assert client.get(reverse("portal:expediente", args=[exp.folio])).status_code == 200
    client.logout()


def _mensajes(respuesta):
    return " ".join(str(m) for m in get_messages(respuesta.wsgi_request))


# ----------------------------------------------------------------------------- montos (reglas/PEG.json)
def test_hu_5_1_peg_montos_de_las_cuatro_ministraciones_salen_de_las_reglas(guardabosque):
    with open(django_settings.BASE_DIR / "reglas" / "PEG.json", encoding="utf-8") as f:
        reglas = json.load(f)
    total = Decimal(str(reglas["montos"][0]["monto"]))                 # 7.2.1: $25,550.00 por Guardabosque al año
    porcentajes = [Decimal(str(m["porcentaje"])) for m in reglas["ministraciones"]]
    assert total == Decimal("25550") and porcentajes == [Decimal("25")] * 4 and all(m["supuesto"] for m in reglas["ministraciones"])
    monto = montos.monto_aprobado(guardabosque)
    assert [(m.numero, m.porcentaje, m.importe) for m in monto.ministraciones] == [
        (n, p, (total * p / 100).quantize(Decimal("0.01"))) for n, p in enumerate(porcentajes, 1)]
    assert sum(m.importe for m in monto.ministraciones) == total == monto.total
    assert [p["clave"] for n in MINISTRACIONES for p in reportes.periodos_de_ministracion(guardabosque, n)] == [
        c for cs in MINISTRACIONES.values() for c in cs]


# ----------------------------------------------------------------------------- etapa 07: bloqueo y repetición
def test_hu_5_1_peg_la_ministracion_se_bloquea_con_un_periodo_pendiente_y_se_envia_al_cumplirlo(guardabosque, usuarios, client):
    exp, dpf = guardabosque, usuarios["dir_dpf"]
    client.force_login(dpf)
    url = reverse("pagos:solicitud_enviar", args=[exp.folio, 1])

    # Enero y febrero validados; marzo entregado y revisado por la Delegación, sin evaluar: bloquea M1.
    _ciclo(usuarios, exp, "2026-01")
    _ciclo(usuarios, exp, "2026-02")
    _ciclo(usuarios, exp, "2026-03", hasta="revisado")
    with reloj.en("2026-04-06 10:00"):
        ev = _evaluacion(exp, 1)
        assert not ev["cumple"] and "Marzo 2026: falta la evaluación" in ev["detalle"]
        assert "Dirección de Protección Forestal y el CASPEG" in ev["responsable"]
        r = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=pagos")
        assert 'data-prueba="pendientes-m1"' in r.content.decode() and 'data-prueba="form-envio-m1"' not in r.content.decode()
        r = client.post(url, {"observaciones": ""})
        assert "No se puede enviar la solicitud: falta Evaluación de los reportes" in _mensajes(r)
        assert "Marzo 2026" in _mensajes(r)
    exp.refresh_from_db()
    assert exp.estado.clave == "contratada" and not exp.solicitudes_pago.filter(estado=EstadoSolicitud.ENVIADA).exists()
    assert not exp.acuses.filter(tipo="solicitud_pago").exists()

    # Evaluada y enviada al CASPEG, sin su acuerdo: sigue bloqueada y dice que falta la validación.
    dia1 = _despues_del_plazo(exp, "2026-03")
    with reloj.en(_momento(dia1)):
        reportes.evaluar_periodo(dpf, exp, "2026-03", "cumple")
        reportes.enviar_evaluacion(dpf, exp.ejercicio, "2026-03", expedientes=[exp])
        with pytest.raises(ValidationError, match="falta su validación con un acuerdo de seguimiento"):
            solicitudes.enviar_solicitud(dpf, exp, 1)

    # El CASPEG valida: se repite el envío y pasa, con el importe de la regla.
    with reloj.en(_momento(dia1, 12)):
        _validar(usuarios, exp, "2026-03")
        r = client.post(url, {"observaciones": ""})
        assert "enviada a Administración y Finanzas" in _mensajes(r)
    sol = exp.solicitudes_pago.get(ministracion=1)
    assert not sol.periodo
    assert sol.estado == EstadoSolicitud.ENVIADA and sol.importe == Decimal("6387.50") and sol.envios == 1
    exp.refresh_from_db()
    assert exp.estado.clave == "ministracion_solicitada"

    # La ministración 2 no se solicita antes de pagar la 1.
    assert solicitudes.puede_solicitar(exp, 2) == (False, "Primero debe pagarse la ministración 1.")
    with reloj.en(_momento(dia1, 13)):
        pagos.revisar_solicitud(usuarios["finanzas"], sol, "aceptada")
        pagos.registrar_pago(usuarios["finanzas"], sol, "DEP-PEG-0001", dia1)

    # Ministración 2: abril y mayo validados y junio solo enviado al CASPEG. El mensaje nombra junio, no abril/mayo.
    _ciclo(usuarios, exp, "2026-04")
    _ciclo(usuarios, exp, "2026-05")
    _ciclo(usuarios, exp, "2026-06", hasta="enviado")
    dia = _despues_del_plazo(exp, "2026-06")
    with reloj.en(_momento(dia, 11)):
        ev = _evaluacion(exp, 2)
        assert not ev["cumple"] and "Junio 2026" in ev["detalle"] and "Abril 2026" not in ev["detalle"]
        r = client.post(reverse("pagos:solicitud_enviar", args=[exp.folio, 2]), {})
        assert "Junio 2026" in _mensajes(r) and "falta su validación" in _mensajes(r)
    assert not exp.solicitudes_pago.filter(ministracion=2, estado=EstadoSolicitud.ENVIADA).exists()
    with reloj.en(_momento(dia, 12)):
        _validar(usuarios, exp, "2026-06")
    sol2 = _pagar(usuarios, exp, 2, dia + timedelta(days=1))
    assert not sol2.periodo
    assert "2026-04, 2026-05, 2026-06" in str(sol2.acuse_envio.contenido)
    assert "2026-04, 2026-05, 2026-06" in str(sol2.pago.acuse.contenido)
    assert (sol2.ministracion, sol2.importe) == (2, Decimal("6387.50"))
    assert exp.solicitudes_pago.get(ministracion=2).estado == EstadoSolicitud.PAGADA


def test_hu_5_1_peg_la_solicitud_lleva_los_tres_soportes_de_las_reglas(guardabosque, usuarios):
    """Contrato, comprobante de la cuenta y evaluación validada (datos/pagos.json, ROP PEG 7.2.1 y 10.1 fr. XII y XIII);
    sin oficio de la Delegación. Administración y Finanzas los vuelve a comprobar al aceptar."""
    exp = guardabosque
    for clave in MINISTRACIONES[1]:
        _ciclo(usuarios, exp, clave)
    dia = _despues_del_plazo(exp, MINISTRACIONES[1][-1]) + timedelta(days=1)
    with reloj.en(_momento(dia)):
        sol = solicitudes.enviar_solicitud(usuarios["dir_dpf"], exp, 1)
        assert [s["clave"] for s in sol.soportes] == ["contrato_firmado", "comprobante_cuenta", "evaluacion_reportes"]
        assert all(s["cumple"] for s in sol.soportes)
        pagos.revisar_solicitud(usuarios["finanzas"], sol, "aceptada")


def test_hu_5_1_peg_solo_la_direccion_de_proteccion_forestal_envia_la_solicitud(guardabosque, usuarios, client):
    exp = guardabosque
    for clave in MINISTRACIONES[1]:
        _ciclo(usuarios, exp, clave)
    dia = _despues_del_plazo(exp, MINISTRACIONES[1][-1]) + timedelta(days=1)
    url = reverse("pagos:solicitud_enviar", args=[exp.folio, 1])
    with reloj.en(_momento(dia)):
        for quien in (delegado_de(usuarios, exp).username, "finanzas", "dir_drff", "comite"):
            with pytest.raises(PermissionDenied):
                solicitudes.enviar_solicitud(usuarios[quien], exp, 1)
        client.force_login(delegado_de(usuarios, exp))
        pestana = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=pagos").content.decode()
        assert 'data-prueba="solicitud-m1"' in pestana and 'data-prueba="form-envio-m1"' not in pestana
        client.post(url, {})
        client.force_login(usuarios["finanzas"])
        client.post(url, {})
    assert not exp.solicitudes_pago.filter(estado=EstadoSolicitud.ENVIADA).exists()
    with reloj.en(_momento(dia, 11)):
        client.force_login(usuarios["dir_dpf"])
        assert 'data-prueba="form-envio-m1"' in client.get(
            reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=pagos").content.decode()
        client.post(url, {})
    assert exp.solicitudes_pago.get(ministracion=1).estado == EstadoSolicitud.ENVIADA


# ----------------------------------------------------------------------------- etapa 08: cierre y portal
@pytest.mark.parametrize("guardabosque", ["2026-01-16 10:00"], indirect=True)
def test_hu_6_3_peg_el_cierre_concilia_las_cuatro_ministraciones_con_los_periodos_validados(guardabosque, usuarios, client, settings):
    """Recorrido anual completo de PEG: 12 reportes, 12 acuses, 4 pagos enviados y 4 recepciones verificadas."""
    settings.PILOTO_SIN_FECHAS = False
    exp = guardabosque
    dpf, deleg = usuarios["dir_dpf"], delegado_de(usuarios, exp)
    usuario_portal = exp.accesos_portal.get().cuenta.usuario
    cerrar = reverse("seguimiento:cerrar_expediente", args=[exp.folio])

    grupos = MINISTRACIONES
    for n, periodos in grupos.items():
        for clave in periodos:
            _ciclo(usuarios, exp, clave)
        dia = _despues_del_plazo(exp, periodos[-1]) + timedelta(days=1)
        if n == 4:
            # Todavía no se puede cerrar mientras el último pago esté pendiente.
            with reloj.en(_momento(dia, 9)):
                sol = solicitudes.enviar_solicitud(dpf, exp, 4)
                exp.refresh_from_db()
                puede, motivo = cierre.puede_cerrar(exp)
                assert not puede and "concluido" in motivo and "Ministración solicitada" in motivo
                client.force_login(dpf)
                pestana = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=seguimiento").content.decode()
                assert 'data-prueba="cerrar-expediente"' not in pestana and motivo.split("(")[0] in pestana
                r = client.post(cerrar, {})
                assert "Se cierra cuando está concluido" in _mensajes(r)
                pagos.revisar_solicitud(usuarios["finanzas"], sol, "aceptada")
                exp.refresh_from_db()
                assert not cierre.puede_cerrar(exp)[0]
                pago = pagos.registrar_pago(usuarios["finanzas"], sol, "DEP-PEG-0004", dia)
                pagos.confirmar_recepcion_pago(usuario_portal, pago, fecha_recepcion=dia)
                pagos.verificar_recepcion_pago(deleg, pago, resultado="revisado")
            exp.refresh_from_db()
        else:
            sol = _pagar(usuarios, exp, n, dia)
            with reloj.en(_momento(dia, 14)):
                pagos.confirmar_recepcion_pago(usuario_portal, sol.pago, fecha_recepcion=dia)
                pagos.verificar_recepcion_pago(deleg, sol.pago, resultado="revisado")
            if n in (1, 3):
                with reloj.en(_momento(dia, 15)):
                    assert cierre.puede_cerrar(exp) == (False, f"Falta pagar la ministración {n + 1}.")
                    client.force_login(dpf)
                    r = client.post(cerrar, {})
                    assert f"Falta pagar la ministración {n + 1}." in _mensajes(r)
        if n in (1, 4):
            _sigue_la_cuenta(exp, client)
    exp.refresh_from_db()
    assert exp.estado.clave == "pagada"

    with reloj.en(_momento(dia + timedelta(days=1))):
        resumen = pagos.resumen_mensual_peg(exp)
        assert len(resumen) == 12
        assert [f["numero"] for f in resumen] == [n for n, meses in grupos.items() for _ in meses]
        assert len({f["pago"].pk for f in resumen}) == 4
        assert sum(f["importe"] for f in resumen) == Decimal("25550")
        client.force_login(dpf)
        html = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=pagos").content.decode()
        assert html.count('data-prueba="mes-peg-') == 12 and html.count('data-prueba="recepcion-estado-m') == 4
        assert all(f["reporte"] and f["acuse_reporte"] and f["enviado"] and f["recepcion_estado"] == "verificado" and f["acuse_recepcion"]
                   for f in resumen)
        fila = cierre.resultado_expediente(exp)
        assert fila["diferencias"] == [] and fila["puede_cerrar"]
        assert fila["pagado"] == fila["aprobado"] == fila["ajustado"] == Decimal("25550")
        assert "12 de 12 periodos de reportes cumplen" in fila["verificado"]["texto"]
        assert "4 pagos enviados · 4 recepciones verificadas" in fila["verificado"]["texto"]
        with pytest.raises(PermissionDenied):                                  # cierra el área responsable del PEG
            cierre.cerrar_expediente(usuarios["dir_drff"], exp)
        with pytest.raises(PermissionDenied):
            cierre.cerrar_expediente(delegado_de(usuarios, exp), exp)
        client.force_login(dpf)
        r = client.post(cerrar, {})
        assert "cerrado (acuse" in _mensajes(r)
    exp.refresh_from_db()
    assert exp.estado.clave == "ejercicio_cerrado" and exp.cierre.tipo == "con_resultados"
    assert exp.cierre.resumen["pagado"] == "25550.00"
    esperado = [(n, "pagada", Decimal("6387.50")) for n in range(1, 5)]
    assert [(s.ministracion, s.estado, s.pago.importe) for s in exp.solicitudes_pago.order_by("ministracion")] == esperado
    assert sorted(exp.evaluaciones_periodo.filter(resultado="cumple").values_list("periodo", flat=True)) == [
        c for cs in grupos.values() for c in cs]
    # Cerrado el ejercicio, la persona Guardabosque conserva su cuenta y sigue viendo su expediente.
    _sigue_la_cuenta(exp, client)


def test_hu_5_2_peg_recepcion_observada_piloto_desde_firma_acuse_y_filtros(contratadas, usuarios, pdf, client, settings):
    """Cubre: Un periodo en PILOTO_SIN_FECHAS al firmar en diciembre, acuses nombrando al Guardabosque y núcleo
    agrario, confirmación/observación/verificación de recepción de pago y filtros de menú/tarjetas."""
    settings.PILOTO_SIN_FECHAS = True
    with reloj.en("2026-12-10 10:00"):
        _, (exp,) = contratadas("PEG")
        solicitudes.adjuntar_comprobante(delegado_de(usuarios, exp), exp, pdf("cuenta.pdf"))
        assert len(comprobaciones.periodos(exp)) == 1
        assert len(pagos.resumen_mensual_peg(exp)) == 1
        # Ciclo rápido de diciembre en modo piloto
        deleg = delegado_de(usuarios, exp)
        dpf = usuarios["dir_dpf"]
        rep = comprobaciones.registrar_envio(deleg, exp, "reporte_mensual", archivo=pdf("diciembre.pdf"), periodo="2026-12")
        assert rep.acuse is not None
        reportes.revisar(deleg, rep, "revisado")
        reportes.evaluar_periodo(dpf, exp, "2026-12", "cumple")
        reportes.enviar_evaluacion(dpf, exp.ejercicio, "2026-12", expedientes=[exp])
        _validar(usuarios, exp, "2026-12")
        sol = solicitudes.enviar_solicitud(dpf, exp, 1)
        assert exp.beneficiaria.nombre in str(sol.acuse_envio.contenido)
        assert exp.solicitante.nombre in str(sol.acuse_envio.contenido)
        pagos.revisar_solicitud(usuarios["finanzas"], sol, "aceptada")
        pago = pagos.registrar_pago(usuarios["finanzas"], sol, "DEP-PILOTO-01", date(2026, 12, 10))
        assert pago.periodo == "2026-12" and pago.reporte_id == rep.pk
        assert pago.acuse.destinatario == exp.beneficiaria.nombre
        assert pago.recepcion_estado == "enviado"

        # Confirmar por Delegación, observar/devolver por Finanzas, reconfirmar y verificar
        pagos.confirmar_recepcion_pago(deleg, pago, fecha_recepcion=date(2026, 12, 10))
        pago.refresh_from_db()
        assert pago.recepcion_estado == "recibido_por_verificar" and pago.acuse_recepcion is not None
        pagos.verificar_recepcion_pago(usuarios["finanzas"], pago, resultado="devuelto", observaciones="Falta firma")
        pago.refresh_from_db()
        assert pago.recepcion_estado == "observado"
        pagos.confirmar_recepcion_pago(deleg, pago, archivo=pdf("acuse_firmado.pdf"), fecha_recepcion=date(2026, 12, 10))
        pagos.verificar_recepcion_pago(deleg, pago, resultado="revisado")
        pago.refresh_from_db()
        assert pago.recepcion_estado == "verificado"

    # Filtros de menús y tarjeta Fiduciaria
    from nucleo.contexto import armar_menu
    urls_drff = {h["url"] for m in armar_menu(usuarios["dir_drff"], usuarios["dir_drff"].unidad) for h in (m.get("hijos") or [m])}
    urls_dpf = {h["url"] for m in armar_menu(usuarios["dir_dpf"], usuarios["dir_dpf"].unidad) for h in (m.get("hijos") or [m])}
    assert reverse("ejecucion:reportes") not in urls_drff
    assert reverse("ejecucion:reportes") in urls_dpf

    client.force_login(usuarios["dir_dpf"])
    html_lista_dpf = client.get(reverse("pagos:pagos")).content.decode()
    assert 'data-prueba="remisiones-fiduciaria"' not in html_lista_dpf
    assert 'data-prueba="pagos-registrados"' in html_lista_dpf

    client.force_login(usuarios["fiduciaria"])
    html_lista_fid = client.get(reverse("pagos:pagos")).content.decode()
    assert 'data-prueba="remisiones-fiduciaria"' in html_lista_fid
    assert 'data-prueba="pagos-registrados"' not in html_lista_fid


def test_hu_4_1_peg_la_cuenta_del_portal_se_conserva_despues_de_cada_pago(guardabosque, usuarios, client):
    """C10 y C11 del plan en PEG: la contraseña elegida sirve tras el primer pago y los siguientes; el código usado no."""
    exp = guardabosque
    cuenta = exp.accesos_portal.get().cuenta
    activada = cuenta.activada_en
    for n in (1, 2):
        for clave in MINISTRACIONES[n]:
            _ciclo(usuarios, exp, clave)
        _pagar(usuarios, exp, n, _despues_del_plazo(exp, MINISTRACIONES[n][-1]) + timedelta(days=1))
        _sigue_la_cuenta(exp, client)
        cuenta.refresh_from_db()
        assert cuenta.activada_en == activada and cuenta.codigo_hash == ""
    # Un expediente con pagos históricos de otra distribución requiere conciliación.
    exp.solicitudes_pago.filter(ministracion=1).update(importe=Decimal("2129.17"))
    puede, motivo = solicitudes.puede_solicitar(exp, 3)
    assert not puede and "Concilie" in motivo
    assert exp.acuses.filter(tipo="alta_portal").count() == 1              # los pagos no emiten otro acceso


def test_hu_4_1_peg_calendario_desde_la_firma_y_acuses_por_grupo(guardabosque, usuarios, client):
    exp = guardabosque
    contrato = exp.contrato
    original = contrato.firmado_en
    for mes, cantidades in [(1, [3, 3, 3, 3]), (6, [3, 3, 1, 0]), (12, [1, 0, 0, 0])]:
        contrato.firmado_en = _momento(date(2026, mes, 1))
        grupos = [reportes.periodos_de_ministracion(exp, n) for n in range(1, 5)]
        assert [len(grupo) for grupo in grupos] == cantidades
        assert [p["clave"] for grupo in grupos for p in grupo] == [f"2026-{m:02}" for m in range(mes, 13)]
    contrato.firmado_en = original
    _ciclo(usuarios, exp, "2026-06", hasta="revisado")
    acuse = exp.comprobaciones.get(tipo="reporte_mensual", periodo="2026-06").acuse
    client.post(reverse("portal:entrar"), {"curp": exp.portal["curp"], "contrasena": CONTRASENA_PORTAL})
    html = client.get(reverse("portal:expediente", args=[exp.folio])).content.decode()
    tabla = html.split('data-prueba="periodos-peg"')[1].split("</table>")[0]
    assert reverse("portal:acuse", args=[exp.folio, acuse.folio]) in tabla
    for numero, meses in MINISTRACIONES.items():
        assert tabla.count(f'data-ministracion="{numero}"') == len(meses)


# ----------------------------------------------------------------------------- W-71 · Computadora 02 (C2.1 a C2.3)
def test_hu_4_3_peg_firma_junio_devolucion_y_soporte_pendiente(contratadas, usuarios, pdf, settings):
    """C2.1 · Firma en junio (7 periodos): devolver un reporte, corregirlo y dejar otro pendiente en M2."""
    settings.PILOTO_SIN_FECHAS = False
    dpf = usuarios["dir_dpf"]
    with reloj.en("2026-06-16 10:00"):
        _, (exp_jun,) = contratadas("PEG")
        deleg_jun = delegado_de(usuarios, exp_jun)
        solicitudes.adjuntar_comprobante(deleg_jun, exp_jun, pdf("cuenta_jun.pdf"))
    assert len(reportes.periodos(exp_jun)) == 7
    assert [g["sin_meses"] for g in reportes.grupos_ministracion(exp_jun)] == [False, False, False, True]
    for clave in ("2026-06", "2026-07", "2026-08"):
        _ciclo(usuarios, exp_jun, clave)
    _pagar(usuarios, exp_jun, 1, _despues_del_plazo(exp_jun, "2026-08") + timedelta(days=1))

    # Septiembre devuelto para corregir -> se corrige y valida; octubre/noviembre pendientes -> M2 espera todos sus soportes.
    with reloj.en(_momento(date(2026, 10, 1))):
        rep_mal = comprobaciones.registrar_envio(
            deleg_jun, exp_jun, "reporte_mensual", archivo=pdf("sep_incompleto.pdf"), periodo="2026-09"
        )
        reportes.revisar(deleg_jun, rep_mal, "devuelto", "Falta bitácora de recorridos.")
        cumple, detalle, *_ = reportes.fuente_evaluacion(exp_jun, 2)
        assert not cumple and "Septiembre 2026" in detalle and "devuelto" in detalle.lower()
        rep_ok = comprobaciones.registrar_envio(
            deleg_jun, exp_jun, "reporte_mensual", archivo=pdf("sep_corregido.pdf"), periodo="2026-09"
        )
        reportes.revisar(deleg_jun, rep_ok, "revisado")
    dia_sep = _despues_del_plazo(exp_jun, "2026-09")
    with reloj.en(_momento(dia_sep)):
        reportes.evaluar_periodo(dpf, exp_jun, "2026-09", "cumple")
        reportes.enviar_evaluacion(dpf, exp_jun.ejercicio, "2026-09", expedientes=[exp_jun])
        _validar(usuarios, exp_jun, "2026-09")
        cumple, detalle, *_ = reportes.fuente_evaluacion(exp_jun, 2)
        assert not cumple and "Octubre 2026" in detalle and "Septiembre 2026" not in detalle


def test_hu_4_3_peg_firma_diciembre_muestra_grupos_sin_meses_y_detiene_el_pago(
    contratadas, usuarios, pdf, client, settings
):
    """C2.1 · Firma en diciembre (1 periodo): grupos 2 a 4 sin meses asignados; muestra por qué se detiene el pago."""
    settings.PILOTO_SIN_FECHAS = False
    dpf = usuarios["dir_dpf"]
    with reloj.en("2026-12-10 10:00"):
        _, (exp_dic,) = contratadas("PEG")
        deleg_dic = delegado_de(usuarios, exp_dic)
        solicitudes.adjuntar_comprobante(deleg_dic, exp_dic, pdf("cuenta_dic.pdf"))
        assert [p["clave"] for p in reportes.periodos(exp_dic)] == ["2026-12"]
        grupos = reportes.grupos_ministracion(exp_dic)
        assert [g["claves"] for g in grupos] == [["2026-12"], [], [], []]
        assert [g["sin_meses"] for g in grupos] == [False, True, True, True]
        for g in grupos[1:]:
            assert "2026-12" in g["motivo_detencion"] and "PROBOSQUE" in g["motivo_detencion"]
            cumple, motivo, *_ = reportes.fuente_evaluacion(exp_dic, g["numero"])
            assert not cumple and motivo == g["motivo_detencion"]
        client.force_login(dpf)
        html = client.get(reverse("recepcion:expediente", args=[exp_dic.folio]) + "?pestana=pagos").content.decode()
        assert 'data-prueba="grupos-sin-meses-peg"' in html and "Grupos sin meses asignados (3)" in html


def test_hu_5_2_peg_conciliacion_reparto_anterior_e_idempotencia_confirmacion(guardabosque, usuarios, pdf, client):
    """C2.2 · Conciliación de reparto mensual anterior preservando depósitos y acuses reales, e idempotencia
    ante una segunda confirmación simultánea o repetida de recepción."""
    exp = guardabosque
    deleg = delegado_de(usuarios, exp)
    usuario_portal = exp.accesos_portal.get().cuenta.usuario

    for clave in MINISTRACIONES[1]:
        _ciclo(usuarios, exp, clave)
    dia = _despues_del_plazo(exp, MINISTRACIONES[1][-1]) + timedelta(days=1)
    sol = _pagar(usuarios, exp, 1, dia)
    pago = sol.pago

    # 1) Primera confirmación -> recibido_por_verificar; segunda confirmación repetida -> rechazada sin duplicar.
    with reloj.en(_momento(dia, 14)):
        pagos.confirmar_recepcion_pago(usuario_portal, pago, fecha_recepcion=dia)
        pago.refresh_from_db()
        acuse_unico = pago.acuse_recepcion
        assert pago.recepcion_estado == "recibido_por_verificar" and acuse_unico is not None
        assert exp.comprobaciones.filter(tipo="acuse_deposito").count() == 1
        with pytest.raises(ValidationError, match="ya se confirmó y está pendiente de verificación"):
            pagos.confirmar_recepcion_pago(usuario_portal, pago, fecha_recepcion=dia)
        pago.refresh_from_db()
        assert pago.acuse_recepcion_id == acuse_unico.pk
        assert exp.comprobaciones.filter(tipo="acuse_deposito").count() == 1
        assert pagos.conciliar_pagos_peg(exp)["total_pagado"] == Decimal("6387.50")

        # Observar/devolver sí habilita corregir y conserva el historial; verificar cierra la recepción.
        pagos.verificar_recepcion_pago(deleg, pago, resultado="devuelto", observaciones="Falta firma autógrafa.")
        pago.refresh_from_db()
        assert pago.recepcion_estado == "observado"
        pagos.confirmar_recepcion_pago(usuario_portal, pago, archivo=pdf("acuse_corregido.pdf"), fecha_recepcion=dia)
        pagos.verificar_recepcion_pago(deleg, pago, resultado="revisado")
        pago.refresh_from_db()
        assert pago.recepcion_estado == "verificado"
        assert exp.comprobaciones.filter(tipo="acuse_deposito").count() == 2
        assert pagos.conciliar_pagos_peg(exp)["total_pagado"] == Decimal("6387.50")

    # 2) Reparto mensual anterior ($2,129.17): preserva depósito y acuses reales y exige conciliación.
    acuse_pago_folio = pago.acuse.folio
    exp.solicitudes_pago.filter(pk=sol.pk).update(importe=Decimal("2129.17"))
    type(pago).objects.filter(pk=pago.pk).update(importe=Decimal("2129.17"))
    conc = pagos.conciliar_pagos_peg(exp)
    assert conc["usa_reparto_anterior"] and conc["requiere_conciliacion"]
    assert conc["total_pagado"] == Decimal("2129.17") and conc["pagos"][0]["acuse_pago"] == acuse_pago_folio
    assert any(e["tipo"] == "reparto_anterior" for e in conc["excepciones"])
    puede, motivo = solicitudes.puede_solicitar(exp, 2)
    assert not puede and "Concilie" in motivo
    client.force_login(usuarios["dir_dpf"])
    html = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=pagos").content.decode()
    assert 'data-prueba="conciliacion-peg"' in html
    # También concilia a nivel de ejercicio sin alterar registros.
    res_ej = pagos.conciliar_ejercicio_peg(exp.ejercicio)
    assert len(res_ej["con_excepciones"]) >= 1 and res_ej["folios"][0]["folio"] == exp.folio


def test_hu_6_3_peg_cierre_estados_de_recepcion_aviso_vs_error(guardabosque, usuarios, monkeypatch):
    """C2.3 · El comprobante sin verificar produce aviso (enviado, confirmado sin verificar y observado) sin
    bloquear el cierre mientras PROBOSQUE no apruebe cambiarlo a error; los errores sí bloquean."""
    exp = guardabosque
    deleg = delegado_de(usuarios, exp)
    usuario_portal = exp.accesos_portal.get().cuenta.usuario

    for n, claves in MINISTRACIONES.items():
        for clave in claves:
            _ciclo(usuarios, exp, clave)
        dia = _despues_del_plazo(exp, claves[-1]) + timedelta(days=1)
        sol = _pagar(usuarios, exp, n, dia)
        if n < 4:
            with reloj.en(_momento(dia, 14)):
                pagos.confirmar_recepcion_pago(usuario_portal, sol.pago, fecha_recepcion=dia)
                pagos.verificar_recepcion_pago(deleg, sol.pago, resultado="revisado")
        else:
            pago4 = sol.pago
            dia4 = dia

    # 1) Pago 4 enviado (sin confirmar): aviso, no bloquea cierre.
    difs_env = cierre.comprobar_expediente(exp)
    assert len(difs_env) == 1 and difs_env[0]["clave"] == "recepcion_pago_pendiente"
    assert difs_env[0]["gravedad"] == "aviso" and "enviado sin confirmar" in difs_env[0]["detalle"]
    assert cierre.puede_cerrar(exp, difs_env) == (True, "")

    # 2) Pago 4 confirmado sin verificar: aviso, no bloquea cierre.
    with reloj.en(_momento(dia4, 14)):
        pagos.confirmar_recepcion_pago(usuario_portal, pago4, fecha_recepcion=dia4)
    difs_conf = cierre.comprobar_expediente(exp)
    assert len(difs_conf) == 1 and difs_conf[0]["gravedad"] == "aviso"
    assert "confirmado por verificar" in difs_conf[0]["detalle"]
    assert cierre.puede_cerrar(exp, difs_conf) == (True, "")

    # 3) Pago 4 observado/devuelto: aviso, no bloquea cierre mientras no haya decisión de PROBOSQUE.
    with reloj.en(_momento(dia4, 15)):
        pagos.verificar_recepcion_pago(deleg, pago4, resultado="devuelto", observaciones="Ilegible.")
    difs_obs = cierre.comprobar_expediente(exp)
    assert len(difs_obs) == 1 and difs_obs[0]["gravedad"] == "aviso"
    assert "observado para corregir" in difs_obs[0]["detalle"]
    assert cierre.puede_cerrar(exp, difs_obs) == (True, "")

    # 4) Si tras decisión de PROBOSQUE la configuración cambia gravedad a «error», sí bloquea el cierre.
    datos_estrictos = {
        **cierre.datos_cierre(),
        "diferencias": {
            **cierre.datos_cierre()["diferencias"],
            "recepcion_pago_pendiente": {
                **cierre.datos_cierre()["diferencias"]["recepcion_pago_pendiente"],
                "gravedad": "error",
            },
        },
    }
    monkeypatch.setattr(cierre, "datos_cierre", lambda: datos_estrictos)
    difs_bloq = cierre.comprobar_expediente(exp)
    assert difs_bloq[0]["gravedad"] == "error"
    puede, motivo = cierre.puede_cerrar(exp, difs_bloq)
    assert not puede and "Acuse de recepción" in motivo
    monkeypatch.undo()

    # 5) Tras corregir y verificar el pago 4, desaparece el aviso y el cierre queda limpio.
    with reloj.en(_momento(dia4, 16)):
        pagos.confirmar_recepcion_pago(usuario_portal, pago4, fecha_recepcion=dia4)
        pagos.verificar_recepcion_pago(deleg, pago4, resultado="revisado")
    assert cierre.comprobar_expediente(exp) == []
    assert cierre.puede_cerrar(exp) == (True, "")
