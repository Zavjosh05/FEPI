"""PEG · Continuidad de la persona Guardabosque en el ejercicio (plan W-69, parte 3, pruebas en expedientes separados).

- **Repetir una solicitud** (HU-1.1, U49 y A10): la misma persona no tiene dos solicitudes activas en el año; tras una baja
  la ventanilla pide el acuerdo del CASPEG y la causa atendida.
- **Otra persona del mismo núcleo agrario** (HU-1.1 y HU-2.3): la ventanilla no lo impide, pero pide decir en qué se
  distingue; al seleccionar, el Comité deja a una sola persona por núcleo (ROP PEG 8.1.2 k), también en una segunda sesión
  y en las reasignaciones y sustituciones (HU-2.4).
- **Baja y sustitución** (HU-6.1, ROP PEG 8.1.6 i, 8.1.9.2, 10.1 fr. XXI y 10.2): en PEG no hay segunda persona dentro
  del expediente; la persona que sustituye entra desde la lista de espera con su propio expediente, su propia cuenta del
  portal y su propio acuse, y lo que la anterior reportó y cobró se queda en el expediente de la anterior.
"""
from datetime import date, datetime, time, timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.utils import timezone

from contrato import contratos, firma, publicacion
from dictamen import aprobacion, juridico, seleccion_peg, sesiones, tecnico
from dictamen import seguimiento as dictamen_seguimiento
from dictamen.models import MovimientoListado, ResultadoListado, TipoSesion
from ejecucion import comprobaciones, reportes
from nucleo import reloj
from nucleo.demo import archivo_demo, pdf_prueba
from nucleo.models import Estado, Expediente
from pagos import pagos, solicitudes
from portal import cuentas
from portal.models import CuentaExterna
from recepcion import servicios
from seguimiento import reasignacion

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m2 import documento_sesion, fecha_sesion, propiedad_en_regla, registrar_peg
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m3 import delegado_de, elementos_propios
from .fixtures_m4 import CONTRASENA_PORTAL, _codigos
from .test_hu_1_1_duplicados import GUARDABOSQUE, _conteos, _datos_peg, guia  # noqa: F401
from .test_hu_6_1 import _acordar_y_cumplir, _archivo

pytestmark = pytest.mark.django_db

OTRA = ("Juana Colín Esquivel", "COEJ850415MMCLSN02")       # otra persona Guardabosque del mismo ejido
CLAVE_NUEVA = "1b4e28ba-2fa1-11d2-883f-0016d3cca427"  # formulario recién abierto (no repite un envío)
TERCERA = ("Bernardo Flores Nava", "FONB780921HMCLVR01")
ANUAL = Decimal("25550.00")                                   # ROP PEG 7.2.1
PRIMERA = Decimal("6387.50")                                  # 25 % (supuesto de las reglas)


# ----------------------------------------------------------------------------------------------------------- ayudas
def _dictaminar(usuarios, *exps):
    for exp in exps:
        tecnico.dictaminar(usuarios["dir_dpf"], exp, "factible", "Revisión completa.")
        juridico.dictaminar(usuarios["juridica"], exp, "procedente", "Cumple.", propiedad=propiedad_en_regla(exp))


def _sesion_de_aprobacion(usuarios, ejercicio, horas_antes=2):
    """Sesión de aprobación con su propuesta de listados (sin acta todavía)."""
    comite = usuarios["comite"]
    fecha = timezone.localtime(timezone.now()) - timedelta(hours=horas_antes)
    sesion = sesiones.crear_sesion(comite, ejercicio, TipoSesion.APROBACION, fecha, "Sala de juntas",
                                   "Quórum\nAprobación de listados")
    sesiones.agregar_documento(comite, sesion, documento_sesion("preliminar.pdf"), "Listado preliminar")
    sesiones.enviar_convocatoria(comite, sesion, momento=fecha - timedelta(days=21))
    return sesion, aprobacion.proponer_listados(comite, sesion)


