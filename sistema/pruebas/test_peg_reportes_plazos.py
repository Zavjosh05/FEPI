"""HU-4.1, HU-4.3 y HU-8.11 · Guardabosques (PEG) fuera del modo piloto: reportes mensuales y su validación (plan W-69,
parte 3, etapas 05 y 06).

Lo que aquí se comprueba y no cubrían ``test_hu_4_1.py``, ``test_hu_4_3.py`` ni ``test_hu_8_11.py``:

- Las fronteras de fecha en hora del centro de México: el día anterior al límite, el último segundo del día límite (cuando en
  UTC ya es el día siguiente) y el primer segundo del día siguiente; lo mismo al empezar un periodo.
- Un día inhábil del catálogo recorre el límite del reporte.
- M-32: el reporte actualizado después del límite queda «fuera de plazo» y su acuse dice que la primera entrega fue en plazo.
- La corrección de un reporte devuelto, entregada después del límite, es un envío nuevo fuera de plazo.
- Una vez enviada al CASPEG la evaluación del periodo, ese periodo ya no recibe reportes (antes se aceptaban y quedaban sin
  poder revisarse en la bandeja de la Delegación).
- El orden de los antecedentes: reporte, revisión, evaluación, envío al CASPEG y acuerdo de validación.
- Quién hace cada paso desde las pantallas: la Delegación del expediente revisa, la Dirección de Protección Forestal evalúa y
  envía, la Secretaría Técnica registra el acuerdo; los demás no.
"""
from datetime import date, datetime, timezone as dt_timezone

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse
from django.utils import timezone

from dictamen import seguimiento
from ejecucion import comprobaciones, obligaciones, reportes
from ejecucion.models import EvaluacionPeriodo
from ejecucion.vistas.portal import _periodos_para_envio
from nucleo import reloj
from nucleo.models import DiaInhabil
from pagos import solicitudes

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m3 import delegado_de
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m4 import CONTRASENA_PORTAL
from .fixtures_m5 import *  # noqa: F401,F403
from .test_hu_4_3 import FIRMA, _validar

pytestmark = pytest.mark.django_db


def utc(texto):
    """Un momento dado en UTC (lo que guarda la base). El centro de México está en UTC−6 todo el año."""
    return datetime.fromisoformat(texto).replace(tzinfo=dt_timezone.utc)


@pytest.fixture(autouse=True)
def sin_piloto(settings):
    settings.PILOTO_SIN_FECHAS = False


@pytest.fixture
def dos(contratadas, usuarios):
    """Dos Guardabosques con el contrato firmado el 16-jun: ``a`` (Delegación Amecameca) y ``b`` (Delegación Valle)."""
    with reloj.en(FIRMA):
        _, (a, b) = contratadas("PEG", cuantas=2)
    return a, b


def _periodo(exp, clave):
    return next(p for p in reportes.periodos(exp) if p["clave"] == clave)


def _fila(exp, clave):
    return next(f for f in obligaciones.calendario_obligaciones(exp) if f["clave"] == clave)


def _renglones(acuse):
    return dict(acuse.contenido["renglones"])


def _envio(usuario, exp, periodo, pdf, nombre="reporte.pdf"):
    return comprobaciones.registrar_envio(usuario, exp, "reporte_mensual", pdf(nombre), periodo=periodo)


