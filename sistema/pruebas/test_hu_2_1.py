"""HU-2.1 · Dictamen técnico (criterios tomados de especificacion/modelo.json)."""
from datetime import timedelta

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.utils import timezone

from dictamen import juridico, tecnico
from dictamen.models import DictamenTecnico
from nucleo import dias_habiles
from nucleo.models import bandeja

from .conftest import historia
from .fixtures_m2 import *  # noqa: F401,F403

pytestmark = pytest.mark.django_db


def test_hu_2_1_criterios_y_necesidades_vienen_del_modelo(modelo, necesidades):
    hu = historia(modelo, "HU-2.1")
    assert len(hu["criterios"]) == 4 and "45 días hábiles" in hu["criterios"][2]
    assert "documento PDF" in hu["criterios"][0] and "trazabilidad" in hu["criterios"][3]
    assert "M2.1" in modelo["necesidad_a_funciones"]["CC-ARP-02"]
    assert "análisis cartográfico" in necesidades["CC-ARP-02"]["texto"]


def test_hu_2_1_cada_solicitud_tiene_dictamen_tecnico_con_motivo(validada, usuarios):
    """Criterio 1: cada solicitud tiene un dictamen técnico factible o no factible, con su motivo."""
    exp = validada()
    with pytest.raises(ValidationError, match="motivo"):
        tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "  ")
    d = tecnico.dictaminar(usuarios["dir_drff"], exp, "no_factible", "Densidad arbolada menor a 60 %.")
    assert d.resultado == "no_factible" and d.motivo.startswith("Densidad")
    assert exp.eventos.filter(tipo="dictamen_tecnico", datos__documento=d.documento.pk).exists()
    with pytest.raises(ValidationError, match="ya tiene"):
        tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Otra vez")


def test_hu_2_1_el_dictamen_tecnico_se_expide_como_documento_adjunto(validada, usuarios, client, contrasena):
    """Criterio 1: el dictamen se expide como documento PDF con folio y queda adjunto al expediente."""
    import hashlib

    from dictamen import documentos
    from nucleo.models import TipoDocumento

    exp = validada()
    d = tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Reforestación de 6 años con densidad de 72 %.")
    assert d.folio == f"DT-CC-{exp.ejercicio.anio}-0001"
    doc = d.documento
    assert doc.expediente == exp and doc.tipo == TipoDocumento.DICTAMEN and d.folio in doc.nombre
    contenido = doc.archivo.open("rb").read()
    assert contenido[:4] == b"%PDF" and hashlib.sha256(contenido).hexdigest() == d.huella
    html = documentos.html_tecnico(d, d.folio)
    for texto in ("DICTAMEN TÉCNICO", "Análisis cartográfico", "Verificación de los criterios", "FACTIBLE",
                  "Reforestación de 6 años", exp.folio, "Vo. Bo.", "<svg"):
        assert texto in html
    otro = tecnico.dictaminar(usuarios["dir_drff"], validada(nombre="Otro", municipio="Ozumba"), "no_factible", "No cumple")
    assert otro.folio == f"DT-CC-{exp.ejercicio.anio}-0002"
    client.login(username="dir_drff", password=contrasena)
    from django.urls import reverse
    r = client.get(reverse("nucleo:documento", args=[doc.pk]))
    assert r.status_code == 200 and b"".join(r.streaming_content if r.streaming else [r.content])[:4] == b"%PDF"
    html = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=documentos").content.decode()
    assert d.folio in html and "Dictamen" in html
    html = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=dictamenes").content.decode()
    assert f"Documento del dictamen técnico {d.folio}" in html


def test_hu_2_1_lista_de_verificacion_sale_de_las_reglas(cc):
    items = tecnico.lista_verificacion(cc)
    datos = cc.datos
    # B-06: un criterio compuesto se parte en renglones (elegibilidad-2a, -2b, -2c); cada criterio de las reglas aparece
    bases = {i["clave"].rstrip("abcdefghij") for i in items if i["clave"].startswith("elegibilidad-")}
    assert len(bases) == len(datos["criterios_elegibilidad_tecnica"])
    assert sum(i["clave"].startswith("inelegible-") for i in items) == len(datos["inelegibles"])
    assert sum(i["clave"].startswith("priorizacion-") for i in items) == len(datos["criterios_seleccion"])
    assert any(i["clave"] == "superficie" and "1 a 200 ha" in i["texto"] for i in items)