def _acta(usuarios, sesion):
    aprobacion.registrar_acta(usuarios["comite"], sesion, True, "Acta de prueba.", momento=sesion.fecha_hora + timedelta(minutes=30),
                              quorum_verificado=True, asistentes="Presidencia, Secretaría Técnica y Vocales",
                              votacion="Aprobado por unanimidad")
    sesion.refresh_from_db()


def _mismo_nucleo_con_acta(usuarios, peg):
    """Dos Guardabosques propuestos por el mismo ejido: la primera queda seleccionada y la segunda en lista de espera."""
    titular = registrar_peg(usuarios, peg)
    otra = registrar_peg(usuarios, peg, nombre="Ejido San Juan, paraje Las Palomas", beneficiaria=OTRA[0],
                         beneficiaria_curp=OTRA[1])
    for exp in (titular, otra):  # el mismo núcleo se reconoce por su clave del RAN (seleccion_peg)
        exp.datos_solicitud = {**(exp.datos_solicitud or {}), "predio_extra": {
            **((exp.datos_solicitud or {}).get("predio_extra") or {}), "peg_clave_ran": "15-01"}}
        exp.save(update_fields=["datos_solicitud"])
    _dictaminar(usuarios, titular, otra)
    for exp, puntos in ((titular, 20), (otra, 10)):  # el puntaje decide quién queda (la otra persona suma por ser mujer)
        dt = exp.dictamen_tecnico
        dt.analisis = {**(dt.analisis or {}), "puntaje": {"total": puntos}}
        dt.save(update_fields=["analisis"])
    sesion, filas = _sesion_de_aprobacion(usuarios, peg)
    assert filas.get(expediente=titular).resultado == ResultadoListado.BENEFICIARIA
    espera = filas.get(expediente=otra)
    assert espera.resultado == ResultadoListado.LISTA_ESPERA and "8.1.2 k" in " ".join(espera.criterios)
    _acta(usuarios, sesion)
    titular.refresh_from_db()
    otra.refresh_from_db()
    assert (titular.estado.clave, otra.estado.clave) == ("aprobada", "lista_espera")
    return sesion, titular, otra


def _firmar(usuarios, exp, modelo, notificacion):
    """Notificación entregada, contrato elaborado y enviado, y firma en la Delegación (da el acceso al portal)."""
    direccion, deleg = usuarios["dir_dpf"], delegado_de(usuarios, exp)
    publicacion.registrar_entrega(deleg, notificacion, "personal")
    contratos.enviar_a_delegacion(direccion, contratos.elaborar_contrato(direccion, exp, modelo))
    exp.refresh_from_db()
    firma.registrar_firma(deleg, exp, None, "persona", exp.beneficiaria.nombre, archivo_demo("firmado.pdf"),
                          [p["clave"] for p in firma.puntos_de_verificacion(exp)], elementos_propios(exp))
    exp.refresh_from_db()
    assert exp.estado.clave == "contratada"
    acuse = exp.acuses.get(tipo="alta_portal")
    acceso, consulta = _codigos(acuse)
    usuario = cuentas.primer_acceso(exp.beneficiaria.curp, acceso, CONTRASENA_PORTAL)
    return usuario, acuse, consulta


