"""HU-1.1 · Registro de la solicitud (criterios tomados de modelo.json)."""
import pytest
from django.core.exceptions import PermissionDenied, ValidationError

from nucleo.models import Expediente, Municipio, Predio
from recepcion import servicios

from .conftest import historia

pytestmark = pytest.mark.django_db


def test_hu_1_1_criterios_y_necesidades_vienen_del_modelo(modelo, necesidades):
    hu = historia(modelo, "HU-1.1")
    assert hu["criterios"][0] == "Se genera un folio único para la solicitud."
    assert len(hu["criterios"]) == 2 and "trazabilidad" in hu["criterios"][1]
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
    """Criterio 2: el alta de la solicitud, del predio y de la persona queda en la base de datos con quién la hizo."""
    from nucleo.trazabilidad import historial_expediente

    exp = nueva_solicitud(nombre="Predio Trazable")
    del_ame = usuarios["del_amecameca"]
    assert exp.history.get(history_type="+").history_user == del_ame
    assert exp.predio.history.get(history_type="+").history_user == del_ame
    assert exp.solicitante.history.get(history_type="+").history_user == del_ame
    filas = historial_expediente(exp)
    alta = next(f for f in filas if f["registro"] == "Expediente" and f["tipo"] == "Alta")
    assert alta["usuario"] == del_ame and any(c["despues"] == exp.folio for c in alta["cambios"])