def test_hu_2_1_criterio_no_cumplido_impide_factible(validada, usuarios):
    exp = validada()
    with pytest.raises(ValidationError, match="no cumple"):
        tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "x", {"inelegible-6": {"respuesta": "no"}})
    d = tecnico.dictaminar(usuarios["dir_drff"], exp, "no_factible", "Área afectada por incendio",
                           {"inelegible-6": {"respuesta": "no", "nota": "Incendio 2026"}})
    assert next(i for i in d.verificacion if i["clave"] == "inelegible-6")["nota"] == "Incendio 2026"


def test_hu_2_1_no_se_dictamina_con_criterios_sin_revisar(validada, usuarios, client):
    """La lista de verificación llega sin marcar: desde la pantalla no se dictamina con criterios manuales sin revisar."""
    exp = validada()
    revisables = [
        i for i in tecnico.lista_verificacion(exp.ejercicio, exp.modalidad, expediente=exp)
        if not i.get("informativo") and not i.get("auto_resuelto")
    ]
    with pytest.raises(ValidationError, match=f"Falta marcar {len(revisables)} criterios"):
        tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Cumple", {}, exigir_revision=True)
    parcial = {revisables[0]["clave"]: {"respuesta": "si"}}
    with pytest.raises(ValidationError, match=f"Falta marcar {len(revisables) - 1} criterios"):
        tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Cumple", parcial, exigir_revision=True)
    completa = {i["clave"]: {"respuesta": "si"} for i in revisables}
    d = tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Cumple", completa, exigir_revision=True)
    assert d.resultado == "factible"
    # Por la pantalla: sin marcar no se registra; el formulario no trae ningún criterio preseleccionado.
    otro = validada(nombre="Otro predio")
    client.force_login(usuarios["dir_drff"])
    url = f"/dictamen/tecnico/{otro.folio}/"
    assert 'checked' not in client.get(url).content.decode().split("tabla-verificacion")[1].split("</table>")[0]
    cliente = client.post(url, {"resultado": "factible", "motivo": "Cumple"}, follow=True)
    assert "Falta marcar" in cliente.content.decode()
    assert not DictamenTecnico.objects.filter(expediente=otro).exists()


def test_hu_2_1_analisis_cartografico_con_postgis(validada, usuarios):
    primero = validada(municipio="Juchitepec", nombre="Predio A", ha=9)
    segundo = validada(municipio="Juchitepec", nombre="Predio B", ha=5, desplazamiento=(180, 120))
    analisis = tecnico.analisis_cartografico(segundo)
    assert analisis["tiene_poligono"] and abs(analisis["superficie_ha"] - 5) < 0.05
    assert analisis["ubicacion_municipio"] == "dentro" and analisis["superficie_en_rango"]
    assert [t["folio"] for t in analisis["traslapes"]] == [primero.folio]
    assert 0.5 < analisis["traslapes"][0]["superficie_ha"] < 2
    d = tecnico.dictaminar(usuarios["dir_drff"], segundo, "factible", "Se ajustará el traslape en campo")
    assert d.analisis["traslapes"] and abs(float(d.superficie_factible_ha) - 5) < 0.05