def _reporte_por_portal_validado(usuarios, exp, persona):
    """La persona entrega su reporte por el portal; la Delegación lo revisa, la Dirección lo evalúa y el CASPEG lo valida.
    Ocurre el día siguiente al corte del periodo (reloj simulado), como ``fixtures_m5.validar_reportes``."""
    (clave,) = [p["clave"] for p in reportes.periodos_de_ministracion(exp, 1)][:1]
    fin = reportes.fecha_limite_periodo(next(p for p in comprobaciones.periodos(exp) if p["clave"] == clave))
    momento = max(timezone.now(), timezone.make_aware(datetime.combine(fin + timedelta(days=1), time(12, 0))))
    comite, direccion = usuarios["comite"], usuarios["dir_dpf"]
    with reloj.en(momento):
        doc = SimpleUploadedFile(f"reporte_{clave}.pdf", pdf_prueba(f"Reporte {clave}"), content_type="application/pdf")
        c = comprobaciones.registrar_envio(persona, exp, "reporte_mensual", archivo=doc, periodo=clave)
        reportes.revisar(delegado_de(usuarios, exp), c, "revisado")
        reportes.evaluar_periodo(direccion, exp, clave, "cumple")
        reportes.enviar_evaluacion(direccion, exp.ejercicio, clave, expedientes=[exp])
        s = sesiones.crear_sesion(comite, exp.ejercicio, TipoSesion.SEGUIMIENTO, fecha_sesion(8), "Sala",
                                  "Quórum\nValidación de reportes")
        sesiones.agregar_documento(comite, s, documento_sesion(), "Reportes")
        sesiones.enviar_convocatoria(comite, s)
        dictamen_seguimiento.registrar_acuerdo(comite, s, "validacion_reportes", f"Se valida la evaluación de {clave}",
                                               [exp], periodo=clave)
    exp.refresh_from_db()
    return c


def _desistir_por_el_portal(usuarios, exp, persona):
    s = reasignacion.registrar_solicitud(persona, exp, "desistimiento", _archivo("desistimiento.pdf"),
                                         motivo="Ya no puede atender el recorrido del paraje.",
                                         firmas=reasignacion.puntos_firma(exp))
    exp.refresh_from_db()
    assert s.medio == "portal" and exp.estado.clave == "sustitucion"
    return s


def _pagar_primera(usuarios, exp):
    sol = solicitudes.enviar_solicitud(usuarios["dir_dpf"], exp, 1)
    pagos.revisar_solicitud(usuarios["finanzas"], sol, "aceptada")
    sol.refresh_from_db()
    pagos.registrar_pago(usuarios["finanzas"], sol, "DEP-PEG-0001", timezone.localdate())
    exp.refresh_from_db()
    return sol


def _portal(usuario):
    c = Client()
    c.force_login(usuario)
    return c


# ----------------------------------------------------------------------------------------- HU-1.1 · en la ventanilla
def test_hu_1_1_peg_otra_persona_del_mismo_nucleo_dice_en_que_se_distingue(guia):
    """M-48: otra persona del mismo ejido no se impide; la ventanilla pide el motivo y el historial lo guarda."""
    exp, envio = guia("PEG")
    otra = {"beneficiaria_nombre": OTRA[0], "beneficiaria_curp": OTRA[1], "f502_sexo": "M"}
    antes = _conteos()
    r = envio.repetir(ajax=True, clave_envio=CLAVE_NUEVA, **otra)
    assert r.status_code == 422, r.content
    error = str(r.json()["field_errors"]["coincidencia_motivo"])
    assert exp.folio in error and "8.1.2 k" in error and _conteos() == antes
    motivo = "Es otra persona designada por la Asamblea; se sabe que solo una recibe el apoyo."
    r = envio.repetir(ajax=True, clave_envio=CLAVE_NUEVA, coincidencia_motivo=motivo, **otra)
    assert r.status_code == 200, r.json()
    nueva = Expediente.objects.get(folio=r.json()["folio"])
    assert nueva.solicitante.nombre == exp.solicitante.nombre                       # el mismo órgano solicitante
    assert nueva.persona_beneficiaria.curp == OTRA[1] != exp.persona_beneficiaria.curp
    assert nueva.eventos.get(tipo="registro").datos["segunda_solicitud"] == {"folios": [exp.folio], "motivo": motivo}
    html = r.cliente.get(f"/recepcion/expediente/{nueva.folio}/?pestana=solicitud").content.decode()
    assert 'data-prueba="dato-segunda-solicitud"' in html and exp.folio in html


