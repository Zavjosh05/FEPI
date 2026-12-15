"""W-69 · Parte 2 (Plantaciones Sustentables): pruebas rápidas de bordes de fechas,
secuencias inválidas, modalidades (Concepto III Navideñas), devolución de M2 con ajuste
proporcional y cierre, acuse de acceso al portal y revisión de envíos del portal.
"""
from datetime import date, datetime, time, timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from contrato import planta
from contrato.models import SalidaPlanta
from dictamen import tecnico
from ejecucion import comprobaciones, verificacion
from nucleo import dias_habiles, montos, plazos, reloj
from nucleo.demo import cuadro_en_municipio
from nucleo.models import Ejercicio, Municipio, Tecnico
from pagos import pagos, solicitudes
from recepcion import campo, servicios
from recepcion.models import ResultadoVisita
from seguimiento import cierre

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db


def _respuesta_bytes(resp):
    """Lee el cuerpo completo de una respuesta Django (normal o FileResponse en streaming)."""
    if getattr(resp, "streaming", False):
        return b"".join(resp.streaming_content)
    return resp.content


def _registrar_ps(usuarios, *, municipio="Tlalmanalco", nombre="Predio PS W-69",
                  modalidad="plantacion_forestal_comercial", ha=Decimal("4"),
                  solicitante="Persona Solicitante PS", localidad="San Rafael"):
    ps = Ejercicio.objects.get(programa__clave="PS", anio=2026)
    datos = servicios.DatosSolicitud(
        ejercicio=ps,
        municipio=Municipio.objects.get(nombre=municipio),
        nombre_predio=nombre,
        localidad=localidad,
        tipo_persona=ps.tipos_persona.get(clave="fisica"),
        modalidad=ps.modalidades.get(clave=modalidad),
        solicitante_nombre=solicitante,
        solicitante_tipo="fisica",
        superficie_solicitada_ha=ha,
    )
    return servicios.registrar_solicitud(usuarios["del_amecameca"], datos)


# ----------------------------------------------------------------------------- 1. Bordes de fechas de PS
def test_hu_1_1_ps_faltantes_ventanilla_5_dias_habiles_topado_al_27_marzo(catalogos, usuarios):
    """PS: faltantes en ventanilla son 5 días hábiles desde la recepción, topado al 27-mar-2026."""
    with reloj.en("2026-03-02 10:00"):
        exp_normal = _registrar_ps(usuarios, nombre="Predio PS Normal")
        venc_normal = plazos.vencimiento(exp_normal, "faltantes_ventanilla")
    assert venc_normal is not None and venc_normal.tiene_fecha and not venc_normal.topado
    assert venc_normal.vencimiento == dias_habiles.sumar_dias_habiles(date(2026, 3, 2), 5)

    with reloj.en("2026-03-25 10:00"):
        exp_topado = _registrar_ps(usuarios, nombre="Predio PS Topado")
        venc_topado = plazos.vencimiento(exp_topado, "faltantes_ventanilla")
    assert venc_topado is not None and venc_topado.tiene_fecha and venc_topado.topado
    assert venc_topado.tope == date(2026, 3, 27)
    assert venc_topado.vencimiento == date(2026, 3, 27)


def test_hu_2_1_ps_dictamen_tecnico_en_plazo_30_abril_vs_fuera_de_plazo_1_mayo(catalogos, usuarios):
    """PS: dictamen técnico del 30-abr-2026 queda cumplido en plazo; el 01-may-2026 queda fuera de plazo."""
    ps = Ejercicio.objects.get(programa__clave="PS", anio=2026)
    with reloj.en("2026-03-10 10:00"):
        exp_ok = registrar_validada(
            usuarios, ps, municipio="Tlalmanalco", nombre="Predio PS En Plazo",
            modalidad="plantacion_forestal_comercial", ha=4,
        )
        exp_tarde = registrar_validada(
            usuarios, ps, municipio="Tlalmanalco", nombre="Predio PS Fuera Plazo",
            modalidad="plantacion_forestal_comercial", ha=4, desplazamiento=(0.01, 0),
        )

    with reloj.en("2026-04-30 17:00"):
        tecnico.dictaminar(usuarios["dir_drff"], exp_ok, "factible", "Dictamen dentro de fecha límite.")
        sit_ok = tecnico.situacion_plazo(exp_ok)
    assert sit_ok["limite"] == date(2026, 4, 30) and sit_ok["situacion"] == "cumplido"

    with reloj.en("2026-05-01 09:00"):
        tecnico.dictaminar(usuarios["dir_drff"], exp_tarde, "factible", "Dictamen al día siguiente del cierre.")
        sit_tarde = tecnico.situacion_plazo(exp_tarde)
    assert sit_tarde["limite"] == date(2026, 4, 30) and sit_tarde["situacion"] == "fuera_de_plazo"