def test_hu_2_1_existe_listado_preliminar_con_resultado_tecnico_y_juridico(validada, usuarios, client, contrasena, cc):
    """Criterio 2: existe un listado preliminar con el resultado técnico y jurídico de cada solicitud."""
    a = validada(nombre="Predio Factible")
    b = validada(nombre="Predio No Factible", municipio="Tlalmanalco")
    c = validada(nombre="Predio Pendiente", municipio="Ozumba")
    tecnico.dictaminar(usuarios["dir_drff"], a, "factible", "Cumple")
    juridico.dictaminar(usuarios["juridica"], a, "procedente", "Documentación vigente", propiedad=propiedad_en_regla(a))
    tecnico.dictaminar(usuarios["dir_drff"], b, "no_factible", "Bosque natural mayor al 30 %")
    from nucleo.models import expedientes_visibles
    filas = {f["folio"]: f for f in tecnico.listado_preliminar(cc, expedientes_visibles(usuarios["dir_drff"]))}
    assert filas[a.folio]["resultado"] == "factible" and filas[a.folio]["juridico"] == "Procedente"
    assert filas[b.folio]["resultado"] == "no_factible" and filas[b.folio]["juridico"] == "Pendiente"
    assert filas[c.folio]["resultado"] == "pendiente"
    client.login(username="dir_drff", password=contrasena)
    r = client.get(f"/dictamen/listado/?ejercicio={cc.pk}&formato=csv")
    texto = r.content.decode("utf-8")
    assert r["Content-Type"].startswith("text/csv") and texto.startswith("﻿Folio,")
    assert a.folio in texto and "Bosque natural mayor al 30 %" in texto
    assert client.get("/dictamen/listado/").status_code == 200


def test_hu_2_1_peg_dictamen_dentro_de_45_dias_habiles(peg, usuarios):
    """Criterio 3: en PEG, el dictamen existe dentro de los 45 días hábiles (plazo de los datos del programa)."""
    exp = registrar_peg(usuarios, peg, nombre="Guardabosque Ejido San Juan")
    limite, plazo = tecnico.fecha_limite_dictamen(exp)
    assert plazo.cantidad == 45 and plazo.unidad == "dias_habiles"
    assert limite == dias_habiles.sumar_dias_habiles(exp.fecha_recepcion, 45)
    assert tecnico.situacion_plazo(exp)["situacion"] == "en_plazo"
    assert tecnico.situacion_plazo(exp, hoy=limite - timedelta(days=1))["situacion"] == "por_vencer"
    d = tecnico.dictaminar(usuarios["dir_dpf"], exp, "factible", "Cumple los criterios del PEG")
    assert d.dentro_de_plazo is True and d.fecha_limite == limite
    exp.refresh_from_db()
    assert tecnico.situacion_plazo(exp)["situacion"] == "cumplido"


def test_hu_2_1_peg_dictamen_fuera_de_plazo_queda_senalado(peg, usuarios):
    exp = registrar_peg(usuarios, peg, nombre="Guardabosque Tardío")
    exp.fecha_recepcion = timezone.now() - timedelta(days=120)
    exp.save()
    assert tecnico.situacion_plazo(exp)["situacion"] == "vencido"
    call_command("revisar_plazos")
    call_command("revisar_plazos")
    assert exp.eventos.filter(tipo="plazo_dictamen_vencido").count() == 1
    d = tecnico.dictaminar(usuarios["dir_dpf"], exp, "factible", "Se dictamina fuera de plazo")
    assert d.dentro_de_plazo is False
    exp.refresh_from_db()
    assert tecnico.situacion_plazo(exp)["situacion"] == "fuera_de_plazo"


def test_hu_2_1_peg_por_vencer_se_avisa(peg, usuarios):
    exp = registrar_peg(usuarios, peg, nombre="Guardabosque Por Vencer")
    limite, _ = tecnico.fecha_limite_dictamen(exp)
    assert tecnico.revisar_plazos_dictamen(limite - timedelta(days=1)) == 1
    assert exp.eventos.filter(tipo="plazo_dictamen_por_vencer").exists()


def test_hu_2_1_solo_la_direccion_del_programa_dictamina(validada, usuarios):
    exp = validada()
    with pytest.raises(PermissionDenied):
        tecnico.dictaminar(usuarios["juridica"], exp, "factible", "x")
    with pytest.raises(PermissionDenied):
        tecnico.dictaminar(usuarios["dir_dpf"], exp, "factible", "x")   # DPF no es Instancia Ejecutora de CC


def test_hu_2_1_bandeja_de_la_direccion_y_paso_a_dictaminada(validada, usuarios):
    exp = validada()
    assert exp in bandeja(usuarios["dir_drff"]) and exp in bandeja(usuarios["juridica"])
    tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Cumple")
    assert exp not in bandeja(usuarios["dir_drff"]) and exp in bandeja(usuarios["juridica"])
    juridico.dictaminar(usuarios["juridica"], exp, "procedente", "Vigente", propiedad=propiedad_en_regla(exp))
    exp.refresh_from_db()
    assert exp.estado.clave == "dictaminada" and exp in bandeja(usuarios["comite"])
    assert exp.eventos.filter(tipo="dictaminada").exists()


