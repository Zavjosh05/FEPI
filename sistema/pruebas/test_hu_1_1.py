"""HU-1.1 · Registro de la solicitud (criterios tomados de modelo.json)."""
import re
from html.parser import HTMLParser

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.urls import reverse

from nucleo.models import Ejercicio, Expediente, Municipio, Predio
from recepcion import servicios

from .conftest import historia

pytestmark = pytest.mark.django_db


def test_hu_1_1_criterios_y_necesidades_vienen_del_modelo(modelo, necesidades):
    hu = historia(modelo, "HU-1.1")
    assert hu["criterios"][0] == "Se genera un folio único para la solicitud."
    assert "acuse de recepción" in hu["criterios"][1] and "aviso de documentación faltante" in hu["criterios"][1]
    assert len(hu["criterios"]) == 3 and "trazabilidad" in hu["criterios"][2]
    assert "CC-DRF-01" in modelo["necesidad_a_funciones"] and "M1.1" in modelo["necesidad_a_funciones"]["CC-DRF-01"]
    assert "municipio que atiende la Delegación" in necesidades["CC-DRF-01"]["texto"]


def test_hu_1_1_genera_folio_unico(nueva_solicitud):
    """Criterio: se genera un folio único para la solicitud (programa, ejercicio, Delegación y consecutivo)."""
    from django.db import IntegrityError, transaction

    exps = [nueva_solicitud(nombre=f"Predio {i}") for i in range(3)]
    exps.append(nueva_solicitud(usuario="del_toluca", municipio="Toluca", nombre="Predio de Toluca"))
    folios = [e.folio for e in exps]
    assert len(set(folios)) == len(folios)
    assert all(f.startswith("CC-2026-AME-") for f in folios[:3]) and folios[3].startswith("CC-2026-TOL-")
    # El consecutivo es del programa y ejercicio: no se repite aunque cambie la Delegación.
    numeros = [int(f.rsplit("-", 1)[1]) for f in folios]
    assert numeros == sorted(numeros) and len(set(numeros)) == len(numeros)
    # La base de datos tampoco admite dos expedientes con el mismo folio.
    exps[1].folio = exps[0].folio
    with pytest.raises(IntegrityError), transaction.atomic():
        exps[1].save(update_fields=["folio"])


@pytest.mark.pdf_real
def test_hu_1_1_existe_solicitud_asociada_al_predio_con_acuse(nueva_solicitud, usuarios):
    """Regla del registro: la solicitud queda asociada al predio y se emite su acuse con fecha y hora de recepción."""
    exp = nueva_solicitud(nombre="Predio El Pino")
    assert exp.predio.nombre == "Predio El Pino" and exp.predio.folio.startswith("PRED-")
    assert exp.estado.clave == "recibida"
    assert exp.delegacion == usuarios["del_amecameca"].unidad
    acuse = exp.acuses.get(tipo="recepcion")
    assert acuse.folio.startswith("AC-")
    assert acuse.fecha_hora == exp.fecha_recepcion or abs((acuse.fecha_hora - exp.fecha_recepcion).total_seconds()) < 5
    contenido = acuse.archivo.open("rb").read()
    assert contenido.startswith(b"%PDF") and len(acuse.huella) == 64
    assert any("Fecha y hora de recepción" == r[0] for r in acuse.contenido["renglones"])
    assert exp.eventos.filter(tipo="registro", acuse=acuse).exists()


def test_hu_1_1_acuse_pdf_lleva_folio_fecha_y_hora(nueva_solicitud):
    exp = nueva_solicitud()
    acuse = exp.acuses.get(tipo="recepcion")
    renglones = dict(acuse.contenido["renglones"])
    assert renglones["Fecha y hora de recepción"] == servicios.fmt_fecha_hora(exp.fecha_recepcion)
    assert acuse.folio in acuse.archivo.name and acuse.archivo.name.endswith(".pdf")


def test_hu_1_1_predio_en_municipio_que_atiende_la_delegacion(nueva_solicitud):
    """Regla del registro (ROP CC 8.1.3): el predio está en un municipio que atiende la Delegación."""
    exp = nueva_solicitud(municipio="Tlalmanalco")
    assert exp.predio.municipio.delegacion == exp.delegacion


def test_hu_1_1_municipio_de_otra_delegacion_se_rechaza_y_dice_cual_corresponde(nueva_solicitud):
    antes = Expediente.objects.count()
    with pytest.raises(ValidationError) as e:
        nueva_solicitud(municipio="Toluca")
    assert "Delegación Regional Forestal Toluca" in str(e.value)
    assert Expediente.objects.count() == antes and not Predio.objects.filter(nombre="Predio de prueba").exists()


def test_hu_1_1_solo_la_delegacion_registra(cc, usuarios):
    datos = servicios.DatosSolicitud(
        ejercicio=cc, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="X",
        tipo_persona=cc.tipos_persona.first(), solicitante_nombre="Y", solicitante_tipo="fisica",
    )
    with pytest.raises(PermissionDenied):
        servicios.registrar_solicitud(usuarios["dir_drff"], datos)


def test_hu_1_1_programa_sin_reglas_no_recibe_solicitudes(catalogos, usuarios):
    """Los seis programas ya tienen reglas 2026; un ejercicio sin su archivo de reglas (2027) no recibe solicitudes."""
    from nucleo.models import Ejercicio, Programa

    sin_reglas = Ejercicio.objects.create(programa=Programa.objects.get(clave="PEG"), anio=2027)
    assert not sin_reglas.tiene_reglas
    datos = servicios.DatosSolicitud(
        ejercicio=sin_reglas, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="X",
        tipo_persona=None, solicitante_nombre="Y", solicitante_tipo="fisica",
    )
    with pytest.raises(ValidationError):
        servicios.registrar_solicitud(usuarios["del_amecameca"], datos)


@pytest.mark.parametrize("dia, mensaje", [("2026-01-20 10:00", "aún no empieza"), ("2027-01-04 10:00", "ya terminó")])
def test_hu_1_1_fuera_del_periodo_del_programa_no_se_reciben_solicitudes(cc, usuarios, dia, mensaje):
    """D-47: CC 2026 va del 27/01/2026 (publicación de la Convocatoria) al 31/12/2026; antes o después la ventanilla
    no registra solicitudes ni ofrece el programa."""
    from datetime import date

    from nucleo import reloj
    from recepcion.forms import RegistroSolicitudForm

    # Las fechas de las reglas (la batería las alarga si se corre después de 2026: ver conftest).
    cc.fecha_inicio, cc.fecha_fin = date(2026, 1, 27), date(2026, 12, 31)
    cc.save()
    datos = servicios.DatosSolicitud(
        ejercicio=cc, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="X",
        tipo_persona=cc.tipos_persona.get(clave="fisica"), modalidad=cc.modalidades.get(clave="reforestacion"),
        solicitante_nombre="Y", solicitante_tipo="fisica",
    )
    with reloj.en(dia):
        with pytest.raises(ValidationError, match=mensaje):
            servicios.registrar_solicitud(usuarios["del_amecameca"], datos)
        assert cc not in RegistroSolicitudForm().fields["ejercicio"].queryset
    with reloj.en("2026-01-27 09:00"):
        assert cc in RegistroSolicitudForm().fields["ejercicio"].queryset
        exp = servicios.registrar_solicitud(usuarios["del_amecameca"], datos)
        ayuda = RegistroSolicitudForm(initial={"ejercicio": cc.pk}).fields["ejercicio"].help_text
    assert exp.folio and "recibe solicitudes del 27/01/2026 al 31/12/2026" in ayuda


