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
FIRMA = "2026-06-16 10:00"       # firma del Contrato de Adhesión: el primer mes que se reporta es junio
# Ministración → periodos que cubre desde junio en esquema 1-a-1 (datos/ejecucion.json)
MINISTRACIONES = {1: ["2026-06"], 2: ["2026-07"], 3: ["2026-08"], 4: ["2026-09"], 5: ["2026-10"], 6: ["2026-11"], 7: ["2026-12"]}
MINISTRACIONES_ANUAL = {n: [f"2026-{n:02d}"] for n in range(1, 13)}


@pytest.fixture
def guardabosque(contratadas, usuarios, pdf, settings):
    """Guardabosque con el contrato firmado el 16-jun, el comprobante de su cuenta y su cuenta del portal activa."""
    settings.PILOTO_SIN_FECHAS = False
    with reloj.en(FIRMA):
        _, (exp,) = contratadas("PEG")
        solicitudes.adjuntar_comprobante(delegado_de(usuarios, exp), exp, pdf("cuenta.pdf"))
    with reloj.en("2026-06-17 09:00"):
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
    assert total == Decimal("25550") and len(porcentajes) == 12 and sum(porcentajes) == Decimal("100")
    assert all(m["supuesto"] for m in reglas["ministraciones"])
    monto = montos.monto_aprobado(guardabosque)
    esperado = [(n, Decimal("8.33"), Decimal("2129.17")) for n in range(1, 12)] + [(12, Decimal("8.37"), Decimal("2129.13"))]
    assert [(m.numero, m.porcentaje, m.importe) for m in monto.ministraciones] == esperado
    assert sum(m.importe for m in monto.ministraciones) == total == monto.total
    assert [p["clave"] for n in MINISTRACIONES for p in reportes.periodos_de_ministracion(guardabosque, n)] == [
        c for cs in MINISTRACIONES.values() for c in cs]


# ----------------------------------------------------------------------------- etapa 07: bloqueo y repetición
def test_hu_5_1_peg_la_ministracion_se_bloquea_con_un_periodo_pendiente_y_se_envia_al_cumplirlo(guardabosque, usuarios, client):
    exp, dpf = guardabosque, usuarios["dir_dpf"]
    client.force_login(dpf)
    url = reverse("pagos:solicitud_enviar", args=[exp.folio, 1])

    # Junio entregado y revisado por la Delegación, sin evaluar: la pantalla no ofrece el envío y el servicio lo impide.
    _ciclo(usuarios, exp, "2026-06", hasta="revisado")
    with reloj.en("2026-07-06 10:00"):
        ev = _evaluacion(exp, 1)
        assert not ev["cumple"] and "Junio 2026: falta la evaluación" in ev["detalle"]
        assert "Dirección de Protección Forestal y el CASPEG" in ev["responsable"]
        r = client.get(reverse("recepcion:expediente", args=[exp.folio]) + "?pestana=pagos")
        assert 'data-prueba="pendientes-m1"' in r.content.decode() and 'data-prueba="form-envio-m1"' not in r.content.decode()
        r = client.post(url, {"observaciones": ""})
        assert "No se puede enviar la solicitud: falta Evaluación de los reportes" in _mensajes(r)
        assert "Junio 2026" in _mensajes(r)
    exp.refresh_from_db()
    assert exp.estado.clave == "contratada" and not exp.solicitudes_pago.filter(estado=EstadoSolicitud.ENVIADA).exists()
    assert not exp.acuses.filter(tipo="solicitud_pago").exists()

    # Evaluada y enviada al CASPEG, sin su acuerdo: sigue bloqueada y dice que falta la validación.
    dia1 = _despues_del_plazo(exp, "2026-06")
    with reloj.en(_momento(dia1)):
        reportes.evaluar_periodo(dpf, exp, "2026-06", "cumple")
        reportes.enviar_evaluacion(dpf, exp.ejercicio, "2026-06", expedientes=[exp])
        with pytest.raises(ValidationError, match="falta su validación con un acuerdo de seguimiento"):
            solicitudes.enviar_solicitud(dpf, exp, 1)

    # El CASPEG valida: se repite el envío y pasa, con el importe de la regla.
    with reloj.en(_momento(dia1, 12)):
        _validar(usuarios, exp, "2026-06")
        r = client.post(url, {"observaciones": ""})
        assert "enviada a Administración y Finanzas" in _mensajes(r)
    sol = exp.solicitudes_pago.get(ministracion=1)
    assert sol.estado == EstadoSolicitud.ENVIADA and sol.importe == Decimal("2129.17") and sol.envios == 1
    assert sol.periodo == "2026-06"
    exp.refresh_from_db()
    assert exp.estado.clave == "ministracion_solicitada"

    # La ministración 2 no se solicita antes de pagar la 1, aunque julio ya estuviera validado.
    assert solicitudes.puede_solicitar(exp, 2) == (False, "Primero debe pagarse la ministración 1.")
    with reloj.en(_momento(dia1, 13)):
        pagos.revisar_solicitud(usuarios["finanzas"], sol, "aceptada")
        pago1 = pagos.registrar_pago(usuarios["finanzas"], sol, "DEP-PEG-0001", dia1)
    assert pago1.periodo == "2026-06" and pago1.reporte_id is not None

    # Ministración 2: julio solo enviado al CASPEG sin validar. El mensaje nombra julio.
    _ciclo(usuarios, exp, "2026-07", hasta="enviado")
    dia = _despues_del_plazo(exp, "2026-07")
    with reloj.en(_momento(dia, 11)):
        ev = _evaluacion(exp, 2)
        assert not ev["cumple"] and "Julio 2026" in ev["detalle"]
        r = client.post(reverse("pagos:solicitud_enviar", args=[exp.folio, 2]), {})
        assert "Julio 2026" in _mensajes(r) and "falta su validación" in _mensajes(r)
    assert not exp.solicitudes_pago.filter(ministracion=2, estado=EstadoSolicitud.ENVIADA).exists()
    with reloj.en(_momento(dia, 12)):
        _validar(usuarios, exp, "2026-07")
    sol2 = _pagar(usuarios, exp, 2, dia + timedelta(days=1))
    assert (sol2.ministracion, sol2.importe) == (2, Decimal("2129.17"))
    assert exp.solicitudes_pago.get(ministracion=2).estado == EstadoSolicitud.PAGADA