def test_hu_2_1_pantalla_de_dictamen_tecnico(validada, client, contrasena):
    exp = validada()
    client.login(username="dir_drff", password=contrasena)
    r = client.get(f"/dictamen/tecnico/{exp.folio}/")
    assert r.status_code == 200 and "Lista de verificación" in r.content.decode()
    assert b'data-efecto="elegibilidad"' in r.content and b'id="conteo-criterios"' in r.content
    assert client.get(f"/dictamen/tecnico/{exp.folio}/mapa.json").json()["poligonos"]["features"]
    marcas = {f"v-{i['clave']}": "si" for i in tecnico.lista_verificacion(exp.ejercicio) if not i.get("informativo")}
    r = client.post(f"/dictamen/tecnico/{exp.folio}/", {"resultado": "factible", "motivo": "Cumple", **marcas})
    assert r.status_code == 302 and DictamenTecnico.objects.filter(expediente=exp).exists()
    r = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=dictamenes")
    assert "Dictamen técnico" in r.content.decode()


def test_hu_2_1_el_resultado_del_dictamen_tecnico_no_se_parte_entre_hojas(validada, usuarios):
    """Criterio 1 (P-45): en el PDF del dictamen técnico, el título «V. Dictamen» y el recuadro con el resultado y su
    motivo quedan en la misma hoja, y el sello de integridad no se parte, sin importar dónde caigan en la hoja."""
    from dictamen import documentos

    from .paginas_pdf import hojas_del_resultado

    exp = validada()
    d = tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Reforestación de 6 años con densidad de 72 %.")
    for alto, titulo, resultado, sello in hojas_del_resultado(documentos.html_tecnico(d, d.folio)):
        assert len(resultado) == 1, f"con {alto}px antes, el recuadro del resultado quedó en las hojas {sorted(resultado)}"
        assert titulo == resultado, f"con {alto}px antes, el título quedó en {sorted(titulo)} y el recuadro en {sorted(resultado)}"
        assert len(sello) == 1, f"con {alto}px antes, el sello de integridad quedó en las hojas {sorted(sello)}"


# ----------------------------------------------------------------------------- Paso 24 (Punto 21): dictamen técnico dinámico
def test_hu_2_1_lista_segun_perfil_cc(validada, cc):
    """CC filtra criterios por modalidad (reforestación vs plantación), tipo de persona y refrendo."""
    exp_ref = validada(tipo="fisica", modalidad="reforestacion", refrendo=False)
    claves_ref = {i["clave"] for i in tecnico.lista_verificacion(cc, exp_ref.modalidad, expediente=exp_ref)}
    assert "elegibilidad-3" in claves_ref and "inelegible-13" in claves_ref
    assert "inelegible-14" not in claves_ref   # solo plantaciones comerciales
    assert "elegibilidad-5" not in claves_ref  # solo refrendo
    assert "inelegible-10" not in claves_ref   # solo núcleo agrario

    exp_plan = validada(tipo="nucleo_agrario", modalidad="plantacion_maderable", refrendo=True, nombre="Ejido Maderable")
    claves_plan = {i["clave"] for i in tecnico.lista_verificacion(cc, exp_plan.modalidad, expediente=exp_plan)}
    assert "inelegible-14" in claves_plan and "elegibilidad-5" in claves_plan and "inelegible-10" in claves_plan
    assert "elegibilidad-3" not in claves_plan and "inelegible-13" not in claves_plan


def _ejercicio_programa(clave, catalogos):
    from django.core.management import call_command
    from nucleo.models import Ejercicio

    ej = Ejercicio.objects.filter(programa__clave=clave, reglas_cargadas__isnull=False).first()
    if ej is None:
        call_command("cargar_reglas", clave)
        ej = Ejercicio.objects.filter(programa__clave=clave, reglas_cargadas__isnull=False).first()
    return ej