def test_hu_1_1_la_entrada_muestra_el_periodo_de_cada_programa(client, cc):
    """D-47: la pantalla de entrada muestra del inicio al fin de cada programa y marca los que no están en vigor."""
    from datetime import date

    from nucleo import reloj

    cc.fecha_inicio, cc.fecha_fin = date(2026, 1, 27), date(2026, 12, 31)
    cc.save()
    with reloj.en("2026-06-01 10:00"):
        pagina = client.get("/entrar/").content.decode()
    assert 'data-prueba="programa-CC"' in pagina and 'data-prueba="programa-PEG"' in pagina
    assert "27/01–31/12/2026" in pagina and "27/01–31/12/2026 · concluido" not in pagina
    with reloj.en("2027-01-04 10:00"):
        pagina = client.get("/entrar/").content.decode()
    assert "27/01–31/12/2026 · concluido" in pagina


def test_hu_1_1_predio_ya_registrado_conserva_su_folio(nueva_solicitud, cc, usuarios):
    primero = nueva_solicitud()
    datos = servicios.DatosSolicitud(
        ejercicio=cc, municipio=primero.predio.municipio, nombre_predio="", tipo_persona=primero.tipo_persona,
        modalidad=primero.modalidad, solicitante_nombre="", solicitante_tipo="fisica",
        predio_existente=primero.predio, es_refrendo=True,
    )
    segundo = servicios.registrar_solicitud(usuarios["del_amecameca"], datos)
    assert segundo.predio == primero.predio and segundo.folio != primero.folio


def test_hu_1_1_pantalla_de_registro(client, cc, contrasena, pdf):
    """Ventanilla integrada: valida formato completo (FO-PB-501-A + FO-PB-502) y documentos obligatorios/faltantes."""
    from django.utils import timezone

    client.login(username="del_amecameca", password=contrasena)
    form = client.get("/recepcion/registrar/")
    assert form.status_code == 200 and "Registro de la solicitud" in form.content.decode()
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    hoy_iso = timezone.localdate().isoformat()
    datos = {
        "ejercicio": cc.pk, "tipo_persona": tp.pk, "modalidad": mod.pk,
        "municipio": Municipio.objects.get(nombre="Toluca").pk, "nombre_predio": "Predio Web",
        "localidad": "San Pedro Nexapa", "superficie_solicitada_ha": "5", "solicitante_nombre": "Persona Web",
        "curp": "PEWA850415HMCRRN07", "telefono": "5979781020", "correo": "persona.web@example.com",
        "calidad_juridica": "propietario", "grupo_prioritario": "ninguno",
        "seg_ben_nombre": "Elena", "seg_ben_primer_apellido": "Web",
        "f502_nombres": "Persona", "f502_primer_apellido": "Web", "f502_sin_segundo_apellido": "on",
        "f502_fecha_nacimiento": "1985-04-15", "f502_sexo": "H", "f502_estado_civil": "soltero",
        "f502_grado_estudios": "bachillerato", "f502_entidad_nacimiento": "MC", "f502_nacionalidad": "Mexicana",
        "f502_tipo_identificacion": "INE", "f502_folio_identificacion": "INE123456",
        "f502_sin_telefono_fijo": "on", "f502_telefono_celular": "5979781020",
        "f502_correo": "persona.web@example.com", "f502_sin_red_social": "on",
        "f502_dom_calle": "Juárez", "f502_dom_num_ext": "12", "f502_sin_num_int": "on",
        "f502_dom_entre_calle": "Hidalgo", "f502_dom_y_calle": "Morelos", "f502_dom_referencia": "Frente a la plaza",
        "f502_dom_colonia": "Centro", "f502_dom_localidad": "Ayapango", "f502_dom_municipio": "Ayapango",
        "f502_dom_entidad": "Estado de México", "f502_dom_cp": "56900",
        "f502_aviso_privacidad": "on",
        "din_pmf_vigente": "no", "din_predio_certificado": "no",
        "din_sup_reforestacion_ha": "5", "din_anio_establecimiento": "2020",
        "declaratoria_aceptada": "on",
    }
    # Municipio de otra Delegación: rechazado
    r = client.post("/recepcion/registrar/", datos)
    assert r.status_code == 200 and "Delegación Regional Forestal Toluca" in r.content.decode()
    # Municipio correcto pero sin marcar ni adjuntar documentos: rechazado
    datos["municipio"] = Municipio.objects.get(nombre="Ayapango").pk
    r = client.post("/recepcion/registrar/", datos)
    assert r.status_code == 200 and not Expediente.objects.filter(predio__nombre="Predio Web").exists()
    # Adjuntando todos los documentos obligatorios del programa CC (con fecha vigente en CC-REQ-07): registra con acuse sellado
    for req in servicios.requisitos_aplicables(cc, tp, mod):
        if req.es_condicional:
            datos[f"doc_estado_{req.clave}"] = "no_aplica"
        else:
            datos[f"doc_estado_{req.clave}"] = "entregado"
            if req.requiere_documento:
                datos[f"doc_archivo_{req.clave}"] = pdf(f"{req.clave}.pdf")
            if req.clave == "CC-REQ-07":
                datos[f"doc_fecha_{req.clave}"] = hoy_iso
    r = client.post("/recepcion/registrar/", datos)
    assert r.status_code == 302
    exp = Expediente.objects.get(predio__nombre="Predio Web")
    acuse = exp.acuses.get(tipo="recepcion")
    assert acuse.firmado_electronicamente and acuse.sello_digital
    assert client.get(f"/acuses/{acuse.folio}/imprimir/").status_code == 200
    assert client.get(f"/acuses/verificar/{acuse.folio}/").status_code == 200


def test_hu_1_1_trazabilidad(nueva_solicitud, usuarios):
    """Criterio 3: el alta de la solicitud, del predio y de la persona queda en la base de datos con quién la hizo."""
    from nucleo.trazabilidad import historial_expediente

    exp = nueva_solicitud(nombre="Predio Trazable")
    del_ame = usuarios["del_amecameca"]
    assert exp.history.get(history_type="+").history_user == del_ame
    assert exp.predio.history.get(history_type="+").history_user == del_ame
    assert exp.solicitante.history.get(history_type="+").history_user == del_ame
    filas = historial_expediente(exp)
    alta = next(f for f in filas if f["registro"] == "Expediente" and f["tipo"] == "Alta")
    assert alta["usuario"] == del_ame and any(c["despues"] == exp.folio for c in alta["cambios"])


