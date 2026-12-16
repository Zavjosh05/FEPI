"""Escenario corto de prueba (W-63): una solicitud por perfil y programa, y el avance de las demás después del Comité."""
from collections import Counter

import pytest
from django.core.exceptions import ValidationError

from nucleo import escenario, reglas
from nucleo.models import Ejercicio, Expediente

pytestmark = pytest.mark.django_db

FINAL_ESPERADO = {"CC": "pagada", "MFS": "pagada", "PS": "pagada", "RHF": "pagada", "PSA": "cheque_entregado",
                  "PEG": "pagada"}


@pytest.fixture
def cargado(catalogos, settings):
    settings.SESION_INMEDIATA_DEMO = True
    settings.PILOTO_SIN_FECHAS = True
    assert escenario.cargar() == sum(len(x) for x in escenario.SOLICITUDES.values())


def test_escenario_abarca_todos_los_tipos_de_persona(catalogos):
    for clave in escenario.PROGRAMAS:
        ejercicio = Ejercicio.objects.get(programa__clave=clave, anio=2026)
        pedidos = set(reglas.tipos_persona_seleccionables(ejercicio).values_list("clave", flat=True))
        assert {s.tipo for s in escenario.SOLICITUDES[clave]} == pedidos
        destinos = Counter(s.destino for s in escenario.SOLICITUDES[clave])
        assert destinos["factible"] == 3 and destinos["juridico_no"] == 1


def test_escenario_carga_y_avanza_sin_mover_las_rechazadas(cargado):
    destinos = {(c, s.predio, s.perfil): s.destino for c, x in escenario.SOLICITUDES.items() for s in x}
    for e in escenario.expedientes():
        destino = destinos[e.programa.clave, e.predio.nombre, escenario.perfil(e)]
        assert e.estado.clave == ("dictaminada" if destino in escenario.DICTAMINADAS else destino)
    assert escenario.cargar() == 0                                    # repetir no duplica

    hechas, detenidas, problemas = escenario.avanzar("pagada")
    rechazada = escenario.expedientes("CC").filter(estado__clave="no_factible").first()
    assert [h for h in hechas if h.startswith(rechazada.folio)] == [f"{rechazada.folio}: se notificó «Resultados (no factible)»"]
    for clave in escenario.PROGRAMAS:
        estados = Counter(e.estado.clave for e in escenario.expedientes(clave))
        rechazadas = sum(s.destino in ("tecnico_no", "juridico_no") for s in escenario.SOLICITUDES[clave])
        assert estados[FINAL_ESPERADO[clave]] == 2, (clave, estados)
        assert estados["lista_espera"] == 1 and estados["no_factible"] == rechazadas
    assert len(detenidas) == escenario.expedientes().count() - 2 * len(escenario.PROGRAMAS)
    assert problemas == []
    assert escenario.avanzar("pagada")[0] == []                       # repetir no hace nada


def test_escenario_avanza_por_etapa_y_programa(cargado):
    escenario.avanzar("publicada", ["CC"])
    assert Counter(e.estado.clave for e in escenario.expedientes("CC"))["publicada"] == 2
    assert Counter(e.estado.clave for e in escenario.expedientes("PS"))["dictaminada"] == 5
    with pytest.raises(ValidationError, match="Etapa no reconocida"):
        escenario.avanzar("otra")


def test_escenario_no_se_mezcla_con_otras_solicitudes(catalogos, usuarios, nueva_solicitud):
    nueva_solicitud()
    with pytest.raises(ValidationError, match="base limpia"):
        escenario.cargar()
    with pytest.raises(ValidationError, match="Primero cargue"):
        escenario.avanzar("comite")
    assert Expediente.objects.filter(ejercicio__anio=2026).count() == 1