# ----------------------------------------------------------------------------- etapa 05 · fronteras de fecha
def test_hu_4_1_peg_frontera_del_plazo_del_reporte_en_hora_del_centro(dos, usuarios, cuenta_portal, pdf):
    """Junio vence el 7-jul y julio el 7-ago (quinto día hábil del mes siguiente, D-105). Cuenta el día en el centro de
    México: a las 23:59:59 del día límite (05:59:59 UTC del día siguiente) todavía es en plazo; un segundo después de la
    medianoche, ya no."""
    a, b = dos
    with reloj.en(FIRMA):
        guardabosque = cuenta_portal(a)
    deleg_b = delegado_de(usuarios, b)
    assert obligaciones.fecha_limite_periodo(_periodo(a, "2026-06")) == date(2026, 7, 7)
    assert obligaciones.fecha_limite_periodo(_periodo(a, "2026-07")) == date(2026, 8, 7)

    # Día anterior al límite (portal) y último segundo del día límite (ventanilla): en plazo.
    with reloj.en("2026-07-06 23:59:59"):
        anterior = _envio(guardabosque, a, "2026-06", pdf)
    with reloj.en(utc("2026-07-08 05:59:59")):
        limite = _envio(deleg_b, b, "2026-06", pdf)
    for c in (anterior, limite):
        assert c.en_plazo is True and c.vence == date(2026, 7, 7) and "EN PLAZO" in _renglones(c.acuse)["Plazo"]
    assert _renglones(limite.acuse)["Fecha y hora"].startswith("07/07/2026 23:59:59")

    # Julio, sin reporte de b: a las 23:59:59 del 7-ago sigue «por entregar» y la Dirección todavía no puede enviar el
    # periodo al CASPEG; en el primer segundo del 8-ago pasa a «vencido» y a «no entregó» (automático).
    with reloj.en(utc("2026-08-08 05:59:59")):
        a_tiempo = _envio(guardabosque, a, "2026-07", pdf)
        assert _fila(b, "2026-07")["estado"] == "por_entregar"
        assert reportes.situacion(b, _periodo(b, "2026-07"))["estado"] == reportes.SIN_REPORTE
        with pytest.raises(ValidationError, match="todavía no termina"):
            reportes.enviar_evaluacion(usuarios["dir_dpf"], a.ejercicio, "2026-07")
    with reloj.en(utc("2026-08-08 06:00:01")):
        assert _fila(b, "2026-07")["estado"] == "vencido"
        s = reportes.situacion(b, _periodo(b, "2026-07"))
        assert s["estado"] == "no_entrego" and s["automatico"]
        assert obligaciones.analizar_cumplimiento(b)["faltas_totales"] == 1
        with pytest.raises(ValidationError, match="por revisar o evaluar"):   # ya terminó; falta revisar el de a
            reportes.enviar_evaluacion(usuarios["dir_dpf"], a.ejercicio, "2026-07")
        # Día siguiente al límite: se registra igual, fuera de plazo y señalado en el acuse y en la bitácora.
        tarde = _envio(deleg_b, b, "2026-07", pdf)
    assert a_tiempo.en_plazo is True
    assert tarde.en_plazo is False and tarde.situacion_plazo == "fuera de plazo" and tarde.vence == date(2026, 8, 7)
    assert "FUERA DE PLAZO" in _renglones(tarde.acuse)["Plazo"] and "Fuera de plazo" in tarde.acuse.contenido["nota"]
    assert _renglones(tarde.acuse)["Fecha y hora"].startswith("08/08/2026 00:00:01")
    assert "fuera de plazo" in b.eventos.get(tipo="comprobacion", datos__comprobacion=tarde.pk).descripcion
    # Comportamiento actual (duda para PROBOSQUE): con el reporte tardío el monitoreo ya no cuenta la falta del mes.
    with reloj.en(utc("2026-08-08 06:00:02")):
        assert obligaciones.analizar_cumplimiento(b)["faltas_totales"] == 0


