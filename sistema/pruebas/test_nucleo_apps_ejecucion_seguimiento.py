"""Núcleo · apps ``ejecucion`` (M4) y ``seguimiento`` (M6) vacías pero listas (S3-02e): pestañas del expediente que dicen
qué historia las llenará, modelos por historia y demostración de MFS y Guardabosques."""
from decimal import Decimal

import pytest
from django.apps import apps
from django.urls import reverse

from ejecucion import registro as reg_ejecucion
from nucleo import extensiones, reloj
from nucleo.demo import crear_usuarios
from nucleo.models import Expediente
from seguimiento import registro as reg_seguimiento

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db


def test_nucleo_apps_de_m4_y_m6_registradas_con_su_pestana():
    assert apps.is_installed("ejecucion") and apps.is_installed("seguimiento")
    claves = [p["clave"] for p in extensiones.PESTANAS_EXPEDIENTE]
    assert {"ejecucion", "seguimiento"} <= set(claves) and claves.index("pagos") < claves.index("ejecucion")
    assert [h[0] for h in reg_ejecucion.historias_pendientes()] == []   # HU-4.1, HU-4.2 y HU-4.3 ya construidas
    assert [h[0] for h in reg_seguimiento.historias_pendientes()] == []   # HU-6.1, HU-6.2 y HU-6.3 ya construidas
    assert apps.get_app_config("ejecucion").get_models() is not None


def test_nucleo_pestanas_ejecucion_y_seguimiento_dicen_que_historia_las_llenara(contratadas, client, contrasena):
    _, (exp,) = contratadas("CC")
    client.login(username="dir_drff", password=contrasena)
    for pestana, historia, plazo in (("ejecucion", "Ejecución y verificación", "Entrega del informe final"),
                                     ("seguimiento", "Resultados finales y cierre", "Subsanar las omisiones")):
        html = client.get(reverse("recepcion:expediente", args=[exp.folio]) + f"?pestana={pestana}").content.decode()
        assert historia in html and plazo in html and 'data-prueba="monto-aprobado"' in html, pestana
        assert "sprint" not in html.lower()


def test_nucleo_demo_de_mfs_y_peg_lista_para_comprobar_e_idempotente(catalogos):
    from ejecucion import demo
    from ejecucion import reportes as ejecucion_reportes
    from portal.models import CuentaExterna

    crear_usuarios()
    with reloj.en("2031-03-01 08:00"):                   # el día de la carga no cuenta
        assert demo.cargar_demo() == 8
        assert demo.cargar_demo() == 0
    pagadas = Expediente.objects.filter(estado__clave="pagada")
    assert {e.predio.nombre for e in pagadas} == {"Bosque Los Volcanes", "Aserradero La Cumbre", "Ejido San Juan",
                                                  "Ejido San Bartolo"}
    volcanes = pagadas.get(predio__nombre="Bosque Los Volcanes")
    from pagos.models import Pago
    # HU-4.1 y HU-4.2: Los Volcanes entrega su Bitácora en la Delegación, el área la revisa y se paga la segunda ministración.
    assert volcanes.comprobaciones.get().tipo == "bitacora_etf" and volcanes.verificaciones.get().resultado == "cumple"
    assert [p.importe for p in Pago.objects.filter(solicitud__expediente=volcanes).order_by("solicitud__ministracion")] == [Decimal("21000.00"), Decimal("9000.00")]
    assert volcanes.poligonos.get(vigente=True).levantado_por == "prestador"
    assert Pago.objects.get(solicitud__expediente=pagadas.get(predio__nombre="Aserradero La Cumbre")).importe == Decimal("70000.00")  # 50 % FSC
    san_juan = pagadas.get(predio__nombre="Ejido San Juan")
    pagos_sj = Pago.objects.filter(solicitud__expediente=san_juan).order_by("solicitud__ministracion")
    pago = pagos_sj.first()   # la primera (22-sep), con los tres meses que cubre validados por el CASPEG (D-170)
    assert pagos_sj.count() == 1 and pago.tipo == "deposito" and pago.importe == Decimal("6387.50")
    assert ejecucion_reportes.fuente_evaluacion(san_juan, 1)[0] and not ejecucion_reportes.fuente_evaluacion(san_juan, 2)[0]
    assert ejecucion_reportes.periodos_senalados(san_juan) == []
    assert [e.resultado for e in ejecucion_reportes.periodos_senalados(pagadas.get(predio__nombre="Ejido San Bartolo"))] == ["no_entrego"]
    assert san_juan.beneficiaria.nombre == "Margarito Sánchez Ruiz"
    assert CuentaExterna.objects.get(usuario__username="SARM800101HMCNZR09").activada_en
    # HU-4.1: reportes de junio a octubre por el portal (el último por revisar) y en ventanilla los de San Bartolo.
    reportes = san_juan.comprobaciones.filter(tipo="reporte_mensual")
    assert [c.periodo for c in reportes.order_by("periodo")] == ["2026-06", "2026-07", "2026-08", "2026-09", "2026-10"]
    assert {c.medio for c in reportes} == {"portal"} and reportes.filter(revisada_en__isnull=True).count() == 1
    assert san_juan.comprobaciones.filter(tipo="acuse_deposito", medio="ventanilla").count() == 1
    bartolo = pagadas.get(predio__nombre="Ejido San Bartolo")
    assert sorted(bartolo.comprobaciones.values_list("periodo", flat=True)) == ["2026-06", "2026-07", "2026-08"]
    assert all(c.acuse and c.enviada_en.year == 2026 for c in san_juan.comprobaciones.all())
    assert Expediente.objects.filter(
        predio__nombre__in=["Predio Agua Fría", "Ejido San Lorenzo"],
        estado__clave__in=["recibida", "visita_programada", "visita_realizada"],
    ).count() == 2
    assert not Expediente.objects.filter(fecha_recepcion__year__gt=2026).exists()