def test_hu_3_4_ps_vale_por_vencer_servicios_etiquetas_y_pantallas(
        client, contratadas, catalogo_planta, usuarios):
    """PS: Vale de Planta emitido hace 27 días naturales marca por vencer en servicios y en las cuatro pantallas."""
    vivero, especies = catalogo_planta
    with reloj.en("2026-06-01 10:00"):
        _, (exp,) = contratadas("PS")
        deleg = delegado_de(usuarios, exp)
        vale = planta.emitir_vale(deleg, exp, vivero, [(especies["Pino patula"], 3000), (especies["Oyamel"], 1400)])

    assert vale.vence_el == dias_habiles.siguiente_habil(date(2026, 6, 1) + timedelta(days=30))
    assert planta.DIAS_POR_VENCER == 5

    dia_27 = vale.vence_el - timedelta(days=3)
    assert planta.dias_restantes(vale, hoy=dia_27) == 3
    assert planta.vale_por_vencer(vale, hoy=dia_27) is True
    assert "Por vencer" in planta.etiqueta_por_vencer(vale, hoy=dia_27)
    assert "Vence hoy" in planta.etiqueta_por_vencer(vale, hoy=vale.vence_el)
    assert vale in planta.por_vencer(deleg, hoy=dia_27)
    assert vale in planta.por_vencer(usuarios["vivero"], hoy=dia_27)

    # Lejos del vencimiento no se marca como por vencer
    assert planta.vale_por_vencer(vale, hoy=date(2026, 6, 5)) is False
    assert not planta.etiqueta_por_vencer(vale, hoy=date(2026, 6, 5))

    with reloj.en(datetime.combine(dia_27, time(10, 0))):
        client.force_login(deleg)
        html_lista = client.get("/contrato/vales/").content.decode()
        assert 'data-prueba="vales-por-vencer"' in html_lista
        assert 'data-prueba="vale-por-vencer"' in html_lista and vale.folio in html_lista

        html_vale = client.get(f"/contrato/vales/{vale.folio}/").content.decode()
        assert 'data-prueba="vale-por-vencer"' in html_vale

        html_pestana = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=contrato").content.decode()
        assert 'data-prueba="vale-por-vencer"' in html_pestana

        client.force_login(usuarios["vivero"])
        html_vivero = client.get("/contrato/vivero/").content.decode()
        assert 'data-prueba="vale-por-vencer"' in html_vivero and vale.folio in html_vivero


def test_hu_3_4_ps_vale_vencido_dia_31_sin_salida_sin_backdating_y_sin_reposicion(
        contratadas, catalogo_planta, usuarios):
    """PS: al vencer el vale (día 31 natural, ajustado si inhábil), bloquea salida, backdating y reposición (línea 5931)."""
    vivero, especies = catalogo_planta
    with reloj.en("2026-06-01 10:00"):
        _, (exp,) = contratadas("PS")
        deleg = delegado_de(usuarios, exp)
        vale = planta.emitir_vale(deleg, exp, vivero, [(especies["Pino patula"], 4400)])

    vence = vale.vence_el
    assert vence == dias_habiles.siguiente_habil(date(2026, 6, 1) + timedelta(days=30))
    dia_vencido = vence + timedelta(days=1)

    with reloj.en(datetime.combine(dia_vencido, time(10, 0))):
        assert vale.situacion() == "vencido" and not vale.vigente()
        with pytest.raises(ValidationError, match=r"vencido no es válido"):
            planta.registrar_salida(usuarios["vivero"], vale, especies["Pino patula"], 100)

        # Backdating con fecha anterior al vencimiento también debe rechazarse cuando hoy ya venció
        fecha_retro = timezone.make_aware(datetime.combine(vence - timedelta(days=2), time(11, 0)))
        with pytest.raises(ValidationError, match=r"vencid|venci[oó]"):
            planta.registrar_salida(usuarios["vivero"], vale, especies["Pino patula"], 100, salido_en=fecha_retro)

        # PS no prevé reposición del vale vencido (ROP 8.1.7 inciso e, línea 5931)
        sit = planta.situacion_para_emitir(exp)
        assert not sit["puede"] and "5931" in sit["motivo"]
        with pytest.raises(ValidationError, match="5931"):
            planta.emitir_vale(deleg, exp, vivero, [(especies["Pino patula"], 4400)])