def test_hu_4_1_peg_el_reporte_no_se_entrega_antes_de_que_empiece_su_periodo(dos, cuenta_portal, pdf):
    """A las 23:59:59 del 31-jul en el centro de México (en UTC ya es 1-ago) agosto todavía no empieza: ni el portal lo
    ofrece ni los servicios lo reciben. Tampoco un mes anterior a la firma."""
    a, _ = dos
    with reloj.en(FIRMA):
        guardabosque = cuenta_portal(a)
    with reloj.en(utc("2026-08-01 05:59:59")):
        assert "2026-08" not in [p["clave"] for p in _periodos_para_envio(a)]
        assert _fila(a, "2026-08")["estado"] == "proximo" and not _fila(a, "2026-08")["puede_capturar"]
        with pytest.raises(ValidationError, match="todavía no empieza"):
            _envio(guardabosque, a, "2026-08", pdf)
        with pytest.raises(ValidationError, match="todavía no inicia"):
            obligaciones.capturar_o_actualizar_reporte(guardabosque, a, "2026-08", resumen="Recorridos.")
        with pytest.raises(ValidationError, match="desde el mes de la firma"):
            _envio(guardabosque, a, "2026-05", pdf)
    assert not a.comprobaciones.filter(periodo__in=["2026-05", "2026-08"]).exists()
    with reloj.en(utc("2026-08-01 06:00:01")):
        assert "2026-08" in [p["clave"] for p in _periodos_para_envio(a)]
        agosto = _envio(guardabosque, a, "2026-08", pdf)
    assert agosto.en_plazo is True and agosto.vence == date(2026, 9, 7)
    # Comportamiento actual (duda para PROBOSQUE): el reporte del mes se recibe desde el primer día del mes, sin esperar a
    # que el mes termine. Las reglas no publican el calendario de entrega (R-18).
    with reloj.en("2026-06-20 10:00"):
        assert _envio(guardabosque, a, "2026-06", pdf).en_plazo is True


def test_hu_4_1_peg_un_dia_inhabil_del_catalogo_recorre_el_limite_del_reporte(dos, usuarios, pdf):
    a, _ = dos
    DiaInhabil.objects.get_or_create(fecha=date(2026, 8, 5), defaults={"descripcion": "Día inhábil de prueba"})
    assert obligaciones.fecha_limite_periodo(_periodo(a, "2026-07")) == date(2026, 8, 10)
    with reloj.en("2026-08-10 18:00"):
        c = _envio(delegado_de(usuarios, a), a, "2026-07", pdf)
    assert c.en_plazo is True and c.vence == date(2026, 8, 10)


# ----------------------------------------------------------------------------- etapa 05 · fuera de plazo
def test_hu_8_11_peg_la_actualizacion_tras_el_limite_queda_fuera_de_plazo_y_conserva_la_primera_entrega(
        dos, usuarios, cuenta_portal, client):
    """M-32, tal como se comporta: la versión entregada en el último minuto del día límite es en plazo; la actualización
    un minuto después de la medianoche deja el reporte «fuera de plazo» (es la versión que se revisa) y su acuse dice que
    la primera entrega fue en plazo, con su folio. El primer acuse no cambia. La Delegación lo ve señalado al revisar."""
    a, _ = dos
    with reloj.en(FIRMA):
        guardabosque = cuenta_portal(a)
    with reloj.en(utc("2026-07-08 05:59:00")):            # 7-jul 23:59 en el centro de México
        comp = obligaciones.capturar_o_actualizar_reporte(guardabosque, a, "2026-06", resumen="Dos recorridos.")
    primero = comp.acuse
    assert comp.en_plazo is True
    with reloj.en(utc("2026-07-08 06:01:00")):            # 8-jul 00:01
        obligaciones.capturar_o_actualizar_reporte(guardabosque, a, "2026-06", resumen="Tres recorridos.")
    comp.refresh_from_db()
    r = _renglones(comp.acuse)
    assert comp.en_plazo is False and comp.version == 2
    assert "FUERA DE PLAZO" in r["Plazo"] and "07/07/2026" in r["Plazo"] and "08/07/2026 00:01" in r["Fecha y hora"]
    assert r["Primera entrega"].startswith("07/07/2026 23:59") and ", en plazo" in r["Primera entrega"]
    assert primero.folio in r["Primera entrega"] and "Fuera de plazo" in comp.acuse.contenido["nota"]
    primero.refresh_from_db()
    assert "EN PLAZO" in _renglones(primero)["Plazo"]
    assert timezone.localtime(comp.enviada_en).date() == date(2026, 7, 7)   # la fecha de la primera entrega se conserva
    assert "fuera de plazo" in a.eventos.get(tipo="reporte_actualizado").descripcion

    client.force_login(delegado_de(usuarios, a))
    with reloj.en("2026-07-08 09:00"):
        html = client.get(reverse("ejecucion:reportes") + f"?ejercicio={a.ejercicio_id}&periodo=2026-06").content.decode()
    bandeja = html.split('data-prueba="por-revisar"')[1].split('data-prueba="tabla-periodo"')[0]
    assert 'data-prueba="plazo-reporte"' in bandeja and "Fuera de plazo" in bandeja