def test_nucleo_demo_de_peg_carga_en_modo_atemporal_con_tres_reportes_por_ministracion(catalogos, settings):
    """W-82: en Docker (``CARGAR_DEMO=1``) la demostración corre en modo atemporal y la primera ministración cubre otros
    meses del ejercicio; aun así carga y solo paga con los tres meses de la ministración validados por el CASPEG (D-170)."""
    from ejecucion import demo
    from ejecucion import reportes as ejecucion_reportes
    from pagos.models import Pago

    settings.VIGENCIA_PRUEBAS = True
    crear_usuarios()
    with reloj.en("2031-03-01 08:00"):
        assert demo.cargar_demo() == 8
        assert demo.cargar_demo() == 0
    for nombre in ("Ejido San Juan", "Ejido San Bartolo"):
        exp = Expediente.objects.get(predio__nombre=nombre)
        assert len(ejecucion_reportes.periodos_de_ministracion(exp, 1)) == 3
        assert ejecucion_reportes.fuente_evaluacion(exp, 1)[0], nombre
        assert Pago.objects.filter(solicitud__expediente=exp).count() == 1


def test_nucleo_demo_de_seguimiento_lista_de_espera_y_sustituciones_e_idempotente(catalogos):
    """HU-6.1: lote de RHF con dos aprobadas y dos en lista de espera; sustitución, desistimiento y reasignación por acuerdo."""
    from seguimiento import demo
    from dictamen.models import MovimientoListado
    from seguimiento.models import Propuesta

    crear_usuarios()
    with reloj.en("2031-03-01 08:00"):                   # el día de la carga no cuenta
        assert demo.cargar_demo() == 4
        assert demo.cargar_demo() == 0
    de = {e.predio.nombre: e for e in Expediente.objects.filter(predio__nombre__in=demo.NOMBRES_LOTE)}
    assert {n: e.estado.clave for n, e in de.items()} == {"Arroyo Seco": "baja", "Loma del Aire": "ejercicio_cerrado",
                                                         "Paraje El Rocío": "notificada", "Cerro La Mina": "lista_espera"}
    assert de["Loma del Aire"].beneficiaria.nombre == "Rosa Robles Díaz"
    assert [s.tipo for s in de["Loma del Aire"].solicitudes_seguimiento.order_by("presentada_en")] == ["fallecimiento", "sustitucion"]
    assert de["Loma del Aire"].solicitudes_seguimiento.get(tipo="sustitucion").en_plazo is True
    recurso = MovimientoListado.objects.get(expediente=de["Arroyo Seco"])
    assert (recurso.movimiento, recurso.origen) == ("sale", "desistimiento")
    assert MovimientoListado.objects.get(expediente=de["Paraje El Rocío"]).movimiento == "entra"
    reas = Propuesta.objects.get(tipo="reasignacion")
    assert reas.estado == "ejecutada" and list(reas.expedientes.all()) == [de["Paraje El Rocío"]] and reas.saldo == 0
    assert all(p.acuerdo and p.acuerdo.estado == "cumplido" for p in Propuesta.objects.all())
    assert not Expediente.objects.filter(predio__nombre__in=demo.NOMBRES_LOTE, fecha_recepcion__year__gt=2026).exists()
    # HU-6.2: omisión vencida, cancelación por acuerdo, Listado, requerimiento (planta no establecida) y depósito comprobado.
    from dictamen.models import PersonaIncumplida
    from seguimiento.models import CuentaReintegro

    loma = de["Loma del Aire"]
    assert loma.avisos_omision.get().vence.isoformat() == "2026-11-06" and loma.senalamientos.get().propuesta.tipo == "cancelacion"
    assert PersonaIncumplida.objects.get(persona__nombre="Rosa Robles Díaz").acuerdo.startswith("Acuerdo")
    req = loma.requerimientos.get()
    assert req.estado == "depositado" and req.monto_total == Decimal("3500.00") and req.cuenta.cuenta == "CUENTA-DEMO-RHF"
    assert CuentaReintegro.objects.get(programa__clave="PSA").titular.startswith("Fiduciaria")
    # HU-6.3: el día de corte se cierra Loma del Aire, se publica el padrón de RHF (y el de PEG si está su demostración) y se envía el informe de RHF al Comité.
    from seguimiento import cierre

    assert loma.cierre.tipo == "reintegrada" and loma.cierre.acuse.folio
    assert cierre.padron_publicado(loma.ejercicio) is not None and cierre.informe_de(loma.ejercicio).recibido_en is None
    situaciones = {f["folio"]: f["situacion_clave"] for f in cierre.padron(loma.ejercicio)["filas"]}
    assert situaciones[loma.folio] == "cancelada" and situaciones[de["Arroyo Seco"].folio] == "baja"