def test_hu_1_1_peg_la_misma_persona_tras_la_baja_pide_el_acuerdo_por_la_ventanilla(guia):
    """A10 por la ventanilla: la baja no libera por sí sola; con el acuerdo del CASPEG y la causa se registra, sin volver
    a preguntar por el núcleo, y el expediente anterior conserva su estado."""
    exp, envio = guia("PEG")
    Expediente.objects.filter(pk=exp.pk).update(estado=Estado.objects.get(clave="baja"))
    antes = _conteos()
    r = envio.repetir(ajax=True, clave_envio=CLAVE_NUEVA)
    assert r.status_code == 422 and exp.folio in str(r.json()["field_errors"]["reingreso_acuerdo"])
    assert _conteos() == antes
    r = envio.repetir(ajax=True, clave_envio=CLAVE_NUEVA, reingreso_acuerdo="CASPEG/004-2/2026 del 10/12/2026")
    assert r.status_code == 422 and "reingreso_causa" in r.json()["field_errors"]
    r = envio.repetir(ajax=True, clave_envio=CLAVE_NUEVA, reingreso_acuerdo="CASPEG/004-2/2026 del 10/12/2026",
                      reingreso_causa="La Asamblea ratificó a la persona y entregó el acta")
    assert r.status_code == 200, r.json()
    nueva = Expediente.objects.get(folio=r.json()["folio"])
    datos = nueva.eventos.get(tipo="registro").datos
    assert datos["reingreso"]["folio"] == exp.folio and datos["reingreso"]["estado"] == "baja"
    assert "segunda_solicitud" not in datos
    exp.refresh_from_db()
    assert exp.estado.clave == "baja"


# ------------------------------------------------------------------------------------ HU-2.3 · una persona por núcleo
def test_hu_2_3_peg_una_segunda_sesion_respeta_al_nucleo_ya_seleccionado(usuarios, peg):
    """8.1.2 k entre sesiones: quien llega a una segunda sesión de aprobación del mismo ejido queda en espera."""
    titular = registrar_peg(usuarios, peg)
    _dictaminar(usuarios, titular)
    primera, _ = _sesion_de_aprobacion(usuarios, peg, horas_antes=3)
    _acta(usuarios, primera)
    titular.refresh_from_db()
    assert titular.estado.clave == "aprobada"

    otra = registrar_peg(usuarios, peg, nombre="Ejido San Juan, paraje Las Palomas", beneficiaria=OTRA[0],
                         beneficiaria_curp=OTRA[1])
    distinta = registrar_peg(usuarios, peg, nombre="Ejido Santa Isabel", solicitante="Ejido Santa Isabel",
                             municipio="Tlalmanalco", beneficiaria=TERCERA[0], beneficiaria_curp=TERCERA[1])
    _dictaminar(usuarios, otra, distinta)
    segunda, filas = _sesion_de_aprobacion(usuarios, peg, horas_antes=1)
    espera = filas.get(expediente=otra)
    assert espera.resultado == ResultadoListado.LISTA_ESPERA and "8.1.2 k" in " ".join(espera.criterios)
    assert filas.get(expediente=distinta).resultado == ResultadoListado.BENEFICIARIA      # otro núcleo, sin efecto
    with pytest.raises(ValidationError, match="núcleo agrario"):
        aprobacion.ajustar(usuarios["comite"], espera, ResultadoListado.BENEFICIARIA, 2, "Revisión en la sesión")
    # El Comité ve el motivo en la propuesta de listados.
    html = _portal(usuarios["comite"]).get(f"/dictamen/sesiones/{segunda.pk}/").content.decode()
    assert "Ya hay una persona seleccionada para el núcleo" in html
    _acta(usuarios, segunda)
    otra.refresh_from_db()
    assert otra.estado.clave == "lista_espera"