def test_hu_4_3_peg_la_correccion_de_un_reporte_devuelto_tras_el_limite_es_un_envio_fuera_de_plazo(dos, usuarios, pdf, client):
    """El primer envío fue en plazo; la Delegación lo devuelve y la corrección llega después del límite: es otro envío,
    fuera de plazo, cuyo acuse no menciona la primera entrega. La Dirección lo ve señalado y decide si cumple."""
    a, _ = dos
    deleg, dpf = delegado_de(usuarios, a), usuarios["dir_dpf"]
    with reloj.en("2026-07-02 10:00"):
        primero = _envio(deleg, a, "2026-06", pdf)
    with reloj.en("2026-07-06 10:00"):
        reportes.revisar(deleg, primero, "devuelto", "Falta la firma del Guardabosque.")
    with reloj.en("2026-07-09 10:00"):
        segundo = _envio(deleg, a, "2026-06", pdf, "corregido.pdf")
        reportes.revisar(deleg, segundo, "revisado")
    assert primero.en_plazo is True and segundo.en_plazo is False and segundo.pk != primero.pk
    assert "Primera entrega" not in _renglones(segundo.acuse)
    client.force_login(dpf)
    with reloj.en("2026-07-10 10:00"):
        html = client.get(reverse("ejecucion:reportes") + f"?ejercicio={a.ejercicio_id}&periodo=2026-06").content.decode()
        e = reportes.evaluar_periodo(dpf, a, "2026-06", "no_cumple", "Corregido después del plazo de entrega.")
    fila = html.split(f'data-folio="{a.folio}" data-estado="por_evaluar"')[1].split("</tr>")[0]
    assert 'data-prueba="plazo-reporte"' in fila and "Fuera de plazo" in fila
    assert e.comprobacion == segundo