def _docs_con_un_faltante(cc, tp, mod, pdf, clave=None):
    from django.utils import timezone
    from recepcion.models import EstadoRevision

    docs = {}
    omitido = None
    for req in servicios.requisitos_aplicables(cc, tp, mod):
        if req.es_condicional:
            docs[req.clave] = {"estado": EstadoRevision.NO_APLICA}
        elif omitido is None and req.requiere_documento and (clave is None or req.clave == clave):
            omitido = req.clave
            docs[req.clave] = {"estado": EstadoRevision.FALTANTE, "observaciones": "Pendiente de original"}
        else:
            docs[req.clave] = {
                "estado": EstadoRevision.ENTREGADO,
                "archivo": pdf(f"{req.clave}.pdf") if req.requiere_documento else None,
                "fecha_documento": timezone.localdate() if req.clave == "CC-REQ-07" else None,
            }
    return docs, omitido


@pytest.mark.parametrize("entrega", ["antes_de_cita", "con_cita", "tras_visita", "fuera_de_plazo"])
def test_hu_1_1_acuse_independiente_de_visita(cc, usuarios, nueva_solicitud, pdf, entrega):
    from datetime import timedelta
    from decimal import Decimal
    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.utils import timezone
    from nucleo import reloj
    from nucleo.demo import cuadro_en_municipio
    from nucleo.models import Tecnico
    from recepcion import campo
    from recepcion.models import EstadoRevision
    from .ayudantes_campo import respuestas_campo
    from .test_hu_8_6 import _png_valido

    deleg = usuarios["del_amecameca"]
    tecnico = Tecnico.objects.get(usuario=usuarios["tec_amecameca"])
    with reloj.en("2026-02-16 10:00") as rel:
        docs, clave = _docs_con_un_faltante(cc, cc.tipos_persona.get(clave="fisica"),
                                           cc.modalidades.get(clave="reforestacion"), pdf, "CC-REQ-10")
        assert clave == "CC-REQ-10"
        exp = nueva_solicitud(superficie_solicitada_ha=Decimal("5"), localidad="Amecameca",
                              correo="prueba@example.com", documentos_registro=docs, exigir_documentos=True)
        assert exp.acuses.filter(tipo="aviso_faltantes_ventanilla").count() == 1
        assert not exp.acuses.filter(tipo="recepcion").exists()
        geom = cuadro_en_municipio(exp.predio.municipio, 5)
        servicios.subir_terreno_declarado(deleg, exp, SimpleUploadedFile("terreno.geojson", geom.geojson.encode()))
        limite, _ = servicios._limite_faltantes_ventanilla(exp)
        assert limite > timezone.localdate()
        dia = limite + timedelta(days=int(entrega == "fuera_de_plazo"))

        def completar():
            rel.ir_a(f"{dia} 12:00")
            rev = exp.revisiones.get(requisito__clave=clave)
            servicios.revisar_requisito(deleg, rev, EstadoRevision.ENTREGADO, archivo=pdf("complemento.pdf"))
            servicios.revisar_requisito(deleg, rev, EstadoRevision.ENTREGADO)
            esperado = int(dia <= limite)
            assert exp.acuses.filter(tipo="recepcion").count() == esperado
            assert exp.eventos.filter(tipo="acuse_recepcion").count() == esperado

        if entrega == "antes_de_cita":
            completar()
        visita = campo.programar_visita(deleg, exp, tecnico=tecnico, fecha=timezone.localdate(), lugar="Cabecera")
        exp.refresh_from_db()
        assert exp.estado.clave == "visita_programada"
        if entrega == "con_cita":
            completar()
        datos = respuestas_campo(exp)
        campo.cerrar_visita_campo(
            tecnico.usuario, visita, fecha_realizada=timezone.localdate(), geom=geom, fotos=[_png_valido()],
            confirmaciones={k[5:]: v for k, v in datos.items() if k.startswith("conf-")},
            densidad_pct=datos.get("densidad_pct"), edad_estimada_anios=datos.get("edad_estimada_anios"),
            tipo_cobertura=datos.get("tipo_cobertura"),
        )
        exp.refresh_from_db()
        if entrega in ("tras_visita", "fuera_de_plazo"):
            completar()
        if dia > limite:
            with pytest.raises(ValidationError, match="acuse de recepción"):
                servicios.enviar_a_direccion(deleg, exp)
            assert not exp.acuses.filter(tipo="envio_direccion").exists()
        else:
            servicios.enviar_a_direccion(deleg, exp)
            assert exp.acuses.filter(tipo="recepcion").count() == 1


def test_hu_1_1_aviso_faltantes_no_envia_correo_si_falla_la_transaccion(
        cc, usuarios, pdf, mailoutbox, monkeypatch, django_capture_on_commit_callbacks):
    """X-01 y criterio 2 (R-1): el correo se programa con transaction.on_commit; si falla la transacción
    después de registrar el envío (por ejemplo al escribir el evento), no se manda ningún correo ni queda folio."""
    from decimal import Decimal
    from nucleo.models import Evento, Notificacion

    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    docs, _ = _docs_con_un_faltante(cc, tp, mod, pdf)

    def _fallar_tras_aviso(*args, **kwargs):
        raise RuntimeError("Fallo simulado al cerrar la transacción de registro")

    monkeypatch.setattr(Evento, "registrar", classmethod(lambda cls, *a, **k: _fallar_tras_aviso()))
    mailoutbox.clear()
    with pytest.raises(RuntimeError, match="Fallo simulado"):
        with django_capture_on_commit_callbacks(execute=True):
            servicios.registrar_solicitud(usuarios["del_amecameca"], servicios.DatosSolicitud(
                ejercicio=cc, municipio=Municipio.objects.get(nombre="Amecameca"),
                nombre_predio="Predio Rollback Correo", tipo_persona=tp, modalidad=mod,
                solicitante_nombre="Persona Rollback", solicitante_tipo="fisica",
                localidad="Amecameca", superficie_solicitada_ha=Decimal("5"),
                correo="rollback@example.com", documentos_registro=docs, exigir_documentos=True,
            ))
    assert len(mailoutbox) == 0
    assert not Expediente.objects.filter(predio__nombre="Predio Rollback Correo").exists()
    assert Notificacion.objects.count() == 0