def test_hu_2_1_lista_segun_perfil_mfs(catalogos):
    """MFS filtra criterios técnicos, inelegibles y selección por concepto (ETF vs FSC manejo vs cadena de custodia)."""
    mfs = _ejercicio_programa("MFS", catalogos)
    mod_etf = mfs.modalidades.get(clave="etf_pmf_maderable_7_95")
    mod_fsc_m = mfs.modalidades.get(clave="fsc_certificacion_manejo_grupal")
    mod_fsc_c = mfs.modalidades.get(clave="fsc_certificacion_cadena_custodia")

    c_etf = {i["clave"] for i in tecnico.lista_verificacion(mfs, mod_etf)}
    c_fsc_m = {i["clave"] for i in tecnico.lista_verificacion(mfs, mod_fsc_m)}
    c_fsc_c = {i["clave"] for i in tecnico.lista_verificacion(mfs, mod_fsc_c)}

    assert "elegibilidad-2" in c_etf and "inelegible-10" in c_etf and "inelegible-12" not in c_etf
    assert "elegibilidad-3" in c_fsc_m and "inelegible-12" in c_fsc_m and "inelegible-10" not in c_fsc_m
    assert "inelegible-13" in c_fsc_c and "inelegible-12" not in c_fsc_c
    # En MFS no se mezclan los 58 criterios de selección de todos los conceptos
    assert len([k for k in c_etf if k.startswith("priorizacion-")]) < 25
    assert len([k for k in c_fsc_m if k.startswith("priorizacion-")]) < 20


def test_hu_2_1_lista_segun_perfil_ps(catalogos):
    ps = _ejercicio_programa("PS", catalogos)
    c_plan = {i["clave"] for i in tecnico.lista_verificacion(ps, ps.modalidades.get(clave="plantacion_forestal_comercial"))}
    c_mant = {i["clave"] for i in tecnico.lista_verificacion(ps, ps.modalidades.get(clave="mantenimiento_plantaciones"))}
    assert "elegibilidad-3" in c_plan and "priorizacion-6" not in c_plan
    assert "priorizacion-6" in c_mant and "elegibilidad-3" not in c_mant


def test_hu_2_1_lista_segun_perfil_rhf(catalogos):
    rhf = _ejercicio_programa("RHF", catalogos)
    c_pres = {i["clave"] for i in tecnico.lista_verificacion(rhf, rhf.modalidades.get(clave="preservacion_reforestaciones"))}
    c_rfi1 = {i["clave"] for i in tecnico.lista_verificacion(rhf, rhf.modalidades.get(clave="rfi_modalidad_uno"))}
    assert "inelegible-9" in c_pres and "priorizacion-15" in c_pres and "priorizacion-16" not in c_pres
    assert "priorizacion-16" in c_rfi1 and "inelegible-9" not in c_rfi1


def test_hu_2_1_lista_segun_perfil_psa(psa):
    c_alta = {i["clave"] for i in tecnico.lista_verificacion(psa, psa.modalidades.get(clave="cuenca_alta"))}
    c_baja = {i["clave"] for i in tecnico.lista_verificacion(psa, psa.modalidades.get(clave="cuenca_media_baja"))}
    assert "elegibilidad-9" in c_alta and "elegibilidad-9" not in c_baja


def test_hu_2_1_lista_segun_perfil_peg(peg, usuarios):
    exp = registrar_peg(usuarios, peg, nombre="Guardabosque Perfil")
    items = tecnico.lista_verificacion(peg, exp.modalidad, expediente=exp)
    assert not any(i["clave"] == "superficie" for i in items)
    assert any(i["clave"] == "elegibilidad-1" for i in items)