def test_escenario_la_lista_de_espera_queda_cerrada_salvo_reasignacion(cargado, usuarios):
    """En lista de espera nadie cambia lo ya revisado ni la saca a contrato: solo entra si el Comité reasigna recurso."""
    from dictamen import juridico, tecnico
    from dictamen.models import ResolucionSesion
    from nucleo.demo import archivo_demo
    from nucleo.models import TransicionNoPermitida
    from recepcion import servicios

    escenario.avanzar("pagada", ["CC"])
    exp = escenario.expedientes("CC").get(estado__clave="lista_espera")
    deleg = escenario._ventanilla(usuarios, exp)
    revision = exp.revisiones.filter(documento__isnull=False).first()
    with pytest.raises(ValidationError, match="etapa está cerrada"):
        servicios.revisar_requisito(deleg, revision, "entregado", archivo=archivo_demo("otro.pdf"))
    with pytest.raises(ValidationError, match="solo se dictamina un expediente validado"):
        tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Otro dictamen")
    with pytest.raises(ValidationError, match="solo se dictamina un expediente validado"):
        juridico.dictaminar(usuarios["juridica"], exp, "procedente", "Otro dictamen")
    for destino, quien in (("validada", "dir_drff"), ("publicada", "dir_drff"), ("contrato_elaborado", "dir_drff")):
        with pytest.raises(TransicionNoPermitida):
            exp.cambiar_estado(destino, usuarios[quien])
    assert {t.destino.clave for u in usuarios.values() if u.unidad_id for t in exp.transiciones_posibles(u)} == {"aprobada"}
    assert exp.notificaciones.filter(tipo="resultados", notificada_en__isnull=False).exists()
    assert not hasattr(exp, "contrato") and not exp.solicitudes_pago.exists()
    assert ResolucionSesion.objects.get(expediente=exp).orden == 1


def test_escenario_preparar_y_cargar_por_programa(catalogos, settings, monkeypatch, nueva_solicitud):
    from io import StringIO

    from contrato.models import Especie, ModeloContrato
    from convocatorias.models import Convocatoria
    from django.core.management import call_command, CommandError
    from nucleo.models import Usuario

    settings.SESION_INMEDIATA_DEMO = True
    settings.PILOTO_SIN_FECHAS = True
    monkeypatch.setenv("PREPARAR_SITIO", "1")
    monkeypatch.setenv("DEMO_ESCENARIO", "por_programa")

    salida = StringIO()
    call_command("cargar_demo", stdout=salida)
    assert Expediente.objects.filter(ejercicio__anio=2026).count() == 0
    assert Usuario.objects.filter(username="del_amecameca").exists()
    assert Convocatoria.objects.filter(anio=2026).count() == 6
    assert Especie.objects.exists()
    assert ModeloContrato.objects.filter(ejercicio__anio=2026).count() == 6

    estado_vacio = StringIO()
    call_command("escenario_prueba", "estado", "--programa", "CC", stdout=estado_vacio)
    assert "No hay solicitudes del escenario cargadas para CC" in estado_vacio.getvalue()

    call_command("escenario_prueba", "cargar", "--programa", "CC", stdout=StringIO())
    assert escenario.expedientes("CC").count() == len(escenario.SOLICITUDES["CC"])
    assert Expediente.objects.filter(ejercicio__anio=2026).exclude(ejercicio__programa__clave="CC").count() == 0

    with pytest.raises(CommandError, match="Primero cargue el escenario de MFS"):
        call_command("escenario_prueba", "avanzar", "--hasta", "comite", "--programa", "MFS")

    # Aunque la persona ya haya registrado su solicitud manual en CC, puede inyectar otro programa después
    # y repetir CC sigue siendo idempotente.
    nueva_solicitud()
    assert escenario.cargar(["CC"]) == 0
    assert escenario.cargar(["MFS"]) == len(escenario.SOLICITUDES["MFS"])
    assert escenario.expedientes("MFS").count() == len(escenario.SOLICITUDES["MFS"])
    assert Expediente.objects.filter(
        ejercicio__anio=2026,
        ejercicio__programa__clave__in=["PS", "RHF", "PSA", "PEG"],
    ).count() == 0

    estado_mfs = StringIO()
    call_command("escenario_prueba", "estado", "--programa", "MFS", stdout=estado_mfs)
    assert estado_mfs.getvalue().count("MFS-2026-") == len(escenario.SOLICITUDES["MFS"])
    assert "CC-2026-" not in estado_mfs.getvalue()