def test_hu_2_4_peg_la_reasignacion_respeta_el_nucleo_y_la_sustitucion_lo_libera(usuarios, peg):
    """HU-2.4: mientras la titular sigue, nadie del mismo núcleo entra por reasignación; con la sustitución directa del
    Comité (sale una y entra la otra en el mismo acuerdo) sí."""
    _, titular, otra = _mismo_nucleo_con_acta(usuarios, peg)
    comite = usuarios["comite"]
    s = sesiones.crear_sesion(comite, peg, TipoSesion.SEGUIMIENTO, fecha_sesion(6), "Sala", "Quórum\nSeguimiento")
    sesiones.agregar_documento(comite, s, documento_sesion(), "Casos")
    sesiones.enviar_convocatoria(comite, s)
    with pytest.raises(ValidationError, match="8.1.2 k"):
        dictamen_seguimiento.registrar_acuerdo(comite, s, "reasignacion", "Reasignar a la lista de espera", [otra])
    assert not seleccion_peg.candidatos_de_espera(peg, dictamen_seguimiento.lista_de_espera(peg))
    acuerdo = dictamen_seguimiento.registrar_acuerdo(
        comite, s, "sustitucion", "Sustituir a la persona Guardabosque por la siguiente del ejido", [titular, otra],
        causa="Escrito de desistimiento de la persona titular")
    titular.refresh_from_db()
    otra.refresh_from_db()
    assert (titular.estado.clave, otra.estado.clave) == ("baja", "aprobada")
    assert acuerdo.monto_liberado == acuerdo.monto_reasignado == ANUAL
    assert titular.persona_beneficiaria.curp == GUARDABOSQUE and otra.persona_beneficiaria.curp == OTRA[1]


# ------------------------------------------------------------------------------------ HU-6.1 · baja y sustitución
def test_hu_6_1_peg_baja_y_sustitucion_con_otra_cuenta_del_portal(usuarios, peg, modelo_validado):
    """La persona que sustituye entra con su expediente, su cuenta y su acuse; la anterior solo ve el suyo, ya sin
    envíos, y su reporte se queda donde lo entregó."""
    sesion, titular, otra = _mismo_nucleo_con_acta(usuarios, peg)
    direccion = usuarios["dir_dpf"]
    publicacion.publicar(direccion, sesion)
    modelo = modelo_validado(peg)
    usuario_a, acuse_a, consulta_a = _firmar(usuarios, titular, modelo, titular.notificaciones.get(tipo="resultados"))
    reporte = _reporte_por_portal_validado(usuarios, titular, usuario_a)
    assert reporte.medio == "portal" and reporte.enviada_por == usuario_a

    # Desiste por el portal: mientras el Comité resuelve, el núcleo sigue ocupado.
    _desistir_por_el_portal(usuarios, titular, usuario_a)
    assert not seleccion_peg.candidatos_de_espera(peg, reasignacion.lista_de_espera(peg))
    p = reasignacion.proponer(direccion, titular, "desistimiento")
    assert p.monto_liberado == ANUAL and "8.1.6 i" in p.fundamento
    _acordar_y_cumplir(usuarios, p)
    titular.refresh_from_db()
    assert titular.estado.clave == "baja" and MovimientoListado.objects.get(expediente=titular, movimiento="sale").monto == ANUAL

    # Sustitución desde la lista de espera (10.2): la otra persona del mismo ejido entra con su propio expediente.
    calculo = reasignacion.calcular(peg)
    assert [r["expediente"] for r in calculo["alcanzadas"]] == [otra]
    propuesta = reasignacion.proponer_reasignacion(direccion, peg)
    _acordar_y_cumplir(usuarios, propuesta)
    otra.refresh_from_db()
    assert otra.estado.clave == "aprobada"
    aviso = otra.notificaciones.filter(tipo="resultados", datos__has_key="reasignacion").get()
    usuario_b, acuse_b, consulta_b = _firmar(usuarios, otra, modelo, aviso)

    # Otra cuenta y otro acuse: nada se hereda de la cuenta anterior.
    assert usuario_b.pk != usuario_a.pk and (usuario_a.username, usuario_b.username) == (GUARDABOSQUE, OTRA[1])
    assert CuentaExterna.objects.get(usuario=usuario_b).persona == otra.persona_beneficiaria
    assert acuse_a.folio != acuse_b.folio and acuse_b.expediente == otra and GUARDABOSQUE not in str(acuse_b.contenido)
    assert consulta_a != consulta_b
    assert cuentas.consultar(otra.folio, consulta_a) is None and cuentas.consultar(titular.folio, consulta_b) is None
    assert list(cuentas.expedientes_de(usuario_a)) == [titular] and list(cuentas.expedientes_de(usuario_b)) == [otra]
    assert titular.persona_beneficiaria.curp == GUARDABOSQUE              # el expediente anterior no cambia de persona

    # La cuenta anterior conserva su expediente para consultar la baja y sus acuses, pero ya no envía nada.
    portal_a = _portal(usuario_a)
    html = portal_a.get(f"/portal/expediente/{titular.folio}/").content.decode()
    assert titular.estado.nombre in html and 'id="form-envio-portal"' not in html
    assert portal_a.get(f"/portal/expediente/{otra.folio}/").status_code == 404
    with pytest.raises(ValidationError, match="ya no recibe comprobaciones"):
        comprobaciones.registrar_envio(usuario_a, titular, "reporte_mensual", archivo=_archivo("tarde.pdf"),
                                       periodo=reporte.periodo)
    portal_b = _portal(usuario_b)
    assert portal_b.get(f"/portal/expediente/{titular.folio}/").status_code == 404
    assert otra.folio in portal_b.get("/portal/").content.decode()

    # Lo reportado se queda con quien lo hizo; la nueva persona empieza desde su firma (10.2).
    assert list(titular.comprobaciones.filter(tipo="reporte_mensual")) == [reporte]
    assert not otra.comprobaciones.exists() and not otra.solicitudes_pago.exists()
    firma_b = timezone.localtime(otra.contrato.firmado_en).date()
    assert all(date.fromisoformat(p["fin"]) >= firma_b for p in comprobaciones.periodos(otra))

    # La persona dada de baja no vuelve a registrarse en el año sin el acuerdo del CASPEG (A10).
    with pytest.raises(ValidationError) as e:
        servicios.registrar_solicitud(delegado_de(usuarios, titular), _datos_peg(nombre_predio="Ejido San Juan, otro"))
    assert e.value.code == "reingreso_acuerdo" and titular.folio in str(e.value)