def test_hu_2_1_no_aplica_requiere_razon(validada, usuarios):
    """Marcar «No aplica» sin razón breve se rechaza; con razón breve pasa; un automático fallido impide factible."""
    from dictamen.models import PersonaIncumplida

    exp = validada()
    revisables = [
        i for i in tecnico.lista_verificacion(exp.ejercicio, exp.modalidad, expediente=exp)
        if not i.get("informativo") and not i.get("auto_resuelto")
    ]
    marcas = {i["clave"]: {"respuesta": "si"} for i in revisables}
    marcas[revisables[0]["clave"]] = {"respuesta": "na", "nota": "   "}
    with pytest.raises(ValidationError, match="No aplica"):
        tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Cumple", marcas, exigir_revision=True)

    marcas[revisables[0]["clave"]] = {"respuesta": "na", "nota": "No aplica por características del predio"}
    d = tecnico.dictaminar(usuarios["dir_drff"], exp, "factible", "Cumple", marcas, exigir_revision=True)
    assert d.resultado == "factible"

    # Un automático fallido (persona en Listado de Incumplidas) impide dictamen factible
    exp2 = validada(nombre="Predio Incumplido")
    PersonaIncumplida.objects.create(
        persona=exp2.solicitante, nombre=exp2.solicitante.nombre, curp=exp2.solicitante.curp,
        motivo="Adeudo de ejercicio anterior",
    )
    items2 = tecnico.lista_verificacion(exp2.ejercicio, exp2.modalidad, expediente=exp2)
    auto_inc = next(i for i in items2 if i["clave"] == "inelegible-1")
    assert auto_inc["auto_resuelto"] and auto_inc["auto_respuesta"] == "no"
    with pytest.raises(ValidationError, match="no cumple"):
        tecnico.dictaminar(usuarios["dir_drff"], exp2, "factible", "Intentando aprobar")


# ----------------------------------------------------------------------------- Paso 25 (Puntos 22 y 26 · DEC-5)
def test_hu_2_1_criterio_con_puntaje_tiene_marcador(psa, catalogos, nueva_solicitud, usuarios, client, contrasena):
    """Los criterios clasificados como puntaje traen marcador del valor esperado (placeholder) y validan opciones;
    MFS también usa sus cuadros de puntaje (8.1.1.3 inciso a)."""
    items_psa = tecnico.lista_verificacion(psa, psa.modalidades.get(clave="cuenca_alta"))
    c1 = next(i for i in items_psa if i["clave"] == "priorizacion-1")
    assert c1["clasificacion"] == "puntaje"
    assert "puntos" in c1["marcador_puntaje"] and "8" in c1["marcador_puntaje"]

    # En MFS los criterios de selección con dict {si, no} tienen marcador y validación estricta
    mfs = _ejercicio_programa("MFS", catalogos)
    mod_etf = mfs.modalidades.get(clave="etf_pmf_maderable_7_95")
    items_mfs = tecnico.lista_verificacion(mfs, mod_etf)
    mfs_c1 = next(i for i in items_mfs if i["clave"] == "priorizacion-6")
    assert mfs_c1["clasificacion"] == "puntaje" and mfs_c1["marcador_puntaje"] == "5 o 10 puntos"
    assert tecnico.validar_puntos_criterio(mfs_c1, 10) == 10
    with pytest.raises(ValidationError, match="no es válido"):
        tecnico.validar_puntos_criterio(mfs_c1, 7)

    # En pantalla de PSA el campo numérico incluye el placeholder esperado
    from decimal import Decimal
    from nucleo.demo import completar_requisitos
    from nucleo.models import Municipio
    from recepcion import servicios as srv_rec

    exp_psa = srv_rec.registrar_solicitud(usuarios["del_amecameca"], srv_rec.DatosSolicitud(
        ejercicio=psa,
        municipio=Municipio.objects.get(nombre="Amecameca"),
        nombre_predio="Predio PSA Puntaje",
        tipo_persona=psa.tipos_persona.get(clave="fisica"),
        modalidad=psa.modalidades.get(clave="cuenca_alta"),
        solicitante_nombre="Persona PSA Puntaje",
        solicitante_tipo="fisica",
        localidad="Amecameca",
        superficie_solicitada_ha=Decimal("25"),
    ))
    completar_requisitos(usuarios["del_amecameca"], exp_psa)
    srv_rec.enviar_a_direccion(usuarios["del_amecameca"], exp_psa)
    srv_rec.validar_expediente(usuarios["dir_drff"], exp_psa)
    client.login(username="dir_drff", password=contrasena)
    html = client.get(f"/dictamen/tecnico/{exp_psa.folio}/").content.decode()
    assert f'placeholder="{c1["marcador_puntaje"]}"' in html