def test_hu_1_1_criterio_r1_acuse_solo_completo_y_correo_fuera_de_transaccion(
        transactional_db, pdf, mailoutbox, monkeypatch):
    """X-01 y X-02 (criterio 2 de HU-1.1): el correo de aviso se despacha fuera de transaction.atomic()
    (connection.in_atomic_block es False) con su fecha límite, registra Notificacion(medio='correo'), no emite
    acuse de recepción mientras haya faltantes y sí lo emite al completar el requisito."""
    from decimal import Decimal
    from django.core.mail import EmailMessage
    from django.db import connection
    from django.utils import timezone
    from nucleo.models import Ejercicio, MedioNotificacion, Notificacion, Usuario
    from pruebas.conftest import asegurar_catalogos
    from recepcion.models import EstadoRevision

    asegurar_catalogos()
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    del_ame = Usuario.objects.get(username="del_amecameca")
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    docs, omitido = _docs_con_un_faltante(cc, tp, mod, pdf)

    estados_atomicos = []
    send_orig = EmailMessage.send

    def _espiar_send(self, *args, **kwargs):
        estados_atomicos.append(connection.in_atomic_block)
        return send_orig(self, *args, **kwargs)

    monkeypatch.setattr(EmailMessage, "send", _espiar_send)
    mailoutbox.clear()
    exp = servicios.registrar_solicitud(del_ame, servicios.DatosSolicitud(
        ejercicio=cc, municipio=Municipio.objects.get(nombre="Amecameca"),
        nombre_predio="Predio Commit Correo", tipo_persona=tp, modalidad=mod,
        solicitante_nombre="Persona Commit", solicitante_tipo="fisica",
        localidad="Amecameca", superficie_solicitada_ha=Decimal("5"),
        correo="commit@example.com", documentos_registro=docs, exigir_documentos=True,
    ))
    assert estados_atomicos == [False]
    assert len(mailoutbox) == 1 and mailoutbox[0].to == ["commit@example.com"]
    assert "Fecha límite para presentar faltantes:" in mailoutbox[0].body
    assert exp._correo_aviso_enviado is True
    assert not exp.acuses.filter(tipo="recepcion").exists()
    aviso = exp.acuses.get(tipo="aviso_faltantes_ventanilla")
    notif = Notificacion.objects.get(expediente=exp, acuse_envio=aviso)
    assert notif.medio == MedioNotificacion.CORREO and notif.notificada is True
    # Al completar el requisito faltante en plazo se emite el acuse de recepción
    rev_falt = exp.revisiones.get(requisito__clave=omitido)
    servicios.revisar_requisito(
        del_ame, rev_falt, EstadoRevision.ENTREGADO,
        archivo=pdf("subsanado_r1.pdf"), fecha_documento=timezone.localdate(),
    )
    assert exp.acuses.filter(tipo="recepcion").exists()


def test_hu_1_1_aviso_faltantes_on_commit_robusto_si_falla_notificacion(
        transactional_db, pdf, mailoutbox, monkeypatch):
    """Y-02: on_commit(..., robust=True) y manejo de errores al guardar Notificacion impiden que un fallo
    posterior al commit del registro se muestre como error al registrar la solicitud."""
    from decimal import Decimal
    from nucleo.models import Ejercicio, Notificacion, Usuario
    from pruebas.conftest import asegurar_catalogos

    asegurar_catalogos()
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    del_ame = Usuario.objects.get(username="del_amecameca")
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    docs, _ = _docs_con_un_faltante(cc, tp, mod, pdf)

    def _fallar_notificacion(*args, **kwargs):
        raise RuntimeError("Error transitorio al escribir Notificacion")

    monkeypatch.setattr(Notificacion.objects, "create", _fallar_notificacion)
    mailoutbox.clear()
    exp = servicios.registrar_solicitud(del_ame, servicios.DatosSolicitud(
        ejercicio=cc, municipio=Municipio.objects.get(nombre="Amecameca"),
        nombre_predio="Predio Robusto OnCommit", tipo_persona=tp, modalidad=mod,
        solicitante_nombre="Persona Robusta", solicitante_tipo="fisica",
        localidad="Amecameca", superficie_solicitada_ha=Decimal("5"),
        correo="robusto@example.com", documentos_registro=docs, exigir_documentos=True,
    ))
    assert Expediente.objects.filter(pk=exp.pk).exists()
    assert exp.acuses.filter(tipo="aviso_faltantes_ventanilla").exists()
    assert len(mailoutbox) == 1 and exp._correo_aviso_enviado is True


def test_hu_1_1_registro_ajax_devuelve_errores_json_y_registra_al_corregir(cc, usuarios, client, pdf):
    """P-47: cuando el formulario de registro se envía con cabecera X-Registro-Ajax=1, un error de
    validación (municipio ajeno o certificado e.firma autofirmado) responde HTTP 422 JSON sin recargar
    la página (conservando los archivos en el navegador), y al corregir responde JSON con redirección."""
    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.urls import reverse
    from django.utils import timezone
    from nucleo import firma_electronica
    from recepcion import formularios_dinamicos

    client.force_login(usuarios["del_amecameca"])
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    mun_toluca = Municipio.objects.get(nombre="Toluca")
    mun_ameca = Municipio.objects.get(nombre="Amecameca")
    hoy_iso = timezone.localdate().isoformat()

    def _payload(municipio, *, firma_cer=None, firma_key=None, firma_pass=""):
        datos = {
            "ejercicio": str(cc.pk),
            "tipo_persona": str(tp.pk),
            "modalidad": str(mod.pk),
            "calidad_juridica": "propietario",
            "grupo_prioritario": "ninguno",
            "solicitante_nombre": "Teresa Aguilar Montiel",
            "curp": "AUMT750210MMCGNR08",
            "telefono": "5979781122",
            "correo": "teresa.ajax@example.com",
            "seg_ben_nombre": "Carlos",
            "seg_ben_primer_apellido": "Aguilar",
            "f502_nombres": "Teresa",
            "f502_primer_apellido": "Aguilar",
            "f502_segundo_apellido": "Montiel",
            "f502_fecha_nacimiento": "1975-02-10",
            "f502_sexo": "M",
            "f502_estado_civil": "casado",
            "f502_grado_estudios": "bachillerato",
            "f502_entidad_nacimiento": "MC",
            "f502_tipo_identificacion": "INE",
            "f502_folio_identificacion": "INE-750210",
            "f502_nacionalidad": "Mexicana",
            "f502_sin_telefono_fijo": "on",
            "f502_telefono_celular": "5979781122",
            "f502_correo": "teresa.ajax@example.com",
            "f502_sin_red_social": "on",
            "f502_dom_calle": "Hidalgo",
            "f502_dom_num_ext": "14",
            "f502_sin_num_int": "on",
            "f502_dom_entre_calle": "Juárez",
            "f502_dom_y_calle": "Morelos",
            "f502_dom_referencia": "Junto al parque",
            "f502_dom_colonia": "Centro",
            "f502_dom_localidad": "Amecameca",
            "f502_dom_municipio": "Amecameca",
            "f502_dom_entidad": "Estado de México",
            "f502_dom_cp": "56900",
            "f502_aviso_privacidad": "on",
            "municipio": str(municipio.pk),
            "nombre_predio": "Predio Registro AJAX",
            "localidad": "Amecameca Centro",
            "superficie_solicitada_ha": "4.5",
            "din_pmf_vigente": "no",
            "din_predio_certificado": "no",
            "din_sup_reforestacion_ha": "4.5",
            "din_anio_establecimiento": "2020",
            "declaratoria_aceptada": "on",
        }
        for req in servicios.requisitos_aplicables(cc, tp, mod):
            oblig = formularios_dinamicos.es_requisito_obligatorio_en_registro(cc, req)
            if oblig:
                datos[f"doc_estado_{req.clave}"] = "entregado"
                if req.requiere_documento:
                    datos[f"doc_archivo_{req.clave}"] = pdf(f"{req.clave}.pdf")
                if formularios_dinamicos.requisito_tiene_vigencia(cc, req):
                    datos[f"doc_fecha_{req.clave}"] = hoy_iso
            elif req.es_condicional:
                datos[f"doc_estado_{req.clave}"] = "no_aplica"
        if firma_cer is not None:
            datos["firma_cer"] = firma_cer
        if firma_key is not None:
            datos["firma_key"] = firma_key
        if firma_pass:
            datos["firma_contrasena"] = firma_pass
        return datos

    url = reverse("recepcion:registrar")
    antes = Expediente.objects.count()

    # 1. Error en campo (municipio de otra Delegación) -> 422 JSON con field_errors["municipio"]
    r_mun = client.post(url, _payload(mun_toluca), HTTP_X_REGISTRO_AJAX="1")
    assert r_mun.status_code == 422
    j_mun = r_mun.json()
    assert j_mun["ok"] is False
    assert any("Delegación Regional Forestal Toluca" in m for m in j_mun["field_errors"].get("municipio", []))
    assert Expediente.objects.count() == antes

    # 2. Error general (certificado X.509 autofirmado) -> 422 JSON con non_field_errors
    cer_auto, key_auto, _ = firma_electronica.generar_efirma_prueba(
        nombre="LAURA MENDOZA RUIZ", rfc="MERL820418AB1", contrasena="ClaveAuto123", autofirmado=True,
    )
    r_auto = client.post(
        url,
        _payload(
            mun_ameca,
            firma_cer=SimpleUploadedFile("autofirmado.cer", cer_auto),
            firma_key=SimpleUploadedFile("autofirmado.key", key_auto),
            firma_pass="ClaveAuto123",
        ),
        HTTP_X_REGISTRO_AJAX="1",
    )
    assert r_auto.status_code == 422
    j_auto = r_auto.json()
    assert j_auto["ok"] is False
    assert any("autofirmado" in m for m in j_auto["non_field_errors"]), j_auto
    assert Expediente.objects.count() == antes

    # 3. Corregido sin e.firma autofirmada -> 200 JSON con redirect_url y expediente creado
    r_ok = client.post(url, _payload(mun_ameca), HTTP_X_REGISTRO_AJAX="1")
    assert r_ok.status_code == 200, r_ok.json()
    j_ok = r_ok.json()
    assert j_ok["ok"] is True
    assert j_ok["redirect_url"].endswith(f"/recepcion/expediente/{j_ok['folio']}/")
    exp = Expediente.objects.get(folio=j_ok["folio"])
    assert exp.acuses.filter(tipo="recepcion").exists()