def _pagada_y_desistida(usuarios, peg, modelo_validado, pdf):
    sesion, titular, otra = _mismo_nucleo_con_acta(usuarios, peg)
    publicacion.publicar(usuarios["dir_dpf"], sesion)
    usuario_a, _, _ = _firmar(usuarios, titular, modelo_validado(peg), titular.notificaciones.get(tipo="resultados"))
    solicitudes.adjuntar_comprobante(delegado_de(usuarios, titular), titular, pdf("cuenta.pdf"))
    reporte = _reporte_por_portal_validado(usuarios, titular, usuario_a)
    sol = _pagar_primera(usuarios, titular)
    assert titular.estado.clave == "pagada" and sol.importe == PRIMERA
    _desistir_por_el_portal(usuarios, titular, usuario_a)
    p = reasignacion.proponer(usuarios["dir_dpf"], titular, "desistimiento")
    _acordar_y_cumplir(usuarios, p)
    titular.refresh_from_db()
    return titular, otra, usuario_a, reporte, sol


def test_hu_6_1_peg_lo_cobrado_y_reportado_se_queda_con_quien_desiste(usuarios, peg, modelo_validado, pdf):
    titular, otra, usuario_a, reporte, sol = _pagada_y_desistida(usuarios, peg, modelo_validado, pdf)
    sol.refresh_from_db()
    assert titular.estado.clave == "cancelada"
    assert sol.expediente == titular and sol.estado == "pagada" and sol.pago.importe == PRIMERA
    assert reasignacion.ministrado(titular) == PRIMERA and reasignacion.ministrado(otra) == 0
    assert list(titular.comprobaciones.filter(tipo="reporte_mensual")) == [reporte] and reporte.enviada_por == usuario_a
    assert MovimientoListado.objects.get(expediente=titular, movimiento="sale").monto == ANUAL - PRIMERA
    # Supuesto vigente de HU-6.1 para los seis programas: lo ministrado se requiere. Ver la duda para PROBOSQUE sobre PEG
    # (8.1.9.3 no trae el desistimiento ni la defunción y 8.1.6 h deja el apoyo de lo ya reportado a la persona).
    assert titular.requerimientos.get().monto_base == PRIMERA
    # Con la titular fuera, el núcleo queda libre para la siguiente del mismo ejido.
    assert [x["expediente"] for x in seleccion_peg.candidatos_de_espera(peg, reasignacion.lista_de_espera(peg))] == [otra]