def test_hu_5_1_peg_la_solicitud_lleva_los_tres_soportes_de_las_reglas(guardabosque, usuarios):
    """Contrato, comprobante de la cuenta y evaluación validada (datos/pagos.json, ROP PEG 7.2.1 y 10.1 fr. XII y XIII);
    sin oficio de la Delegación. Administración y Finanzas los vuelve a comprobar al aceptar."""
    exp = guardabosque
    _ciclo(usuarios, exp, "2026-06")
    dia = _despues_del_plazo(exp, "2026-06") + timedelta(days=1)
    with reloj.en(_momento(dia)):
        sol = solicitudes.enviar_solicitud(usuarios["dir_dpf"], exp, 1)
        assert [s["clave"] for s in sol.soportes] == ["contrato_firmado", "comprobante_cuenta", "evaluacion_reportes"]
        assert all(s["cumple"] for s in sol.soportes)
        pagos.revisar_solicitud(usuarios["finanzas"], sol, "aceptada")


def test_hu_5_1_peg_solo_la_direccion_de_proteccion_forestal_envia_la_solicitud(guardabosque, usuarios, client):
    exp = guardabosque
    _ciclo(usuarios, exp, "2026-06")
    dia = _despues_del_plazo(exp, "2026-06") + timedelta(days=1)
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
def test_hu_6_3_peg_el_cierre_concilia_las_cuatro_ministraciones_con_los_periodos_validados(guardabosque, usuarios, client, settings):
    """Recorrido anual completo de PEG: 12 reportes, 12 acuses, 12 pagos enviados y 12 recepciones verificadas."""
    settings.PILOTO_SIN_FECHAS = True
    exp = guardabosque
    dpf, deleg = usuarios["dir_dpf"], delegado_de(usuarios, exp)
    usuario_portal = exp.accesos_portal.get().cuenta.usuario
    cerrar = reverse("seguimiento:cerrar_expediente", args=[exp.folio])

    for n, periodos in MINISTRACIONES_ANUAL.items():
        clave = periodos[0]
        _ciclo(usuarios, exp, clave)
        dia = _despues_del_plazo(exp, clave) + timedelta(days=1)
        if dia < date(2026, 6, 17):
            dia = date(2026, 6, 17) + timedelta(days=n)
        if n == 12:
            # La 12.ª solicitada pero sin pagar: no se cierra (ni con el botón ni con la ruta).
            with reloj.en(_momento(dia, 9)):
                sol = solicitudes.enviar_solicitud(dpf, exp, 12)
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
                pago = pagos.registrar_pago(usuarios["finanzas"], sol, "DEP-PEG-0012", dia)
                pagos.confirmar_recepcion_pago(usuario_portal, pago, fecha_recepcion=dia)
                pagos.verificar_recepcion_pago(deleg, pago, resultado="revisado")
            exp.refresh_from_db()
        else:
            sol = _pagar(usuarios, exp, n, dia)
            with reloj.en(_momento(dia, 14)):
                pagos.confirmar_recepcion_pago(usuario_portal, sol.pago, fecha_recepcion=dia)
                pagos.verificar_recepcion_pago(deleg, sol.pago, resultado="revisado")
            if n in (1, 11):
                with reloj.en(_momento(dia, 15)):
                    assert cierre.puede_cerrar(exp) == (False, f"Falta pagar la ministración {n + 1}.")
                    client.force_login(dpf)
                    r = client.post(cerrar, {})
                    assert f"Falta pagar la ministración {n + 1}." in _mensajes(r)
        if n in (1, 12):
            _sigue_la_cuenta(exp, client)
    exp.refresh_from_db()
    assert exp.estado.clave == "pagada"

    with reloj.en(_momento(dia + timedelta(days=1))):
        resumen = pagos.resumen_mensual_peg(exp)
        assert len(resumen) == 12
        assert all(f["reporte"] and f["acuse_reporte"] and f["enviado"] and f["recepcion_estado"] == "verificado" and f["acuse_recepcion"]
                   for f in resumen)
        fila = cierre.resultado_expediente(exp)
        assert fila["diferencias"] == [] and fila["puede_cerrar"]
        assert fila["pagado"] == fila["aprobado"] == fila["ajustado"] == Decimal("25550")
        assert "12 de 12 periodos de reportes cumplen" in fila["verificado"]["texto"]
        assert "12 pagos enviados · 12 recepciones verificadas" in fila["verificado"]["texto"]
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
    esperado = [(n, "pagada", Decimal("2129.17")) for n in range(1, 12)] + [(12, "pagada", Decimal("2129.13"))]
    assert [(s.ministracion, s.estado, s.pago.importe) for s in exp.solicitudes_pago.order_by("ministracion")] == esperado
    assert sorted(exp.evaluaciones_periodo.filter(resultado="cumple").values_list("periodo", flat=True)) == [
        c for cs in MINISTRACIONES_ANUAL.values() for c in cs]
    # Cerrado el ejercicio, la persona Guardabosque conserva su cuenta y sigue viendo su expediente.
    _sigue_la_cuenta(exp, client)