def test_hu_4_3_peg_un_periodo_ya_enviado_al_caspeg_no_recibe_reportes(dos, usuarios, cuenta_portal, pdf, client):
    """Regresión: la Dirección envió junio al CASPEG con «no entregó» (a sin reporte, b con su reporte devuelto sin
    corregir). Antes, el reporte tardío se aceptaba, quedaba en la bandeja de la Delegación y no se podía revisar
    («El periodo ya se evaluó»). Ahora ni el portal ni la ventanilla lo reciben y el portal ya no lo pide."""
    a, b = dos
    deleg_a, deleg_b, dpf = delegado_de(usuarios, a), delegado_de(usuarios, b), usuarios["dir_dpf"]
    with reloj.en(FIRMA):
        guardabosque = cuenta_portal(a)
    with reloj.en("2026-07-02 10:00"):
        devuelto = _envio(deleg_b, b, "2026-06", pdf)
    with reloj.en("2026-07-03 10:00"):
        reportes.revisar(deleg_b, devuelto, "devuelto", "Falta el Reporte de Integridad Territorial.")
    with reloj.en("2026-07-08 10:00"):
        envio = reportes.enviar_evaluacion(dpf, a.ejercicio, "2026-06")
    assert (envio.no_entregaron, envio.total) == (2, 2)

    with reloj.en("2026-07-09 10:00"):
        for quien, exp in ((guardabosque, a), (deleg_a, a), (deleg_b, b)):
            with pytest.raises(ValidationError, match="ya se envió al CASPEG"):
                _envio(quien, exp, "2026-06", pdf, "tarde.pdf")
        with pytest.raises(ValidationError, match="ya se envió al CASPEG"):
            obligaciones.capturar_o_actualizar_reporte(guardabosque, a, "2026-06", resumen="Recorridos de junio.")
        fila = _fila(a, "2026-06")
        assert fila["estado"] == "vencido" and not fila["puede_capturar"] and "No entregó" in fila["etiqueta"]
        assert not _fila(b, "2026-06")["puede_capturar"]
        assert "2026-06" not in [p["clave"] for p in _periodos_para_envio(a)]
        assert obligaciones.analizar_cumplimiento(a)["faltas_totales"] == 1      # la falta se sigue contando
        client.login(username=guardabosque.username, password=CONTRASENA_PORTAL)
        html = client.get(reverse("portal:expediente", args=[a.folio])).content.decode()
        assert 'data-pendiente="reporte_mensual:2026-06"' not in html
        resp = client.post(reverse("ejecucion_portal:capturar_reporte", args=[a.folio]),
                           {"periodo": "2026-06", "resumen": "Recorridos de junio."}, follow=True)
        assert "ya se envió al CASPEG" in resp.content.decode()
    assert a.comprobaciones.filter(periodo="2026-06").count() == 0 and b.comprobaciones.filter(periodo="2026-06").count() == 1
    assert not reportes.por_revisar(deleg_a).exists() and not reportes.por_revisar(deleg_b).exists()
    # Julio sigue abierto para los dos.
    with reloj.en("2026-08-03 10:00"):
        assert _envio(guardabosque, a, "2026-07", pdf).en_plazo is True


# ----------------------------------------------------------------------------- etapa 06 · orden y roles
def test_hu_4_3_peg_cada_paso_de_la_validacion_ocurre_despues_de_su_antecedente(dos, usuarios, pdf):
    """Reporte → revisión de la Delegación → evaluación de la Dirección → envío al CASPEG → acuerdo de validación: los
    momentos quedan en ese orden, también en la bitácora; el acuerdo registrado antes del envío no valida."""
    a, b = dos
    deleg, dpf = delegado_de(usuarios, a), usuarios["dir_dpf"]
    with reloj.en("2026-07-02 10:00"):
        reporte = _envio(deleg, a, "2026-06", pdf)
    with reloj.en("2026-07-02 18:00"):
        with pytest.raises(ValidationError, match="todavía no revisa"):
            reportes.evaluar_periodo(dpf, a, "2026-06", "cumple")
    with reloj.en("2026-07-03 10:00"):
        reportes.revisar(deleg, reporte, "revisado")
    previo = _validar(usuarios, a.ejercicio, "2026-06", [a], "2026-07-06 11:00")     # antes del envío: no cuenta
    with reloj.en("2026-07-08 09:00"):
        reportes.evaluar_periodo(dpf, a, "2026-06", "cumple")
    with reloj.en("2026-07-08 12:00"):
        reportes.enviar_evaluacion(dpf, a.ejercicio, "2026-06")
    s = reportes.situacion(a, _periodo(a, "2026-06"))
    assert s["validacion"] is None and not solicitudes.FUENTES["evaluacion_reportes"](a, 1)[0]
    acuerdo = _validar(usuarios, a.ejercicio, "2026-06", [a, b], "2026-07-09 11:00")
    reporte.refresh_from_db()
    s = reportes.situacion(a, _periodo(a, "2026-06"))
    assert s["validacion"] == acuerdo != previo
    momentos = [reporte.enviada_en, reporte.revisada_en, s["evaluacion"].evaluada_en, s["envio"].enviado_en, acuerdo.registrado]
    assert momentos == sorted(momentos) and len(set(momentos)) == 5
    ok, detalle, *_ = solicitudes.FUENTES["evaluacion_reportes"](a, 1)       # la ministración 1 cubre tres meses (D-170)
    assert not ok and "Junio" not in detalle and "Julio 2026" in detalle and "Agosto 2026" in detalle
    ok, detalle, *_ = solicitudes.FUENTES["evaluacion_reportes"](b, 1)
    assert not ok and "no entregó" in detalle
    orden = ["comprobacion", "reporte_revisado", "reporte_evaluado", "evaluacion_enviada"]
    eventos = list(a.eventos.filter(tipo__in=orden).order_by("fecha_hora", "pk").values_list("tipo", flat=True))
    assert eventos == orden
    ultimo_envio = a.eventos.get(tipo="evaluacion_enviada").fecha_hora
    validaciones = [e.fecha_hora for e in a.eventos.filter(tipo="acuerdo_comite", datos__acuerdo=acuerdo.pk)]
    assert validaciones and all(f > ultimo_envio for f in validaciones)