def test_hu_4_1_ps_aviso_termino_30_sep_en_plazo_vs_1_oct_fuera_de_plazo(
        pagada, cuenta_portal, usuarios):
    """PS: aviso de término al 30-sep-2026 está en plazo y al 01-oct-2026 fuera de plazo (portal y ventanilla)."""
    with reloj.en("2026-07-01 10:00"):
        exp_ok, exp_tarde = pagada("PS", cuantas=2)
        u_ok = cuenta_portal(exp_ok, curp="COVA700305HMCNGB01")
        u_tarde = cuenta_portal(exp_tarde, curp="RAFM881105MMCLRN04")

    with reloj.en("2026-09-30 17:00"):
        c_p_ok = comprobaciones.registrar_envio(
            u_ok, exp_ok, "aviso_termino", fecha_hecho=date(2026, 9, 30),
            descripcion="Conclusión de plantación en plazo (portal).",
        )
        c_v_ok = comprobaciones.registrar_envio(
            delegado_de(usuarios, exp_ok), exp_ok, "aviso_termino", fecha_hecho=date(2026, 9, 30),
            descripcion="Conclusión de plantación en plazo (ventanilla).",
        )
    assert c_p_ok.vence == date(2026, 9, 30) and c_p_ok.en_plazo is True
    assert c_v_ok.vence == date(2026, 9, 30) and c_v_ok.en_plazo is True

    with reloj.en("2026-10-01 09:00"):
        c_p_tarde = comprobaciones.registrar_envio(
            u_tarde, exp_tarde, "aviso_termino", fecha_hecho=date(2026, 10, 1),
            descripcion="Aviso fuera de plazo (portal).",
        )
        c_v_tarde = comprobaciones.registrar_envio(
            delegado_de(usuarios, exp_tarde), exp_tarde, "aviso_termino", fecha_hecho=date(2026, 10, 1),
            descripcion="Aviso fuera de plazo (ventanilla).",
        )
    assert c_p_tarde.vence == date(2026, 9, 30) and c_p_tarde.en_plazo is False
    assert c_v_tarde.vence == date(2026, 9, 30) and c_v_tarde.en_plazo is False


# ----------------------------------------------------------------------------- 2. Secuencias de fechas inválidas
def test_hu_1_3_ps_visita_cola_resultado_y_poligono_rechazan_fecha_anterior_a_recepcion(catalogos, usuarios):
    """PS: asignar_tecnico, publicar_en_cola, registrar_resultado_visita y registrar_poligono rechazan fechas < recepción."""
    with reloj.en("2026-03-10 10:00"):
        exp = _registrar_ps(usuarios, nombre="Predio PS Fechas Campo")
        deleg = usuarios["del_amecameca"]
        tec = Tecnico.objects.filter(delegacion=deleg.unidad, programas__clave="PS", activo=True).first()
        assert tec is not None
        ayer = date(2026, 3, 9)

        with pytest.raises(ValidationError, match="anterior a la recepción"):
            servicios.asignar_tecnico(deleg, exp, tec, ayer, "Cabecera municipal")

        with pytest.raises(ValidationError, match="anterior a la recepción"):
            campo.publicar_en_cola(deleg, exp, fecha=ayer, lugar="Cabecera municipal")

        with pytest.raises(ValidationError, match="anterior a la recepción"):
            servicios.registrar_poligono(
                deleg, exp, cuadro_en_municipio(exp.predio.municipio, 4),
                "geojson", "delegacion", responsable=tec.nombre, fecha_levantamiento=ayer,
            )

        visita = servicios.asignar_tecnico(deleg, exp, tec, date(2026, 3, 10), "Cabecera municipal")
        with pytest.raises(ValidationError, match="anterior a la recepción"):
            servicios.registrar_resultado_visita(
                deleg, visita, ayer, ResultadoVisita.NO_VERIFICADO, observaciones="Sin acceso al predio.",
            )