def test_hu_1_1_la_pantalla_de_registro_dice_quien_debe_firmar_con_efirma(client, cc, contrasena):
    """En el bloque de e.firma se muestra el nombre y el RFC/CURP de quien debe firmar el acuse (la persona servidora
    pública que registra), y la contraseña de la llave no la rellena el navegador con la del inicio de sesión."""
    client.login(username="del_amecameca", password=contrasena)
    html = client.get("/recepcion/registrar/").content.decode()
    assert 'data-prueba="firmante-esperado"' in html
    bloque = html.split('data-prueba="firmante-esperado"', 1)[1].split("</div>", 1)[0]
    assert "Debe firmar:" in bloque and "Laura Mendoza Ruiz" in bloque and "RFC MERL820418AB1" in bloque
    assert 'id="id_firma_contrasena" autocomplete="new-password"' in html


def test_hu_1_1_el_error_de_efirma_ajena_dice_quien_debe_firmar():
    """Si el certificado es de otra persona, el aviso nombra al titular del certificado y a quien debe firmar."""
    from django.core.exceptions import ValidationError

    from nucleo import firma_electronica

    datos_cert = {"titular": "CARLOS ALBERTO MENDOZA SOTO", "rfc": "MESC8406204A1", "curp": ""}
    esperado = [{"nombre": "Laura Mendoza Ruiz", "rfc": "MERL820418AB1", "curp": "MERL820418MMCNDR03"}]
    with pytest.raises(ValidationError) as err:
        firma_electronica.validar_identidad_firmante(datos_cert, esperado, "el servidor público que emite el acuse")
    texto = " ".join(err.value.messages)
    assert "CARLOS ALBERTO MENDOZA SOTO" in texto
    assert "no coincide con el servidor público" in texto
    assert "Debe firmar: Laura Mendoza Ruiz (RFC MERL820418AB1 · CURP MERL820418MMCNDR03)" in texto


@pytest.mark.django_db
def test_hu_1_1_un_solo_folio_visible(client, nueva_solicitud, usuarios):
    """Paso 03 (DEC-1): ninguna pantalla ni PDF muestra PRED-; solo se muestra y busca el folio de solicitud."""
    from django.urls import reverse

    exp = nueva_solicitud(nombre="Predio Un Solo Folio")
    assert exp.predio.folio.startswith("PRED-")  # se conserva internamente en BD

    client.force_login(usuarios["del_amecameca"])
    # 1. Expediente y pestaña Solicitud no muestran PRED-
    html_exp = client.get(reverse("recepcion:expediente", args=[exp.folio])).content.decode()
    assert exp.folio in html_exp
    assert "PRED-" not in html_exp

    # 2. Acuse (impresión y PDF) no muestra PRED- y rotula «Folio del acuse» junto al folio de solicitud
    acuse = exp.acuses.first()
    html_imp = client.get(reverse("nucleo:acuse_imprimir", args=[acuse.folio])).content.decode()
    assert exp.folio in html_imp
    assert "Folio del acuse" in html_imp
    assert "PRED-" not in html_imp
    pdf_bytes = b"".join(client.get(reverse("nucleo:acuse", args=[acuse.folio])).streaming_content)
    assert b"PRED-" not in pdf_bytes

    # 3. Búsqueda en bandeja: encuentra por folio de solicitud, NO por predio.folio
    b_sol = client.get(reverse("nucleo:bandeja"), {"alcance": "todos", "q": exp.folio}).content.decode()
    assert exp.folio in b_sol
    b_pred = client.get(reverse("nucleo:bandeja"), {"alcance": "todos", "q": exp.predio.folio}).content.decode()
    assert exp.folio not in b_pred

    # 4. Consulta pública en portal con folio de solicitud y código no muestra PRED-
    from portal.cuentas import dar_acceso
    codigo = dar_acceso(usuarios["del_amecameca"], exp)["codigo_consulta"]
    client.logout()
    r_portal = client.post(reverse("portal:consulta"), {
        "folio": exp.folio,
        "codigo": codigo,
    }, follow=True)
    assert r_portal.status_code == 200
    html_portal = r_portal.content.decode()
    assert exp.folio in html_portal
    assert "PRED-" not in html_portal