def test_escenario_paga_aunque_el_comite_apruebe_a_todas(cargado):
    """La sesión en pantalla puede aprobar a las tres factibles. En PS una es de plantaciones navideñas, que reciben planta
    y no dinero (ROP PS 7.2, concepto III): termina con la planta y no detiene a las demás."""
    for clave in escenario.PROGRAMAS:
        escenario._comite(escenario._usuarios(), clave, en_espera=False)
    _, detenidas, problemas = escenario.avanzar("pagada")
    for clave in escenario.PROGRAMAS:
        estados = Counter(e.estado.clave for e in escenario.expedientes(clave))
        sin_dinero = 1 if clave == "PS" else 0
        plazas = 2 if clave == "PEG" else 3          # dos de PEG son del mismo núcleo: solo una recibe plaza
        assert estados[FINAL_ESPERADO[clave]] == plazas - sin_dinero, (clave, estados, problemas)
        assert estados["planta_entregada"] == sin_dinero, (clave, estados)
    assert [r[4] for r in detenidas if r[0].startswith("PS-") and "Planta" in r[4]]


def test_escenario_abre_las_fechas_limite_y_las_repone_al_arrancar(cargado):
    """Probar en diciembre o en el año siguiente no marca «Vencido» el aviso de término, el informe ni las convocatorias."""
    from django.conf import settings

    from convocatorias.models import Convocatoria
    from nucleo import plazos
    from nucleo.catalogos import cargar_reglas_programa
    from nucleo.models import Plazo

    esperado = escenario.limite_de_prueba()
    assert esperado >= escenario.LIMITE_DE_PRUEBA

    def limites(clave):
        return set(Plazo.objects.filter(ejercicio__programa__clave=clave, ejercicio__anio=2026,
                                        clave__startswith="fecha_limite_conclusion").values_list("fecha_fin", flat=True))

    for clave in ("CC", "PS", "RHF"):
        assert limites(clave) == {esperado}
        for exp in escenario.expedientes(clave):
            assert plazos.vencimiento(exp, "entrega_comprobacion").vencimiento > esperado
    for ej in Ejercicio.objects.filter(anio=2026):
        assert ej.fecha_fin >= esperado
    for conv in Convocatoria.objects.filter(ejercicio__anio=2026, fechas_demostracion=True):
        if conv.programa.clave == "PEG":
            assert conv.recepcion_permanente and conv.cierre_vigente is None
        elif conv.cierre_recepcion is not None:
            assert conv.cierre_recepcion >= esperado
    cargar_reglas_programa(settings.REGLAS_DIR / "CC.json")                    # lo que hace cada arranque
    assert {str(f) for f in limites("CC")} == {"2026-11-13"}
    assert escenario.cargar() == 0 and limites("CC") == {esperado}
    assert escenario.abrir_plazos() == []


def test_escenario_llega_al_cierre_sin_publicar_el_padron(cargado):
    from ejecucion import reportes
    from seguimiento import cierre
    from seguimiento.cierre import pagado
    from nucleo import montos

    assert escenario.avanzar("cerrada").problemas == []
    for clave in escenario.PROGRAMAS:
        if clave == "PEG":
            peg_muestra = next(e for e in escenario.expedientes("PEG") if getattr(getattr(e, "contrato", None), "firmado", False))
            m_peg = montos.monto_si_aprobado(peg_muestra)
            peg_completo = bool(m_peg) and all(
                reportes.periodos_de_ministracion(peg_muestra, m.numero) for m in m_peg.ministraciones
            )
            final = "ejercicio_cerrado" if peg_completo else "pagada"
        else:
            final = "ejercicio_cerrado"
        finales = [e for e in escenario.expedientes(clave) if e.estado.clave == final]
        assert len(finales) == 2, (clave, Counter(e.estado.clave for e in escenario.expedientes(clave)))
        assert not cierre.padron_publicado(escenario._ejercicio(clave))
        if final == "ejercicio_cerrado":
            assert all(pagado(e) == sum(m.importe for m in montos.monto_si_aprobado(e).ministraciones) for e in finales)
    repetida = escenario.avanzar("cerrada")[0]
    assert all("sigue en «" in h and h.startswith("PEG-") for h in repetida), repetida