def test_hu_3_4_ps_emitir_vale_rechaza_fecha_futura_y_anterior_a_firma(
        client, contratadas, catalogo_planta, usuarios):
    """PS: emitir_vale y POST /contrato/vales/emitir/<folio>/ rechazan fecha futura y fecha anterior a la firma."""
    vivero, especies = catalogo_planta
    with reloj.en("2026-06-10 10:00"):
        _, (exp,) = contratadas("PS")
        deleg = delegado_de(usuarios, exp)
        firma_dt = exp.contrato.firmado_en

    with reloj.en("2026-06-12 10:00"):
        futura = timezone.now() + timedelta(hours=3)
        antes_firma = firma_dt - timedelta(hours=2)

        with pytest.raises(ValidationError, match="no pueden ser futuras"):
            planta.emitir_vale(deleg, exp, vivero, [(especies["Pino patula"], 4400)], entregado_en=futura)

        with pytest.raises(ValidationError, match="anterior a la firma del contrato"):
            planta.emitir_vale(deleg, exp, vivero, [(especies["Pino patula"], 4400)], entregado_en=antes_firma)

        client.force_login(deleg)
        url = f"/contrato/vales/emitir/{exp.folio}/"
        base_post = {"vivero": vivero.pk, f"esp_{especies['Pino patula'].pk}": "4400"}

        resp_fut = client.post(url, {**base_post, "fecha_hora": timezone.localtime(futura).strftime("%Y-%m-%dT%H:%M")})
        assert resp_fut.status_code == 200 and "no pueden ser futuras" in resp_fut.content.decode()

        resp_ant = client.post(url, {**base_post, "fecha_hora": timezone.localtime(antes_firma).strftime("%Y-%m-%dT%H:%M")})
        assert resp_ant.status_code == 200 and "anterior a la firma del contrato" in resp_ant.content.decode()

        assert not exp.vales.exists()


def test_hu_3_4_ps_registrar_salida_rechaza_fechas_invalidas_y_post_muestra_error_real(
        client, contratadas, catalogo_planta, usuarios):
    """PS: registrar_salida valida futura antes que vencimiento, rechaza anterior al vale y backdating tras vencer."""
    vivero, especies = catalogo_planta
    pino = especies["Pino patula"]
    with reloj.en("2026-06-01 10:00"):
        _, (exp,) = contratadas("PS")
        deleg = delegado_de(usuarios, exp)
        vale = planta.emitir_vale(deleg, exp, vivero, [(pino, 4400)])

        # Fecha futura incluso posterior a vence_el: debe reportar «futuras» y no «venció»
        futura_lejana = timezone.now() + timedelta(days=45)
        assert timezone.localtime(futura_lejana).date() > vale.vence_el
        with pytest.raises(ValidationError, match="futuras") as exc_fut:
            planta.registrar_salida(usuarios["vivero"], vale, pino, 100, salido_en=futura_lejana)
        assert "venció" not in " ".join(exc_fut.value.messages).lower()

        # Fecha anterior a la entrega del vale
        with pytest.raises(ValidationError, match="anterior a la entrega"):
            planta.registrar_salida(usuarios["vivero"], vale, pino, 100, salido_en=vale.entregado_en - timedelta(hours=1))

        # POST en vista con fecha futura y con texto de fecha inválido: debe mostrar error real del formulario
        client.force_login(usuarios["vivero"])
        url = f"/contrato/vales/{vale.folio}/salida/"
        r_fut = client.post(url, {
            "especie": pino.pk, "cantidad": "100",
            "fecha_hora": timezone.localtime(futura_lejana).strftime("%Y-%m-%dT%H:%M"),
        }, follow=True)
        assert "futuras" in r_fut.content.decode()

        r_bad = client.post(url, {
            "especie": pino.pk, "cantidad": "100", "fecha_hora": "fecha-no-valida",
        }, follow=True)
        html_bad = r_bad.content.decode()
        assert "Indique la especie y una cantidad mayor que cero" not in html_bad
        assert "alert-danger" in html_bad
        assert not SalidaPlanta.objects.filter(renglon__vale=vale).exists()

    # Backdating sobre vale ya vencido hoy
    despues_vence = vale.vence_el + timedelta(days=2)
    with reloj.en(datetime.combine(despues_vence, time(10, 0))):
        salido_retro = timezone.make_aware(datetime.combine(vale.vence_el - timedelta(days=1), time(12, 0)))
        with pytest.raises(ValidationError, match=r"vencid|venci[oó]"):
            planta.registrar_salida(usuarios["vivero"], vale, pino, 100, salido_en=salido_retro)