@pytest.mark.django_db
def test_hu_1_1_municipio_de_otra_delegacion_no_se_registra(client, usuarios, nueva_solicitud):
    """Paso 04 (Punto 6): municipio de otra Delegación muestra nombre, dirección, teléfono y bloquea el registro."""
    from django.core.exceptions import ValidationError
    from django.urls import reverse

    amecameca = Municipio.objects.select_related("delegacion").get(nombre="Amecameca")
    # 1. Servicio rechaza con nombre, domicilio y teléfono de la Delegación que corresponde
    with pytest.raises(ValidationError) as err:
        nueva_solicitud(usuario="del_toluca", municipio="Amecameca", nombre="Predio Ajeno")
    msg = " ".join(err.value.messages)
    assert "Delegación Regional Forestal Amecameca" in msg
    assert "722 878 9914" in msg
    assert "Plaza de la Constitución" in msg

    # 2. Fragmento HTMX al elegir municipio devuelve dirección, teléfono y marca data-corresponde="0"
    client.force_login(usuarios["del_toluca"])
    html = client.get(reverse("recepcion:delegacion_municipio"), {"municipio": amecameca.pk}).content.decode()
    assert 'data-corresponde="0"' in html
    assert "Delegación Regional Forestal Amecameca" in html
    assert "722 878 9914" in html
    assert "Plaza de la Constitución" in html

    # 3. Los 125 municipios del Estado de México tienen Delegación asignada y las 9 Delegaciones tienen domicilio
    assert Municipio.objects.count() == 125
    assert Municipio.objects.filter(delegacion__isnull=True).count() == 0
    from nucleo.models import TipoUnidad, Unidad
    dels = Unidad.objects.filter(tipo=TipoUnidad.DELEGACION)
    assert dels.count() == 9
    assert all(bool(d.domicilio) for d in dels)


@pytest.mark.django_db
def test_hu_1_1_poligono_fuera_de_la_delegacion(nueva_solicitud, usuarios):
    """Paso 04 (Punto 6): un polígono ubicado en un municipio de otra Delegación se rechaza indicando cuál corresponde."""
    from django.core.exceptions import ValidationError
    from django.utils import timezone
    from nucleo.demo import cuadro_en_municipio
    from recepcion import geometria, servicios

    exp = nueva_solicitud(usuario="del_amecameca", municipio="Amecameca", nombre="Predio Jurisdiccion")
    toluca = Municipio.objects.get(nombre="Toluca")
    pol_toluca = cuadro_en_municipio(toluca, 5)

    with pytest.raises(ValidationError) as err:
        geometria.validar_ubicacion_delegacion(pol_toluca, exp.predio.municipio)
    msg = " ".join(err.value.messages)
    assert "Toluca" in msg
    assert "Delegación Regional Forestal Toluca" in msg

    with pytest.raises(ValidationError) as err2:
        servicios.registrar_poligono(
            usuarios["del_amecameca"], exp, pol_toluca, "dibujo", "delegacion", "Brigada", timezone.localdate(),
        )
    assert "Delegación Regional Forestal Toluca" in " ".join(err2.value.messages)


@pytest.mark.django_db
def test_hu_1_1_numero_interior_opcional(client, cc, usuarios):
    """Paso 08 (DEC-2): el número interior es opcional, sin asterisco ni casilla «No tiene», valida longitud/caracteres."""
    from datetime import date
    from decimal import Decimal
    from recepcion import formularios_dinamicos

    client.force_login(usuarios["del_amecameca"])
    html = client.get("/recepcion/registrar/").content.decode()
    assert "Núm. interior *" not in html
    assert "f502_sin_num_int" not in html

    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    datos_ok = {
        "grupo_prioritario": "ninguno",
        "declaratoria_aceptada": True,
        "fo_pb_502": {
            "nombre": "Laura", "primer_apellido": "Pérez", "sin_segundo_apellido": True,
            "curp": "PELA850412MMCRLN01", "fecha_nacimiento": "1985-04-12", "sexo": "M",
            "entidad_nacimiento": "Estado de México", "grado_estudios": "bachillerato",
            "tipo_identificacion": "INE", "num_identificacion": "1234567890123",
            "telefono_celular": "5512345678", "sin_telefono_fijo": True, "sin_red_social": True,
            "correo": "laura@example.com", "dom_calle": "Av. Hidalgo", "dom_num_ext": "12",
            "dom_num_int": "",
            "dom_entre_calle": "Morelos", "dom_y_calle": "Juárez", "dom_referencia": "Frente a plaza",
            "dom_colonia": "Centro", "dom_localidad": "Amecameca", "dom_municipio": "Amecameca",
            "dom_entidad": "Estado de México", "dom_cp": "56900", "aviso_privacidad_aceptado": True,
        },
        "dinamicos": {"pmf_vigente": "no", "predio_certificado": "no", "sup_reforestacion_ha": "5", "anio_establecimiento": "2020"},
    }
    errores_ok = formularios_dinamicos.validar_datos_solicitud(
        cc, tp, mod, Decimal("5"), datos_ok, curp="PELA850412MMCRLN01",
        correo="laura@example.com", telefono="5512345678", fecha_referencia=date(2026, 3, 1), estricto=True,
    )
    assert not any("interior" in e.lower() for e in errores_ok)

    # Número interior demasiado largo (>30) sí falla
    datos_ok["fo_pb_502"]["dom_num_int"] = "A" * 35
    errores_largo = formularios_dinamicos.validar_datos_solicitud(
        cc, tp, mod, Decimal("5"), datos_ok, curp="PELA850412MMCRLN01",
        correo="laura@example.com", telefono="5512345678", fecha_referencia=date(2026, 3, 1), estricto=True,
    )
    assert any("interior" in e.lower() and "30" in e for e in errores_largo)


@pytest.mark.django_db
def test_hu_1_1_fo_pb_502_imprime_sn(client, nueva_solicitud, usuarios, monkeypatch):
    """Paso 08 (DEC-2): si número interior va vacío, el FO-PB-502 generado imprime «S/N»."""
    from django.urls import reverse
    from nucleo import acuses

    exp = nueva_solicitud(
        nombre="Predio Sin Num Int",
        datos_solicitud={"fo_pb_502": {"dom_calle": "Av. Juárez", "dom_num_ext": "10", "dom_num_int": "", "dom_cp": "56900"}},
    )
    html_capturado = []
    pdf_original = acuses._pdf

    def _envolver_pdf(html):
        html_capturado.append(html)
        return pdf_original(html)

    monkeypatch.setattr(acuses, "_pdf", _envolver_pdf)
    client.force_login(usuarios["del_amecameca"])
    resp = client.get(reverse("recepcion:fo_pb_502_pdf", args=[exp.folio]))
    assert resp.status_code == 200
    assert resp["Content-Type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF")
    assert html_capturado and "S/N" in html_capturado[0]