def test_hu_4_3_peg_cada_paso_lo_hace_su_rol_desde_la_pantalla(dos, usuarios, cuenta_portal, pdf, client):
    a, b = dos
    deleg_a, deleg_b, dpf, comite = delegado_de(usuarios, a), delegado_de(usuarios, b), usuarios["dir_dpf"], usuarios["comite"]
    with reloj.en(FIRMA):
        guardabosque = cuenta_portal(a)
    with reloj.en("2026-07-02 10:00"):
        reporte = _envio(guardabosque, a, "2026-06", pdf)
    pagina = reverse("ejecucion:reportes")

    # Ven la pantalla la Delegación, la Dirección y la Secretaría Técnica; Finanzas no, y la cuenta del portal se queda en él.
    for quien in (deleg_a, dpf, comite):
        client.force_login(quien)
        assert client.get(pagina).status_code == 200
    client.force_login(usuarios["finanzas"])
    assert client.get(pagina).status_code == 403
    client.force_login(guardabosque)
    assert client.get(pagina).status_code == 302 and client.post(reverse("ejecucion:revisar_reporte", args=[reporte.pk]),
                                                                 {"resultado": "revisado"}).status_code == 403

    def revisar(quien):
        client.force_login(quien)
        with reloj.en("2026-07-03 10:00"):
            client.post(reverse("ejecucion:revisar_reporte", args=[reporte.pk]), {"resultado": "revisado"})
        reporte.refresh_from_db()
        return reporte.revision_resultado

    assert revisar(dpf) == "" and revisar(deleg_b) == "" and revisar(comite) == ""   # revisa la Delegación del expediente
    assert revisar(deleg_a) == "revisado"

    def evaluar(quien):
        client.force_login(quien)
        with reloj.en("2026-07-08 09:00"):
            client.post(reverse("ejecucion:evaluar_reporte", args=[a.folio, "2026-06"]), {"resultado": "cumple"})
        return EvaluacionPeriodo.objects.filter(expediente=a, periodo="2026-06").exists()

    assert not evaluar(deleg_a) and not evaluar(comite) and not evaluar(usuarios["dir_drff"])
    assert evaluar(dpf)

    def enviar(quien):
        client.force_login(quien)
        with reloj.en("2026-07-08 12:00"):
            client.post(reverse("ejecucion:enviar_evaluacion", args=[a.ejercicio_id, "2026-06"]))
        return EvaluacionPeriodo.objects.get(expediente=a, periodo="2026-06").envio_id is not None

    assert not enviar(deleg_a) and not enviar(comite) and not enviar(usuarios["dir_drff"])
    assert enviar(dpf)

    # El acuerdo de validación lo registra la Secretaría Técnica del Comité, no la Dirección ni la Delegación.
    sesion = _validar(usuarios, a.ejercicio, "2026-06", [a], "2026-07-09 11:00").sesion
    for quien in (dpf, deleg_a):
        with reloj.en("2026-07-09 11:30"), pytest.raises(PermissionDenied):
            seguimiento.registrar_acuerdo(quien, sesion, "validacion_reportes", "Validar", [b], periodo="2026-06")
    assert reportes.situacion(a, _periodo(a, "2026-06"))["validacion"] is not None