def test_hu_5_2_ps_registrar_pago_rechaza_fecha_anterior_a_aceptacion(con_soportes, usuarios):
    """PS: registrar_pago rechaza fecha_pago anterior a la aceptación de Finanzas (aunque sea posterior al envío)."""
    with reloj.en("2026-07-01 10:00"):
        exp = con_soportes("PS")
        sol = solicitudes.enviar_solicitud(usuarios["dir_drff"], exp, 1)

    with reloj.en("2026-07-05 10:00"):
        pagos.revisar_solicitud(usuarios["finanzas"], sol, "aceptada")

    with reloj.en("2026-07-06 10:00"):
        with pytest.raises(ValidationError, match="anterior a la aceptación"):
            pagos.registrar_pago(usuarios["finanzas"], sol, "SPEI-PS-INVALIDO", date(2026, 7, 4))
        sol.refresh_from_db()
        assert sol.estado == "aceptada"

        pago = pagos.registrar_pago(usuarios["finanzas"], sol, "SPEI-PS-OK", date(2026, 7, 5))
        assert pago.fecha_pago == date(2026, 7, 5)


def test_hu_4_1_y_4_2_ps_aviso_y_verificacion_rechazan_fecha_anterior_a_firma(pagada, usuarios, pdf):
    """PS: aviso_termino y registrar_verificacion rechazan fechas anteriores a la firma del contrato."""
    with reloj.en("2026-07-10 10:00"):
        exp = pagada("PS")
        deleg = delegado_de(usuarios, exp)

    with reloj.en("2026-07-15 10:00"):
        antes_firma = date(2026, 7, 9)
        with pytest.raises(ValidationError, match="anterior a la firma del contrato"):
            comprobaciones.registrar_envio(
                deleg, exp, "aviso_termino", fecha_hecho=antes_firma,
                descripcion="Fecha anterior a la firma.",
            )

        comprobaciones.registrar_envio(
            deleg, exp, "aviso_termino", fecha_hecho=date(2026, 7, 15),
            descripcion="Plantación concluida.",
        )
        tipo_doc = verificacion.documentos(exp)[0][0]
        with pytest.raises(ValidationError, match="anterior a la firma del contrato"):
            verificacion.registrar_verificacion(
                deleg, exp, tipo_doc, pdf("verif_ps.pdf"),
                fecha_visita=antes_firma, superficie_verificada=Decimal("4"), sobrevivencia=Decimal("85"),
            )


# ----------------------------------------------------------------------------- 3. Modalidades, ajuste, portal y cierre
def test_hu_5_1_y_2_1_ps_navidenas_sin_ministraciones_comprobante_y_dictamen_sin_none(
        client, catalogos, usuarios, contratadas, pdf):
    """PS Concepto III (Navideñas): sin ministraciones, rechaza oficio y comprobante, y dictamen muestra rango sin tope."""
    ps = Ejercicio.objects.get(programa__clave="PS", anio=2026)
    exp_val = registrar_validada(
        usuarios, ps, municipio="Tlalmanalco", nombre="Rancho Navideño W-69",
        modalidad="mantenimiento_navidenas", ha=1,
    )
    client.force_login(usuarios["dir_drff"])
    resp_dt = client.get(f"/dictamen/tecnico/{exp_val.folio}/")
    assert resp_dt.status_code == 200
    html_dt = resp_dt.content.decode()
    assert "None ha" not in html_dt
    assert "Desde 0.5 ha (sin tope)" in html_dt

    _, (exp,) = contratadas("PS")
    exp.modalidad = exp.ejercicio.modalidades.get(clave="mantenimiento_navidenas")
    exp.save(update_fields=["modalidad"])
    deleg = delegado_de(usuarios, exp)
    assert solicitudes.tiene_ministraciones(exp) is False
    with pytest.raises(ValidationError, match="no recibe recurso económico"):
        solicitudes.emitir_oficio(deleg, exp)
    with pytest.raises(ValidationError, match="no recibe recurso económico"):
        solicitudes.adjuntar_comprobante(deleg, exp, pdf("cuenta.pdf"))