@pytest.mark.xfail(strict=True, raises=ValidationError, reason=(
    "Pendiente: en PEG la persona que sustituye entra con el monto anual completo ($25,550) y el recurso liberado tras "
    "una ministración pagada es menor ($19,162.50), así que la sustitución desde la lista de espera (ROP PEG 10.1 fr. "
    "XXI y 10.2, «a partir de su incorporación») no alcanza. Falta definir con PROBOSQUE el monto de quien sustituye."))
def test_hu_6_1_peg_la_sustitucion_tras_un_pago_alcanza_para_quien_entra(usuarios, peg, modelo_validado, pdf):
    _, otra, _, _, _ = _pagada_y_desistida(usuarios, peg, modelo_validado, pdf)
    propuesta = reasignacion.proponer_reasignacion(usuarios["dir_dpf"], peg)
    assert list(propuesta.expedientes.all()) == [otra]


def test_hu_6_1_peg_saldo_saliente_calculo_entrante_y_limite_presupuesto_comite(usuarios, peg, modelo_validado, pdf):
    """C2.4 · Registra saldo del saliente ($19,162.50) y cálculo del entrante ($25,550.00, faltante $6,387.50)
    evitando comprometer más recurso del disponible, y valida presupuesto de $26,000 con dos solicitudes de $25,550."""
    titular, otra, _, _, _ = _pagada_y_desistida(usuarios, peg, modelo_validado, pdf)
    saldo = reasignacion.resumen_saldo_sustitucion(titular)
    assert saldo["total_aprobado"] == ANUAL
    assert saldo["ministrado"] == PRIMERA
    assert saldo["saldo_disponible"] == ANUAL - PRIMERA == Decimal("19162.50")
    assert saldo["tiene_pago_parcial"] is True

    calc = reasignacion.calcular(peg)
    assert calc["total"] == Decimal("19162.50") and calc["alcanzadas"] == []
    assert calc["salientes"][0]["folio"] == titular.folio
    assert calc["salientes"][0]["saldo_disponible"] == Decimal("19162.50")
    assert len(calc["renglones"]) == 1
    entrante = calc["renglones"][0]
    assert entrante["expediente"] == otra and not entrante["alcanza"]
    assert entrante["monto"] == ANUAL and entrante["disponible_antes"] == Decimal("19162.50")
    assert entrante["faltante"] == PRIMERA

    # Ni propuesta de reasignación ni acuerdo directo del Comité pueden comprometer más de $19,162.50.
    with pytest.raises(ValidationError, match="no alcanza"):
        reasignacion.proponer_reasignacion(usuarios["dir_dpf"], peg)
    comite = usuarios["comite"]
    s_seg = sesiones.crear_sesion(comite, peg, TipoSesion.SEGUIMIENTO, fecha_sesion(7), "Sala", "Quórum\nSeguimiento")
    sesiones.agregar_documento(comite, s_seg, documento_sesion(), "Casos")
    sesiones.enviar_convocatoria(comite, s_seg)
    with pytest.raises(ValidationError, match="no alcanza"):
        dictamen_seguimiento.registrar_acuerdo(comite, s_seg, "reasignacion", "Intentar exceder saldo", [otra])