@pytest.mark.django_db
def test_hu_1_1_varios_grupos(client, cc, usuarios):
    """Paso 09 (Punto 3): se pueden elegir varios grupos prioritarios a la vez (catálogo de 7 en FO-PB-501-A)."""
    from datetime import date
    from decimal import Decimal
    from recepcion import formularios_dinamicos

    grupos_a = formularios_dinamicos.grupos_prioritarios_para(cc)
    assert len(grupos_a) == 7
    dos = [g["clave"] for g in grupos_a if g["clave"] != "ninguno"][:2]

    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    errores = formularios_dinamicos.validar_datos_solicitud(
        cc, tp, mod, Decimal("5"), {"grupos_prioritarios": dos}, estricto=False, fecha_referencia=date(2026, 3, 1),
    )
    assert not any("grupo prioritario" in e.lower() for e in errores)

    client.force_login(usuarios["del_amecameca"])
    html = client.get("/recepcion/registrar/").content.decode()
    assert 'data-prueba="chips-grupos-prioritarios"' in html
    assert 'name="grupos_prioritarios"' in html


@pytest.mark.django_db
def test_hu_1_1_ninguno_es_excluyente(cc):
    """Paso 09 (Punto 3): «Ninguno» no puede combinarse con otro grupo prioritario y exige al menos uno."""
    from datetime import date
    from decimal import Decimal
    from recepcion import formularios_dinamicos

    grupos_a = formularios_dinamicos.grupos_prioritarios_para(cc)
    otro = next(g["clave"] for g in grupos_a if g["clave"] != "ninguno")
    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")

    errs = formularios_dinamicos.validar_datos_solicitud(
        cc, tp, mod, Decimal("5"), {"grupos_prioritarios": ["ninguno", otro]}, estricto=False, fecha_referencia=date(2026, 3, 1),
    )
    assert any("excluyente" in e.lower() for e in errs)

    errs_vacio = formularios_dinamicos.validar_datos_solicitud(
        cc, tp, mod, Decimal("5"), {"grupos_prioritarios": []}, estricto=True, fecha_referencia=date(2026, 3, 1),
    )
    assert any("al menos una opción en grupos prioritarios" in e.lower() for e in errs_vacio)


@pytest.mark.django_db
def test_hu_1_1_grupos_del_formato_b(catalogos):
    """Paso 09 (Punto 3): FO-PB-501-B (MFS) tiene 8 opciones con cuidadoras y privadas de libertad separadas."""
    from datetime import date
    from decimal import Decimal
    from nucleo.models import Ejercicio
    from recepcion import formularios_dinamicos

    mfs = Ejercicio.objects.get(programa__clave="MFS", anio=2026)
    grupos_b = formularios_dinamicos.grupos_prioritarios_para(mfs)
    assert len(grupos_b) == 8
    claves_b = [g["clave"] for g in grupos_b]
    etiquetas_b = " | ".join(g["etiqueta"].lower() for g in grupos_b)
    assert "cuidadoras" in etiquetas_b and "privadas de su libertad" in etiquetas_b

    tp = mfs.tipos_persona.get(clave="nucleo_agrario")
    mod = mfs.modalidades.filter(seleccionable=True).first()
    dos_b = [c for c in claves_b if c != "ninguno"][-2:]
    errs = formularios_dinamicos.validar_datos_solicitud(
        mfs, tp, mod, Decimal("120"), {"grupos_prioritarios": dos_b}, estricto=False, fecha_referencia=date(2026, 3, 1),
    )
    assert not any("grupo prioritario" in e.lower() for e in errs)


@pytest.mark.django_db
def test_hu_1_1_superficie_menor_al_minimo_cc(client, cc, usuarios):
    """Paso 11 (Punto 7): CC exige mínimo 1 ha (0.8 ha se rechaza con numeral) y la pantalla muestra min dinámico."""
    from datetime import date
    from decimal import Decimal
    from recepcion import formularios_dinamicos

    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    errs = formularios_dinamicos.validar_datos_solicitud(
        cc, tp, mod, Decimal("0.8"), {"grupos_prioritarios": ["ninguno"]}, estricto=False, fecha_referencia=date(2026, 3, 1),
    )
    assert any("fuera del rango" in e.lower() and "8.1.1.1" in e for e in errs)

    client.force_login(usuarios["del_amecameca"])
    html = client.get("/recepcion/registrar/").content.decode()
    assert 'data-prueba="texto-minimo-superficie"' in html
    assert "Mínimo 1 ha" in html


@pytest.mark.django_db
def test_hu_1_1_superficie_menor_al_minimo_ps(catalogos):
    """Paso 11 (Punto 7): PS Concepto I exige mínimo 1 ha (0.7 ha da error) y mantenimiento admite 0.5 ha."""
    from datetime import date
    from decimal import Decimal
    from nucleo.models import Ejercicio
    from recepcion import formularios_dinamicos

    ps = Ejercicio.objects.get(programa__clave="PS", anio=2026)
    tp = ps.tipos_persona.get(clave="fisica")
    mod_i = next(m for m in ps.modalidades.filter(seleccionable=True) if "maderable" in m.nombre.lower() or "concepto_i" in m.clave.lower() or "establecimiento" in m.clave.lower())
    errs = formularios_dinamicos.validar_datos_solicitud(
        ps, tp, mod_i, Decimal("0.7"), {"grupos_prioritarios": ["ninguno"]}, estricto=False, fecha_referencia=date(2026, 3, 1),
    )
    assert any("fuera del rango" in e.lower() for e in errs)


@pytest.mark.django_db
def test_hu_1_1_superficie_menor_al_minimo_rhf(catalogos):
    """Paso 11 (Punto 7): RHF exige mínimo 0.5 ha (0.4 ha da error)."""
    from datetime import date
    from decimal import Decimal
    from nucleo.models import Ejercicio
    from recepcion import formularios_dinamicos

    rhf = Ejercicio.objects.get(programa__clave="RHF", anio=2026)
    tp = rhf.tipos_persona.get(clave="nucleo_agrario")
    mod = rhf.modalidades.filter(seleccionable=True).first()
    errs = formularios_dinamicos.validar_datos_solicitud(
        rhf, tp, mod, Decimal("0.4"), {"grupos_prioritarios": ["ninguno"]}, estricto=False, fecha_referencia=date(2026, 3, 1),
    )
    assert any("fuera del rango" in e.lower() for e in errs)