def test_escenario_retoma_lo_hecho_a_mano_y_no_se_detiene_por_un_expediente(cargado, monkeypatch):
    """Si en pantalla se dejó un pago a medias (devuelto por Finanzas), el script sigue desde ahí. Si un expediente no puede
    avanzar, se anota el motivo y los demás siguen."""
    from pagos import pagos, solicitudes

    escenario.avanzar("firmada", ["CC"])
    u = escenario._usuarios()
    primera, segunda = [e for e in escenario.expedientes("CC") if e.estado.clave == "contratada"]
    escenario._completar_soportes(u, primera, 1)
    sol = solicitudes.enviar_solicitud(u["dir_drff"], escenario._recargar(primera), 1, "A mano.")
    pagos.revisar_solicitud(u["finanzas"], sol, "devuelta", "Revisar la cuenta.")

    original = escenario.PASOS["pagada"]

    def falla_con_la_segunda(usuarios, exp):
        if exp.pk == segunda.pk:
            raise ValidationError("Falta algo que se hace a mano.")
        return original(usuarios, exp)

    monkeypatch.setitem(escenario.PASOS, "pagada", falla_con_la_segunda)
    avance = escenario.avanzar("pagada", ["CC"])
    assert escenario._recargar(primera).estado.clave == "pagada"
    assert escenario._recargar(segunda).estado.clave == "contratada"
    assert avance.problemas == [f"{segunda.folio} (pagada): Falta algo que se hace a mano."]


def test_c3_3_peg_pago_y_cierre_dos_veces_conservan_lo_capturado_a_mano(cargado):
    """C3.3 · Lo capturado a mano en un folio de Guardabosques (un reporte devuelto y corregido) se conserva: el pago y el
    cierre del escenario corridos dos veces usan el reporte corregido y no duplican reportes, acuerdos ni depósitos."""
    from dictamen.models import Acuerdo
    from ejecucion import comprobaciones, reportes
    from nucleo.demo import archivo_demo
    from pagos.models import Pago

    escenario.avanzar("firmada", ["PEG"])
    u = escenario._usuarios()
    exp = next(e for e in escenario.expedientes("PEG") if e.estado.clave == "contratada")
    deleg = escenario._ventanilla(u, exp)
    primero = reportes.periodos_de_ministracion(exp, 1)[0]
    clave = primero["clave"]
    devuelto = comprobaciones.registrar_envio(
        deleg, exp, "reporte_mensual", archivo=archivo_demo("reporte_a_mano.pdf", "Reporte a mano", exp),
        descripcion="Capturado a mano.", periodo=clave)
    reportes.revisar(deleg, devuelto, "devuelto", "Falta la firma del Guardabosque.")
    corregido = comprobaciones.registrar_envio(
        deleg, exp, "reporte_mensual", archivo=archivo_demo("reporte_corregido.pdf", "Reporte corregido", exp),
        descripcion="Corregido a mano.", periodo=clave)

    def huella():
        e = escenario._recargar(exp)
        return (e.estado.clave, e.comprobaciones.filter(tipo="reporte_mensual").count(),
                Acuerdo.objects.filter(expedientes=e).count(),
                Pago.objects.filter(solicitud__expediente=e).count(),
                e.comprobaciones.filter(tipo="acuse_deposito").count())

    tabla = []
    for etapa in ("pagada", "cerrada"):
        for intento in (1, 2):
            avance = escenario.avanzar(etapa, ["PEG"])
            assert avance.problemas == [], (etapa, intento, avance.problemas)
            tabla.append((etapa, intento, huella()))
            assert reportes.reporte_vigente(escenario._recargar(exp), clave).pk == corregido.pk
        assert tabla[-1][2] == tabla[-2][2], f"el segundo intento de «{etapa}» cambió algo: {tabla[-2:]}"
    assert exp.comprobaciones.filter(tipo="reporte_mensual", periodo=clave).count() == 2   # el devuelto y el corregido
    assert reportes.situacion(escenario._recargar(exp), primero)["reporte"].pk == corregido.pk
    pagos_ = Pago.objects.filter(solicitud__expediente=exp)
    assert pagos_.exists() and all(p.recepcion_verificada_en for p in pagos_), "cada depósito con recepción verificada"
    assert escenario._recargar(exp).estado.clave in ("pagada", "ejercicio_cerrado")