def test_hu_2_3_peg_presupuesto_26000_rechaza_exceso_y_permite_sustitucion_previa_a_pago(usuarios, peg):
    """Matriz de aceptación Comité · C2: con $26,000 y dos solicitudes de $25,550 se rechaza el exceso de $25,100,
    al elegir una sola quedan $450, se verifica selección, acta y CSV, y después se sustituye una."""
    comite = usuarios["comite"]
    a = registrar_peg(usuarios, peg)
    b = registrar_peg(usuarios, peg, nombre="Ejido Santa Isabel", solicitante="Ejido Santa Isabel",
                      municipio="Tlalmanalco", beneficiaria=TERCERA[0], beneficiaria_curp=TERCERA[1])
    _dictaminar(usuarios, a, b)
    fecha = timezone.localtime(timezone.now()) - timedelta(hours=2)
    sesion = sesiones.crear_sesion(comite, peg, TipoSesion.APROBACION, fecha, "Sala de juntas",
                                   "Quórum\nAprobación de listados")
    sesiones.agregar_documento(comite, sesion, documento_sesion("preliminar.pdf"), "Listado preliminar")
    sesiones.enviar_convocatoria(comite, sesion, momento=fecha - timedelta(days=21))
    filas = aprobacion.proponer_listados(comite, sesion, Decimal("26000.00"))
    fila_a, fila_b = filas.get(expediente=a), filas.get(expediente=b)
    assert {fila_a.resultado, fila_b.resultado} == {ResultadoListado.BENEFICIARIA, ResultadoListado.LISTA_ESPERA}
    elegida, espera = (fila_a, fila_b) if fila_a.resultado == ResultadoListado.BENEFICIARIA else (fila_b, fila_a)

    # Intentar incluir ambas excede $26,000 por $25,100.
    with pytest.raises(ValidationError, match="25,100"):
        aprobacion.ajustar(comite, espera, ResultadoListado.BENEFICIARIA, 2, "Intentar ambas")

    # Selección, remanente de $450, CSV de factibles y acta.
    c = _portal(comite)
    vista = c.get(f"/dictamen/sesiones/{sesion.pk}/")
    assert "$450.00" in vista.content.decode()
    csv_cand = c.get(f"/dictamen/candidatos/?ejercicio={peg.pk}&situacion=factibles&formato=csv")
    assert csv_cand.status_code == 200 and a.folio in csv_cand.content.decode() and b.folio in csv_cand.content.decode()
    _acta(usuarios, sesion)
    elegida.expediente.refresh_from_db()
    espera.expediente.refresh_from_db()
    assert (elegida.expediente.estado.clave, espera.expediente.estado.clave) == ("aprobada", "lista_espera")
    csv_ben = c.get(f"/dictamen/beneficiarios/?ejercicio={peg.pk}&formato=csv")
    assert csv_ben.status_code == 200 and elegida.expediente.folio in csv_ben.content.decode("utf-8-sig")

    # Sustitución antes de pago: sale la aprobada ($25,550) y entra la de lista de espera ($25,550).
    s_seg = sesiones.crear_sesion(comite, peg, TipoSesion.SEGUIMIENTO, fecha_sesion(6), "Sala", "Quórum\nSustitución")
    sesiones.agregar_documento(comite, s_seg, documento_sesion(), "Sustitución")
    sesiones.enviar_convocatoria(comite, s_seg)
    acuerdo = dictamen_seguimiento.registrar_acuerdo(
        comite, s_seg, "sustitucion", "Sustituir antes de pago", [elegida.expediente, espera.expediente],
        causa="Desistimiento previo a pago",
    )
    elegida.expediente.refresh_from_db()
    espera.expediente.refresh_from_db()
    assert (elegida.expediente.estado.clave, espera.expediente.estado.clave) == ("baja", "aprobada")
    assert acuerdo.monto_liberado == acuerdo.monto_reasignado == ANUAL