def test_peg_recepcion_observada_piloto_12_meses_acuse_y_filtros(contratadas, usuarios, pdf, client, settings):
    """Cubre: 12 periodos en PILOTO_SIN_FECHAS al firmar en diciembre, acuses nombrando al Guardabosque y núcleo
    agrario, confirmación/observación/verificación de recepción de pago y filtros de menú/tarjetas."""
    settings.PILOTO_SIN_FECHAS = True
    with reloj.en("2026-12-10 10:00"):
        _, (exp,) = contratadas("PEG")
        solicitudes.adjuntar_comprobante(delegado_de(usuarios, exp), exp, pdf("cuenta.pdf"))
        assert len(comprobaciones.periodos(exp)) == 12
        assert len(pagos.resumen_mensual_peg(exp)) == 12
        # Ciclo rápido de enero en modo piloto
        deleg = delegado_de(usuarios, exp)
        dpf = usuarios["dir_dpf"]
        rep = comprobaciones.registrar_envio(deleg, exp, "reporte_mensual", archivo=pdf("enero.pdf"), periodo="2026-01")
        assert rep.acuse is not None
        reportes.revisar(deleg, rep, "revisado")
        reportes.evaluar_periodo(dpf, exp, "2026-01", "cumple")
        reportes.enviar_evaluacion(dpf, exp.ejercicio, "2026-01", expedientes=[exp])
        _validar(usuarios, exp, "2026-01")
        sol = solicitudes.enviar_solicitud(dpf, exp, 1)
        assert exp.beneficiaria.nombre in str(sol.acuse_envio.contenido)
        assert exp.solicitante.nombre in str(sol.acuse_envio.contenido)
        pagos.revisar_solicitud(usuarios["finanzas"], sol, "aceptada")
        pago = pagos.registrar_pago(usuarios["finanzas"], sol, "DEP-PILOTO-01", date(2026, 12, 10))
        assert pago.periodo == "2026-01" and pago.reporte_id == rep.pk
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
    assert exp.acuses.filter(tipo="alta_portal").count() == 1              # los pagos no emiten otro acceso


def test_hu_4_1_peg_calendario_desde_la_firma_y_acuses_por_grupo(guardabosque, usuarios, client):
    exp = guardabosque
    contrato = exp.contrato
    original = contrato.firmado_en
    for mes, cantidades in [(1, [1, 2, 2, 7]), (6, [1, 2, 2, 2]), (12, [1, 0, 0, 0])]:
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