@pytest.mark.django_db
def test_hu_1_1_superficie_menor_al_minimo_psa(catalogos):
    """Paso 11 (Punto 7): PSAHEM exige mínimo 20 ha (15 ha da error); 420 ha sin FSC da error y con FSC pasa."""
    from datetime import date
    from decimal import Decimal
    from nucleo.models import Ejercicio
    from recepcion import formularios_dinamicos

    psa = Ejercicio.objects.get(programa__clave="PSA", anio=2026)
    tp = psa.tipos_persona.get(clave="nucleo_agrario")
    mod_alta = next(m for m in psa.modalidades.filter(seleccionable=True) if "alta" in m.nombre.lower() or "alta" in m.clave.lower())
    errs_min = formularios_dinamicos.validar_datos_solicitud(
        psa, tp, mod_alta, Decimal("15"), {"grupos_prioritarios": ["ninguno"]}, estricto=False, fecha_referencia=date(2026, 3, 1),
    )
    assert any("fuera del rango" in e.lower() for e in errs_min)

    errs_sin_fsc = formularios_dinamicos.validar_datos_solicitud(
        psa, tp, mod_alta, Decimal("420"), {"grupos_prioritarios": ["ninguno"]}, estricto=False,
        certificado_fsc_entregado=False, fecha_referencia=date(2026, 3, 1),
    )
    assert any("fuera del rango" in e.lower() for e in errs_sin_fsc)

    errs_con_fsc = formularios_dinamicos.validar_datos_solicitud(
        psa, tp, mod_alta, Decimal("420"),
        {"grupos_prioritarios": ["ninguno"], "predio_extra": {"predio_certificado": "si", "tipo_certificado": "FSC"}},
        estricto=False, certificado_fsc_entregado=True, fecha_referencia=date(2026, 3, 1),
    )
    assert not any("fuera del rango" in e.lower() for e in errs_con_fsc)


@pytest.mark.django_db
def test_hu_1_1_superficie_menor_al_minimo_mfs(catalogos):
    """Paso 11 (Punto 7): MFS ETF 3 (más de 95 a 250 ha) rechaza 90 ha aunque supere el mínimo general."""
    from datetime import date
    from decimal import Decimal
    from nucleo.models import Ejercicio
    from recepcion import formularios_dinamicos

    mfs = Ejercicio.objects.get(programa__clave="MFS", anio=2026)
    tp = mfs.tipos_persona.get(clave="nucleo_agrario")
    mod_etf3 = next(m for m in mfs.modalidades.filter(seleccionable=True) if "95" in m.nombre and "250" in m.nombre)
    errs = formularios_dinamicos.validar_datos_solicitud(
        mfs, tp, mod_etf3, Decimal("90"), {"grupos_prioritarios": ["ninguno"]}, estricto=False, fecha_referencia=date(2026, 3, 1),
    )
    assert any("fuera del rango" in e.lower() for e in errs)


# ----------------------------------------------------------------------------- captura según el perfil (U25.a)
def _seleccionado(html, nombre):
    """Opciones marcadas del selector ``nombre`` (valor y texto)."""
    bloque = re.search(rf'<select[^>]*name="{nombre}".*?</select>', html, re.S).group(0)
    return re.findall(r'<option value="([^"]+)"[^>]*\bselected\b[^>]*>([^<]*)<', bloque)


def test_hu_1_1_las_opciones_unicas_llegan_elegidas_tambien_al_cambiar_de_programa(client, usuarios, cc):
    """RU-08: en PEG solo hay un tipo de persona y una modalidad; con varias opciones se sigue pidiendo elegir."""
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    client.force_login(usuarios["del_amecameca"])
    html = client.get(reverse("recepcion:registrar"), {"ejercicio": peg.pk}).content.decode()
    tipo, modalidad = _seleccionado(html, "tipo_persona"), _seleccionado(html, "modalidad")
    assert len(tipo) == 1 and len(modalidad) == 1

    # Al venir de otro programa (HTMX) llegan sus valores, que aquí no existen.
    fisica = cc.tipos_persona.get(clave="fisica")
    html = client.post(reverse("recepcion:campos_registro"), {
        "ejercicio": peg.pk, "tipo_persona": fisica.pk, "modalidad": ""}).content.decode()
    assert _seleccionado(html, "tipo_persona") == tipo and _seleccionado(html, "modalidad") == modalidad

    html = client.post(reverse("recepcion:campos_registro"), {
        "ejercicio": cc.pk, "tipo_persona": tipo[0][0], "modalidad": modalidad[0][0]}).content.decode()
    assert not _seleccionado(html, "tipo_persona") and not _seleccionado(html, "modalidad")
    html = client.post(reverse("recepcion:campos_registro"), {
        "ejercicio": cc.pk, "tipo_persona": fisica.pk}).content.decode()
    assert [v for v, _ in _seleccionado(html, "tipo_persona")] == [str(fisica.pk)]  # lo elegido se conserva


def test_hu_1_1_el_titulo_de_la_declaratoria_solo_menciona_la_cita_si_hay_visita(client, usuarios, cc):
    """RU-09."""
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    client.force_login(usuarios["del_amecameca"])
    for ejercicio, con_cita in ((cc, True), (peg, False)):
        html = client.get(reverse("recepcion:registrar"), {"ejercicio": ejercicio.pk}).content.decode()
        titulo = re.search(r'>(7\. Declaratoria[^<]*)<', html).group(1)
        assert ("cita de visita" in titulo) is con_cita and ('data-prueba="bloque-cita-visita"' in html) is con_cita


class _Controles(HTMLParser):
    """Controles visibles del formulario de registro y a qué campo apunta cada etiqueta."""

    def __init__(self, html):
        super().__init__()
        self.dentro, self.ids, self.etiquetas, self.controles = False, [], [], []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.dentro = self.dentro or a.get("id") == "formulario-registro"
        if not self.dentro:
            return
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "label":
            self.etiquetas.append(a.get("for"))
        elif tag in ("input", "select", "textarea") and a.get("type") != "hidden":
            self.controles.append(a)

    def handle_endtag(self, tag):
        if tag == "form":
            self.dentro = False


@pytest.mark.parametrize("programa, tipo", [("CC", "fisica"), ("CC", "nucleo_agrario"), ("MFS", "nucleo_agrario"), ("PEG", "")])
def test_hu_1_1_cada_campo_tiene_su_etiqueta(client, usuarios, catalogos, programa, tipo):
    """RU-11: un lector de pantalla nombra cada campo, también en el FO-PB-502, la segunda persona y el Comisariado."""
    ejercicio = Ejercicio.objects.get(programa__clave=programa, anio=2026)
    client.force_login(usuarios["del_amecameca"])
    datos = {"ejercicio": ejercicio.pk}
    if tipo:
        datos["tipo_persona"] = ejercicio.tipos_persona.get(clave=tipo).pk
    html = client.post(reverse("recepcion:campos_registro"), datos).content.decode()
    f = _Controles(html)
    assert len(f.controles) > 20 and None not in f.etiquetas
    assert len(f.ids) == len(set(f.ids)), [i for i in f.ids if f.ids.count(i) > 1]
    sin_nombre = [c.get("name") for c in f.controles
                  if c.get("id") not in f.etiquetas and not c.get("aria-label") and not c.get("placeholder")]
    assert not sin_nombre, sin_nombre
    if programa == "CC" and tipo == "nucleo_agrario":
        assert {"com_tesorero_curp", "seg_ben_nombre", "f502_nombres"} <= {c.get("name") for c in f.controles}