def test_hu_2_1_informativo_no_se_captura(validada, client, contrasena):
    """Los criterios puramente informativos salen fuera de la tabla de captura y se muestran en el desplegable Consulta."""
    exp = validada()
    client.login(username="dir_drff", password=contrasena)
    html = client.get(f"/dictamen/tecnico/{exp.folio}/").content.decode()
    tabla = html.split("tabla-verificacion")[1].split("</table>")[0]
    assert 'data-criterio="priorizacion-12"' not in tabla
    assert 'name="v-priorizacion-12"' not in tabla
    assert 'data-prueba="consulta-criterios-informativos"' in html
    assert "Regla de asignación sin cobertura presupuestal" in html.split("consulta-criterios-informativos")[1]


# ----------------------------------------------------------------------------- Paso 26 (Punto 25): fundamentación de factibilidad
def test_hu_2_1_pdf_trae_fundamentacion(validada, usuarios, client, contrasena, cc):
    """El dictamen técnico (factible y no factible) y el jurídico incluyen la sección estructurada
    «Fundamentación de la factibilidad / procedencia» en el PDF, la pantalla, el listado preliminar y el Comité."""
    from dictamen import documentos

    exp_no = validada(nombre="Predio Incendio 2026")
    dt_no = tecnico.dictaminar(
        usuarios["dir_drff"], exp_no, "no_factible", "Afectado por incendio forestal reciente.",
        {"inelegible-6": {"respuesta": "no", "nota": "Incendio febrero 2026"}},
    )
    html_pdf_no = documentos.html_tecnico(dt_no, dt_no.folio)
    assert "Fundamentación de la factibilidad (No factible)" in html_pdf_no
    assert "Incendio febrero 2026" in html_pdf_no
    assert "Visita técnica de campo" in html_pdf_no

    exp_ok = validada(nombre="Predio Factible Fundado", municipio="Ozumba")
    dt_ok = tecnico.dictaminar(usuarios["dir_drff"], exp_ok, "factible", "Cobertura y polígono conformes.")
    dj_ok = juridico.dictaminar(usuarios["juridica"], exp_ok, "procedente", "Propiedad y documentos en regla.",
                                propiedad=propiedad_en_regla(exp_ok))
    html_pdf_ok = documentos.html_tecnico(dt_ok, dt_ok.folio)
    assert "Fundamentación de la factibilidad (Factible)" in html_pdf_ok
    html_pdf_jur = documentos.html_juridico(dj_ok, dj_ok.folio)
    assert "Fundamentación de la procedencia (Procedente)" in html_pdf_jur

    client.login(username="dir_drff", password=contrasena)
    html_exp = client.get(f"/recepcion/expediente/{exp_ok.folio}/?pestana=dictamenes").content.decode()
    assert 'data-prueba="fundamentacion-tecnica"' in html_exp
    assert 'data-prueba="fundamentacion-juridica"' in html_exp

    html_listado = client.get(f"/dictamen/listado/?ejercicio={cc.pk}").content.decode()
    assert 'data-prueba="fund-listado-tecnico"' in html_listado
    assert "Incendio febrero 2026" in html_listado


def test_hu_2_1_peg_sin_campo_de_hectareas_en_pantalla_ni_en_pdf(peg, usuarios, client, contrasena):
    """B-08: el dictamen técnico de PEG no pide ni guarda superficie factible (pantalla, servidor y PDF)."""
    exp = registrar_peg(usuarios, peg, nombre="Guardabosque Sin Hectáreas")
    assert tecnico.pide_superficie(exp) is False
    client.login(username="dir_dpf", password=contrasena)
    html = client.get(f"/dictamen/tecnico/{exp.folio}/").content.decode()
    assert 'data-prueba="campo-superficie-factible"' not in html and "Superficie factible (ha)" not in html
    d = tecnico.dictaminar(usuarios["dir_dpf"], exp, "factible", "Cumple los criterios del PEG", superficie_factible_ha=5)
    assert d.superficie_factible_ha is None


def test_hu_2_1_cc_con_poligono_si_pide_la_superficie(validada, client, contrasena):
    exp = validada(nombre="Predio Con Superficie")
    assert tecnico.pide_superficie(exp) is True
    client.login(username="dir_drff", password=contrasena)
    assert 'data-prueba="campo-superficie-factible"' in client.get(f"/dictamen/tecnico/{exp.folio}/").content.decode()