def test_hu_5_2_y_6_3_ps_devolucion_m2_conserva_ajuste_proporcional_y_cierra(pagada, usuarios, pdf):
    """PS Concepto I (4 ha, $40,000, M1 $28,000): con 3.6 ha (90 %), M2 ajustada ($8,000) se conserva tras devolución y cierra."""
    exp = pagada("PS")
    deleg = delegado_de(usuarios, exp)
    assert montos.monto_aprobado(exp).total == Decimal("40000.00")
    assert exp.solicitudes_pago.get(ministracion=1).pago.importe == Decimal("28000.00")

    comprobaciones.registrar_envio(
        deleg, exp, "aviso_termino", fecha_hecho=timezone.localdate(), descripcion="Concluida al 90 %.",
    )
    tipo_doc = verificacion.documentos(exp)[0][0]
    v = verificacion.registrar_verificacion(
        deleg, exp, tipo_doc, pdf("verif_90.pdf"),
        fecha_visita=timezone.localdate(), superficie_verificada=Decimal("3.6"), sobrevivencia=Decimal("85"),
    )
    assert v.resultado == "ajuste" and v.ajuste_pct == Decimal("90.00")
    assert v.total_verificado == Decimal("36000.00") and v.importe_ajustado == Decimal("8000.00")

    sol2 = solicitudes.enviar_solicitud(usuarios["dir_drff"], exp, 2)
    assert sol2.importe == Decimal("8000.00")

    pagos.revisar_solicitud(usuarios["finanzas"], sol2, "devuelta", "Aclarar referencia del documento de verificación.")
    exp.refresh_from_db()
    assert exp.estado.clave == "contratada"

    # Al regresar a «contratada», el ajuste proporcional debe conservarse ($8,000 y no $12,000)
    m_tras_dev = montos.monto_aprobado(exp)
    assert next(m for m in m_tras_dev.ministraciones if m.numero == 2).importe == Decimal("8000.00")

    sol2 = solicitudes.enviar_solicitud(usuarios["dir_drff"], exp, 2, "Referencia aclarada.")
    assert sol2.importe == Decimal("8000.00")

    pagos.revisar_solicitud(usuarios["finanzas"], sol2, "aceptada")
    pago2 = pagos.registrar_pago(usuarios["finanzas"], sol2, "SPEI-PS-M2-AJ", timezone.localdate())
    assert pago2.importe == Decimal("8000.00")

    exp.refresh_from_db()
    assert cierre.aprobado_ajustado(exp) == Decimal("36000.00")
    assert cierre.comprobar_expediente(exp) == []
    cierre.cerrar_expediente(usuarios["dir_drff"], exp)
    exp.refresh_from_db()
    assert exp.estado.clave == "ejercicio_cerrado"


def test_hu_3_3_y_4_1_ps_acuse_alta_portal_en_contrato_y_envio_revisado_en_portal(
        client, pagada, cuenta_portal, usuarios):
    """PS: pestaña Contrato muestra acuse alta_portal (PDF HTTP 200); tras marcar revisada, Portal muestra el estado."""
    exp = pagada("PS")
    deleg = delegado_de(usuarios, exp)
    u_portal = cuenta_portal(exp, curp="COVA700305HMCNGB01")
    acuse_portal = exp.acuses.filter(tipo="alta_portal").order_by("-fecha_hora", "-pk").first()
    assert acuse_portal is not None

    client.force_login(deleg)
    html_cto = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=contrato").content.decode()
    assert 'data-prueba="acuse-acceso-portal"' in html_cto and acuse_portal.folio in html_cto

    resp_pdf = client.get(reverse("nucleo:acuse", args=[acuse_portal.folio]))
    assert resp_pdf.status_code == 200 and _respuesta_bytes(resp_pdf).startswith(b"%PDF")

    envio = comprobaciones.registrar_envio(
        u_portal, exp, "aviso_termino", fecha_hecho=timezone.localdate(),
        descripcion="Concluimos la plantación en el predio.",
    )
    client.force_login(u_portal)
    html_antes = client.get(f"/portal/expediente/{exp.folio}/").content.decode()
    assert 'data-prueba="envio-revisado"' not in html_antes

    comprobaciones.marcar_revisada(deleg, envio)
    html_despues = client.get(f"/portal/expediente/{exp.folio}/").content.decode()
    assert 'data-prueba="envio-revisado"' in html_despues
    assert "Revisado por la Delegación" in html_despues