def test_c3_2_peg_recorre_los_cuatro_grupos_y_cierra_solo_si_la_conciliacion_lo_permite(cargado, settings):
    """C3.2 · Con la vigencia de pruebas (sin piloto) y una firma de junio, al pedir el cierre en enero de 2027 el escenario
    recorre los cuatro grupos de meses (CUAL conserva sus cuatro posiciones): cada mes vencido se reporta en su último día
    en plazo con el reloj simulado, el CASPEG lo valida y cada depósito queda con envío y recepción verificados. Cierra
    porque la conciliación lo permite; antes de que termine el plazo de diciembre (8-ene-2027) no puede y dice por qué."""
    from ejecucion import reportes
    from nucleo import reloj
    from pagos.models import Pago
    from seguimiento import cierre

    assert escenario.CUAL == {1: "primera", 2: "segunda", 3: "tercera", 4: "cuarta"}
    settings.PILOTO_SIN_FECHAS = False
    settings.VIGENCIA_PRUEBAS = True
    with reloj.en("2026-06-16 10:00", tic=2):
        assert escenario.avanzar("firmada", ["PEG"]).problemas == []
    firmadas = [e for e in escenario.expedientes("PEG") if e.estado.clave == "contratada"]
    assert firmadas
    with reloj.en("2026-12-28 10:00", tic=2):
        # Diciembre se reporta hasta el 8-ene-2027: antes, la cuarta ministración no se puede validar y lo dice.
        avance = escenario.avanzar("cerrada", ["PEG"])
        assert avance.problemas and all("Diciembre 2026 todavía no termina" in p for p in avance.problemas)
    with reloj.en("2027-01-12 10:00", tic=2):                       # cambio de año con la vigencia de pruebas
        avance = escenario.avanzar("cerrada", ["PEG"])
        assert avance.problemas == [], avance.problemas
        for exp in firmadas:
            exp = escenario._recargar(exp)
            grupos = [reportes.periodos_de_ministracion(exp, n) for n in range(1, 5)]
            assert [len(g) for g in grupos] == [1, 2, 2, 2]
            for p in (p for g in grupos for p in g):
                s = reportes.situacion(exp, p)
                assert s["reporte"] is not None and s["validacion"] is not None, (exp.folio, p["clave"], s["etiqueta"])
            depositos = Pago.objects.filter(solicitud__expediente=exp).order_by("solicitud__ministracion")
            assert [d.solicitud.ministracion for d in depositos] == [1, 2, 3, 4]
            assert all(d.recepcion_verificada_en for d in depositos)
            assert exp.estado.clave == "ejercicio_cerrado", (exp.folio, exp.estado.clave, cierre.puede_cerrar(exp))
        assert escenario.avanzar("cerrada", ["PEG"]).hechas == []    # el segundo intento no cambia nada


def test_escenario_agrega_solicitudes_validas_que_entran_a_otra_sesion(cargado):
    escenario.avanzar("comite", ["CC"])
    folios, problemas = escenario.agregar("CC", 2)
    assert problemas == [] and len(folios) == 2 and all("Dictaminada" in f for f in folios)
    for clave in escenario.PROGRAMAS[1:]:
        folios, problemas = escenario.agregar(clave, 1)
        assert problemas == [] and len(folios) == 1, (clave, problemas)
    avance = escenario.avanzar("pagada")
    assert avance.problemas == [], "\n".join(avance.problemas)
    assert any(h.startswith("CC: sesión") for h in avance.hechas)
    extras = escenario.expedientes().filter(observaciones__contains=escenario.PERFIL_EXTRA)
    assert extras.count() == 7 and not extras.filter(estado__clave="dictaminada").exists()
