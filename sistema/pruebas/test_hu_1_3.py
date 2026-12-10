"""HU-1.3 · Ubicación del predio."""
import io
import json
import re
import zipfile
from datetime import date
from html import unescape

import pytest
from django.contrib.gis.geos import MultiPolygon, Polygon
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

from nucleo.demo import cuadro_en_municipio
from nucleo.models import Ejercicio, Municipio
from recepcion import geometria, servicios

from .conftest import historia

pytestmark = pytest.mark.django_db


def _registrar(usuarios, exp, geom, **extra):
    datos = dict(origen="dibujo", levantado_por="delegacion", responsable="Brigada de campo",
                 fecha_levantamiento=date(2026, 3, 10))
    datos.update(extra)
    return servicios.registrar_poligono(usuarios["del_amecameca"], exp, geom, **datos)


def test_hu_1_3_criterios_del_modelo(modelo):
    criterios = historia(modelo, "HU-1.3")["criterios"]
    assert len(criterios) == 4 and "técnico asignado" in criterios[2] and "trazabilidad" in criterios[3]


def test_hu_1_3_existe_poligono_asociado_al_expediente(nueva_solicitud, usuarios):
    """Criterio 1: existe un polígono asociado al expediente del predio, con superficie en hectáreas."""
    exp = nueva_solicitud()
    pol = _registrar(usuarios, exp, cuadro_en_municipio(exp.predio.municipio, 10))
    assert servicios.poligono_vigente(exp) == pol
    assert abs(float(pol.superficie_ha) - 10) < 0.05  # EPSG:32614
    assert pol.ubicacion_municipio == "dentro" and pol.aviso == ""
    assert exp.eventos.filter(tipo="poligono").exists()


def test_hu_1_3_si_el_poligono_cambia_de_lugar_existen_el_anterior_y_el_nuevo(nueva_solicitud, usuarios):
    """Criterio 2: si el polígono cambia de lugar, existen el anterior y el nuevo."""
    exp = nueva_solicitud()
    mun = exp.predio.municipio
    primero = _registrar(usuarios, exp, cuadro_en_municipio(mun, 4))
    with pytest.raises(ValidationError, match="motivo"):
        _registrar(usuarios, exp, cuadro_en_municipio(mun, 4, (800, 0)))
    segundo = _registrar(usuarios, exp, cuadro_en_municipio(mun, 4, (800, 0)), motivo_cambio="Cambio de área")
    primero.refresh_from_db()
    assert exp.poligonos.count() == 2
    assert not primero.vigente and segundo.vigente and segundo.anterior == primero
    assert segundo.tipo_cambio == "cambio_lugar" and segundo.traslape_anterior_pct == 0


def test_hu_1_3_correccion_en_el_mismo_lugar_tambien_conserva_el_anterior(nueva_solicitud, usuarios):
    exp = nueva_solicitud()
    mun = exp.predio.municipio
    _registrar(usuarios, exp, cuadro_en_municipio(mun, 4))
    segundo = _registrar(usuarios, exp, cuadro_en_municipio(mun, 4.4, (10, 0)), motivo_cambio="Ajuste GPS")
    assert segundo.tipo_cambio == "correccion" and exp.poligonos.count() == 2


def test_hu_1_3_geometria_invalida_se_rechaza(nueva_solicitud, usuarios):
    exp = nueva_solicitud()
    c = cuadro_en_municipio(exp.predio.municipio, 4)[0].coords[0]
    moño = MultiPolygon(Polygon((c[0], c[2], c[1], c[3], c[0]), srid=4326), srid=4326)  # lados que se cruzan
    with pytest.raises(ValidationError, match="no es válida"):
        _registrar(usuarios, exp, moño)
    assert not exp.poligonos.exists()


def test_hu_1_3_poligono_fuera_del_municipio_se_rechaza(nueva_solicitud, usuarios):
    """Validación de polígonos: un polígono completamente fuera del municipio se rechaza indicando en cuál cayó."""
    exp = nueva_solicitud()
    fuera = cuadro_en_municipio(Municipio.objects.get(nombre="Toluca"), 4)
    with pytest.raises(ValidationError) as err:
        _registrar(usuarios, exp, fuera)
    assert "fuera del municipio de Amecameca" in str(err.value) and "Toluca" in str(err.value)
    assert not exp.poligonos.exists()


def test_hu_1_3_lectura_de_geojson_kml_y_shapefile(catalogos, tmp_path):
    mun = Municipio.objects.get(nombre="Amecameca")
    geom = cuadro_en_municipio(mun, 6)
    gj = json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {}, "geometry": json.loads(geom.geojson)}]})
    leido, origen = geometria.leer_archivo(SimpleUploadedFile("predio.geojson", gj.encode()))
    assert origen == "geojson" and abs(float(geometria.superficie_ha(leido)) - 6) < 0.05

    coords = " ".join(f"{x},{y},0" for x, y in geom[0].coords[0])
    kml = f"""<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document>
      <Placemark><name>Predio</name><Polygon><outerBoundaryIs><LinearRing><coordinates>{coords}</coordinates>
      </LinearRing></outerBoundaryIs></Polygon></Placemark></Document></kml>"""
    leido, origen = geometria.leer_archivo(SimpleUploadedFile("predio.kml", kml.encode()))
    assert origen == "kml" and abs(float(geometria.superficie_ha(leido)) - 6) < 0.05


def test_hu_1_3_shapefile_en_zip(catalogos, tmp_path):
    mun = Municipio.objects.get(nombre="Amecameca")
    geom = cuadro_en_municipio(mun, 5).transform(32614, clone=True)
    contenido = _shapefile_zip(geom)
    leido, origen = geometria.leer_archivo(SimpleUploadedFile("predio.zip", contenido))
    assert origen == "shp" and abs(float(geometria.superficie_ha(leido)) - 5) < 0.05
    assert leido.srid == 4326 and mun.geom.contains(leido)


def test_hu_1_3_formato_no_admitido(catalogos):
    with pytest.raises(ValidationError, match="Formato no admitido"):
        geometria.leer_archivo(SimpleUploadedFile("predio.dwg", b"xx"))


def test_hu_1_3_programa_sin_poligono_no_lo_admite(nueva_solicitud, usuarios):
    """Guardabosques (PEG) no usa polígono: la regla viene del catálogo del programa."""
    exp = nueva_solicitud()
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    exp.ejercicio.programa.usa_poligono = False
    exp.ejercicio.programa.save()
    with pytest.raises(ValidationError, match="no usa polígono"):
        _registrar(usuarios, exp, cuadro_en_municipio(exp.predio.municipio, 2))
    assert not peg.programa.usa_poligono


def test_hu_1_3_pantalla_carga_archivo_y_dibujo(client, nueva_solicitud, contrasena):
    """CC no admite prestador con RFN (solo técnicos de la Delegación); carga archivo y dibujo en el mapa."""
    from nucleo.models import Tecnico, TipoTecnico

    exp = nueva_solicitud()
    client.login(username="del_amecameca", password=contrasena)
    geom = cuadro_en_municipio(exp.predio.municipio, 3)
    # CC rechaza prestador con RFN
    r_bad = client.post(f"/recepcion/expediente/{exp.folio}/poligono/", {
        "archivo": SimpleUploadedFile("p.geojson", geom.geojson.encode()), "levantado_por": "prestador",
        "responsable": "Prestador SC", "prestador_rfn": "RFN-MEX-123", "fecha_levantamiento": "2026-03-10"})
    assert r_bad.status_code == 200 and servicios.poligono_vigente(exp) is None  # P-48: vuelve con el aviso
    # B-03: «Ubicación» ya no ofrece el formulario de registro del polígono (la ruta se retira en C-01)
    assert 'id="form-poligono"' not in r_bad.content.decode()
    # Con técnico de la Delegación (selector) sí registra
    tec = Tecnico.objects.filter(tipo=TipoTecnico.DELEGACION, delegacion=exp.delegacion, programas=exp.programa).first()
    r = client.post(f"/recepcion/expediente/{exp.folio}/poligono/", {
        "archivo": SimpleUploadedFile("p.geojson", geom.geojson.encode()), "levantado_por": "delegacion",
        "tecnico": tec.pk if tec else "", "responsable": tec.nombre if tec else "Brigada de campo",
        "fecha_levantamiento": "2026-03-10"})
    assert r.status_code == 302
    pol = servicios.poligono_vigente(exp)
    assert pol is not None and pol.origen == "geojson" and pol.levantado_por == "delegacion" and pol.archivo
    if tec:
        assert pol.tecnico == tec
    dibujo = cuadro_en_municipio(exp.predio.municipio, 3, (2000, 0)).geojson
    r = client.post(f"/recepcion/expediente/{exp.folio}/poligono/", {
        "dibujo": dibujo, "levantado_por": "delegacion", "responsable": "Brigada",
        "fecha_levantamiento": "2026-03-11", "motivo_cambio": "Se cambió el área"})
    assert exp.poligonos.count() == 2 and servicios.poligono_vigente(exp).origen == "dibujo"
    datos = client.get(f"/recepcion/expediente/{exp.folio}/poligonos.json").json()
    assert len(datos["poligonos"]["features"]) == 2
    assert client.get(f"/recepcion/expediente/{exp.folio}/?pestana=ubicacion").status_code == 200


def test_hu_1_3_vista_previa_del_archivo_sin_registrar(client, nueva_solicitud, usuarios, contrasena):
    """Al elegir el archivo, la pantalla lo muestra en el mapa con su superficie y ubicación; no se guarda nada."""
    exp = nueva_solicitud()
    mun = exp.predio.municipio
    url = f"/recepcion/expediente/{exp.folio}/poligono/vista-previa/"
    client.login(username="del_amecameca", password=contrasena)
    r = client.post(url, {"archivo": SimpleUploadedFile("p.geojson", cuadro_en_municipio(mun, 5).geojson.encode())})
    datos = r.json()
    assert r.status_code == 200 and datos["geometria"]["type"] == "MultiPolygon"
    assert abs(datos["superficie_ha"] - 5) < 0.05 and datos["ubicacion"] == "dentro" and not datos["pide_motivo"]
    assert not exp.poligonos.exists()
    _registrar(usuarios, exp, cuadro_en_municipio(mun, 4))
    otro = cuadro_en_municipio(Municipio.objects.get(nombre="Toluca"), 4).geojson.encode()
    datos = client.post(url, {"archivo": SimpleUploadedFile("p.geojson", otro)}).json()
    assert datos["pide_motivo"] and datos["tipo_cambio"] == "Cambio de lugar" and datos["traslape_pct"] == 0
    assert datos["ubicacion"] == "fuera" and "fuera del municipio de Amecameca" in datos["aviso"]
    assert exp.poligonos.count() == 1
    r = client.post(url, {"archivo": SimpleUploadedFile("p.txt", b"hola")})
    assert r.status_code == 400 and "Formato no admitido" in r.json()["error"]
    assert client.get(url).status_code == 405
    client.login(username="dir_drff", password=contrasena)            # solo la Delegación registra polígonos
    r = client.post(url, {"archivo": SimpleUploadedFile("p.geojson", cuadro_en_municipio(mun, 5).geojson.encode())})
    assert r.status_code in (400, 403, 404)


def _shapefile_zip(geom_utm):
    """Arma a mano un shapefile de un polígono (shp, shx, dbf, prj) y lo comprime en zip."""
    import struct

    from django.contrib.gis.gdal import SpatialReference

    anillo = list(geom_utm[0].coords[0])
    if Polygon(anillo).area and _area_con_signo(anillo) > 0:   # el shapefile pide el exterior en sentido horario
        anillo = anillo[::-1]
    xs, ys = [p[0] for p in anillo], [p[1] for p in anillo]
    caja = struct.pack("<4d", min(xs), min(ys), max(xs), max(ys))
    contenido = struct.pack("<i", 5) + caja + struct.pack("<2i", 1, len(anillo)) + struct.pack("<i", 0)
    contenido += b"".join(struct.pack("<2d", x, y) for x, y in anillo)
    palabras = len(contenido) // 2

    def encabezado(longitud_palabras):
        return (struct.pack(">7i", 9994, 0, 0, 0, 0, 0, longitud_palabras) + struct.pack("<2i", 1000, 5) + caja
                + struct.pack("<4d", 0, 0, 0, 0))

    shp = encabezado(50 + 4 + palabras) + struct.pack(">2i", 1, palabras) + contenido
    shx = encabezado(50 + 4) + struct.pack(">2i", 50, palabras)
    dbf = struct.pack("<4BIHH20x", 3, 126, 1, 1, 1, 32 + 32 + 1, 1 + 4)
    dbf += b"ID".ljust(11, bytes(1)) + b"N" + bytes(4) + bytes([4, 0]) + bytes(14) + bytes([0x0D])
    dbf += b"    1" + bytes([0x1A])
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("predio.shp", shp)
        z.writestr("predio.shx", shx)
        z.writestr("predio.dbf", dbf)
        z.writestr("predio.prj", SpatialReference(32614).wkt)
    return buffer.getvalue()


def _area_con_signo(anillo):
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(anillo, anillo[1:])) / 2


def test_hu_1_3_trazabilidad(nueva_solicitud, usuarios):
    """Criterio 3: el alta del polígono y el paso del anterior a «no vigente» quedan en el historial con su usuario."""
    exp = nueva_solicitud()
    mun = exp.predio.municipio
    primero = _registrar(usuarios, exp, cuadro_en_municipio(mun, 4))
    _registrar(usuarios, exp, cuadro_en_municipio(mun, 4, (800, 0)), motivo_cambio="Cambio de área")
    cambios = list(primero.history.order_by("history_date", "history_id").values_list("vigente", "history_user__username"))
    assert cambios == [(True, "del_amecameca"), (False, "del_amecameca")]


def test_hu_1_3_visita_campo_terreno_asignacion_reasignacion_diferencias_y_dictamen(
        nueva_solicitud, usuarios, client, contrasena, monkeypatch):
    """Cambio 1 (HU-1.3, decisión 5-dic-2026):
    - No se asigna técnico sin archivo del terreno declarado.
    - Solo técnicos activos de la Delegación y del programa (rechaza otra Delegación o prestador RFN en CC).
    - Reasignación con motivo queda en historial (trazabilidad) y el panel «Visitas por realizar» muestra la visita.
    - Resultado «Verificado con diferencias» liga el polígono al técnico y calcula traslape y diferencia de superficie.
    - Dictamen técnico se bloquea sin visita verificada (incl. en refrendo) y funciona al quedar verificada."""
    from datetime import timedelta
    from django.utils import timezone
    from dictamen import tecnico as serv_tecnico
    from nucleo.demo import completar_requisitos
    from nucleo.models import Tecnico, TipoTecnico
    from recepcion.models import EstadoVisita, ResultadoVisita, VisitaCampo

    del_u = usuarios["del_amecameca"]
    dir_u = usuarios["dir_drff"]
    exp = nueva_solicitud(refrendo=True)
    mun = exp.predio.municipio
    tec_ame = Tecnico.objects.filter(
        activo=True, tipo=TipoTecnico.DELEGACION, delegacion=exp.delegacion, programas=exp.programa,
    ).first()
    assert tec_ame is not None
    tec_otro = Tecnico.objects.filter(
        activo=True, tipo=TipoTecnico.DELEGACION,
    ).exclude(delegacion=exp.delegacion).first()
    tec_prest = Tecnico.objects.filter(activo=True, tipo=TipoTecnico.PRESTADOR).first()

    # 1. Sin archivo del terreno declarado -> no se puede asignar técnico
    with pytest.raises(ValidationError, match="archivo del terreno"):
        servicios.asignar_tecnico(del_u, exp, tec_ame, timezone.localdate(), "Palacio Municipal")

    # Subir archivo geográfico del terreno declarado (cuadro de 5 ha)
    geom_decl = cuadro_en_municipio(mun, 5)
    doc_t = servicios.subir_terreno_declarado(
        del_u, exp, SimpleUploadedFile("terreno_decl.geojson", geom_decl.geojson.encode()),
    )
    assert servicios.documento_terreno_de(exp) == doc_t

    # 2. Técnico de otra Delegación o prestador RFN en CC -> rechazados
    if tec_otro is not None:
        with pytest.raises(ValidationError, match="otra Delegación|no está habilitado"):
            servicios.asignar_tecnico(del_u, exp, tec_otro, timezone.localdate(), "Palacio Municipal")
    if tec_prest is not None:
        with pytest.raises(ValidationError, match="no está habilitado|no admite prestadores"):
            servicios.asignar_tecnico(del_u, exp, tec_prest, timezone.localdate(), "Palacio Municipal")

    # 3. Asignación válida -> aparece en el panel «Visitas por realizar» de la bandeja de la Delegación
    visita = servicios.asignar_tecnico(del_u, exp, tec_ame, timezone.localdate(), "Cabecera municipal Amecameca")
    assert visita.estado == EstadoVisita.ASIGNADA and visita.documento_terreno == doc_t
    client.login(username="del_amecameca", password=contrasena)
    html_bandeja = client.get("/bandeja/").content.decode()
    assert "Visitas técnicas de campo por realizar" in html_bandeja and exp.folio in html_bandeja
    # Mapa devuelve capa «terreno_declarado»
    geo = client.get(f"/recepcion/expediente/{exp.folio}/poligonos.json").json()
    assert geo["terreno_declarado"] is not None

    # 4. Reasignar técnico (con motivo obligatorio) queda en historial
    tec_ame_2, _ = Tecnico.objects.get_or_create(
        clave="TEC-AME-EXTRA",
        defaults={"tipo": TipoTecnico.DELEGACION, "nombre": "Ing. Suplente Amecameca",
                  "delegacion": exp.delegacion, "cargo": "Técnico forestal", "activo": True, "vigente": True},
    )
    tec_ame_2.programas.add(exp.programa)
    with pytest.raises(ValidationError, match="motivo"):
        servicios.reasignar_tecnico(del_u, visita, tec_ame_2, "  ")
    servicios.reasignar_tecnico(del_u, visita, tec_ame_2, "Comisión previa en otro ejido")
    visita.refresh_from_db()
    assert visita.tecnico == tec_ame_2
    assert visita.history.count() >= 2

    # 5. Enviar y validar expediente SIN visita verificada (en modo configurable «antes_de_dictamen») -> dictamen bloqueado
    from recepcion import formularios_dinamicos as _fd
    _orig_cfg_visita = _fd.config_visita_campo
    monkeypatch.setattr(_fd, "config_visita_campo", lambda ej: {**_orig_cfg_visita(ej), "exigir_visita_verificada": "antes_de_dictamen"})
    completar_requisitos(del_u, exp, fecha_archivo=timezone.localdate() - timedelta(days=200), con_visita=False)
    servicios.enviar_a_direccion(del_u, exp)
    servicios.validar_expediente(dir_u, exp)
    exp.refresh_from_db()
    with pytest.raises(ValidationError, match="visita de campo verificada"):
        serv_tecnico.dictaminar(dir_u, exp, "factible", "Intento sin visita verificada")

    # 6. Resultado «No verificado» exige motivo y sigue impidiendo dictamen factible
    with pytest.raises(ValidationError, match="motivo"):
        servicios.registrar_resultado_visita(del_u, visita, timezone.localdate(), ResultadoVisita.NO_VERIFICADO)
    servicios.registrar_resultado_visita(
        del_u, visita, timezone.localdate(), ResultadoVisita.NO_VERIFICADO,
        observaciones="Sin acceso al predio por derrumbe",
    )
    visita.refresh_from_db()
    assert visita.estado == EstadoVisita.NO_REALIZADA and visita.verificada is False
    with pytest.raises(ValidationError, match="visita de campo verificada"):
        serv_tecnico.dictaminar(dir_u, exp, "factible", "Intento con visita no verificada")

    # 7. Nueva visita -> resultado «Verificado con diferencias» calcula traslape y diferencia y habilita dictamen
    visita2 = servicios.asignar_tecnico(del_u, exp, tec_ame_2, timezone.localdate(), "Paraje Los Pinos")
    geom_campo = cuadro_en_municipio(mun, 6, (40, 0))
    servicios.registrar_resultado_visita(
        del_u, visita2, timezone.localdate(), ResultadoVisita.CON_DIFERENCIAS,
        geom=geom_campo, origen="geojson",
        minuta=SimpleUploadedFile("minuta_campo.pdf", b"%PDF-1.4\n%%EOF"),
        observaciones="Ajuste de lindero oriente en campo",
    )
    visita2.refresh_from_db()
    from nucleo.demo import confirmar_en_campo_demo

    confirmar_en_campo_demo(visita2)  # B-06: el técnico confirma en campo los criterios del dictamen
    assert visita2.verificada is True
    assert visita2.poligono is not None and visita2.poligono.tecnico == tec_ame_2
    assert visita2.traslape_declarado_pct is not None and visita2.traslape_declarado_pct > 0
    assert visita2.diferencia_superficie_pct is not None and visita2.diferencia_superficie_pct > 0
    analisis = serv_tecnico.analisis_cartografico(exp)
    assert analisis["visita_verificada"] is True
    assert analisis["visita_campo"]["tecnico"] == tec_ame_2.nombre
    assert analisis["visita_campo"]["supera_umbral"] is True  # ~20 % > umbral 10 %
    # Ahora sí se puede emitir el dictamen técnico
    dt = serv_tecnico.dictaminar(dir_u, exp, "factible", "Terreno verificado en campo con ajuste de lindero aceptado.")
    assert dt.resultado == "factible"
    # Trazabilidad incluye Visita de campo
    from nucleo.trazabilidad import historial_expediente
    registros = {f["registro"] for f in historial_expediente(exp)}
    assert "Visita de campo" in registros


def test_hu_1_3_ubicacion_es_de_consulta_y_asignacion(client, nueva_solicitud, contrasena):
    """B-03 (W-51): «Ubicación» ya no permite dibujar ni subir el polígono ni registrar el resultado de la visita; queda
    de consulta (mapa sin edición, técnico y estado) y de asignación. Lo que hacía P-48 (conservar lo capturado y avisar
    junto al formulario) vive ahora en /campo/ (test_hu_8_6_importar_poligono.py)."""
    from nucleo.models import Tecnico

    exp = nueva_solicitud()
    from django.contrib.auth import get_user_model

    servicios.subir_terreno_declarado(
        get_user_model().objects.get(username="del_amecameca"), exp,
        SimpleUploadedFile("terreno.geojson", cuadro_en_municipio(exp.predio.municipio, 3).geojson.encode()),
    )
    client.login(username="del_amecameca", password=contrasena)
    html = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=ubicacion").content.decode()
    assert 'data-editable="0"' in html
    assert 'id="form-poligono"' not in html and 'name="dibujo"' not in html
    assert 'data-prueba="errores-poligono"' not in html
    assert 'data-prueba="form-resultado-visita"' not in html
    assert 'data-prueba="form-asignar-visita"' in html and "/visita/programar/" in html

    tec = Tecnico.objects.filter(delegacion=exp.delegacion, programas=exp.programa, activo=True).first()
    r = client.post(f"/expediente/{exp.folio}/visita/programar/", {
        "tecnico": tec.pk, "fecha_programada": "2026-03-20", "lugar_reunion": "Cabecera municipal"})
    assert r.status_code == 302
    visita = exp.visitas_campo.get()
    html = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=ubicacion").content.decode()
    assert tec.nombre in html and 'data-prueba="form-reasignar-visita"' in html
    assert 'data-prueba="form-resultado-visita"' not in html
    assert visita.estado == "asignada"


def test_hu_1_3_pedir_correccion_del_poligono_con_motivo(client, nueva_solicitud, usuarios, contrasena):
    """B-03/B-02: con polígono vigente, «Ubicación» ofrece «Pedir corrección del polígono»; sin motivo no se asigna y,
    con motivo, la visita nueva lo lleva precargado para el técnico."""
    import json as _json

    from nucleo.models import Evento, Tecnico
    from recepcion import campo as srv_campo

    exp = nueva_solicitud()
    tec_u = usuarios["tec_amecameca"]
    tec = Tecnico.objects.get(usuario=tec_u)
    tec.programas.add(exp.programa)
    v1 = servicios.asignar_tecnico(usuarios["del_amecameca"], exp, tec, date(2026, 3, 20), "Cabecera",
                                   permitir_sin_terreno=True)
    geom = cuadro_en_municipio(exp.predio.municipio, 6)
    srv_campo.cerrar_visita_campo(tec_u, v1, fecha_realizada=date(2026, 3, 20),
                                  vertices_json=_json.dumps([{"lat": y, "lon": x} for x, y in geom[0].coords[0][:-1]]))
    client.login(username="del_amecameca", password=contrasena)
    html = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=ubicacion").content.decode()
    assert 'data-prueba="form-pedir-correccion"' in html and 'data-prueba="constancia-visita"' in html
    assert 'data-prueba="resultado-visita-consulta"' in html

    url = f"/expediente/{exp.folio}/visita/programar/"
    datos = {"tecnico": tec.pk, "fecha_programada": "2026-03-27", "lugar_reunion": "Cabecera"}
    client.post(url, datos)
    assert exp.visitas_campo.count() == 1  # sin motivo no se asigna
    client.post(url, {**datos, "motivo_correccion_tipo": "peticion_direccion",
                      "motivo_correccion": "Excluir el camino de acceso."})
    v2 = exp.visitas_campo.order_by("-id").first()
    assert v2.pk != v1.pk and v2.motivo_correccion_tipo == "peticion_direccion"
    assert Evento.objects.filter(expediente=exp, tipo="correccion_poligono_solicitada").exists()
    client.force_login(tec_u)
    html = client.get(f"/campo/visita/{v2.pk}/").content.decode()
    assert '<option value="peticion_direccion" selected>' in html
    assert 'value="Excluir el camino de acceso."' in html


def _requisito_terreno(exp, usuarios, nombre="croquis_requisito.geojson", hace_dias=3):
    """Documento del requisito de terreno (CC-REQ-13) entregado en ventanilla días antes."""
    from datetime import timedelta

    from django.utils import timezone

    from nucleo.models import Documento, Requisito, TipoDocumento

    req = Requisito.objects.get(ejercicio=exp.ejercicio, clave="CC-REQ-13")
    geom = cuadro_en_municipio(exp.predio.municipio, 2)
    return Documento.objects.create(
        expediente=exp, tipo=TipoDocumento.REQUISITO, requisito=req, nombre=f"CC-REQ-13 · {nombre}",
        archivo=SimpleUploadedFile(nombre, geom.geojson.encode()), registrado_por=usuarios["del_amecameca"],
        unidad=usuarios["del_amecameca"].unidad, fecha_entrega=timezone.now() - timedelta(days=hace_dias),
    )


def test_hu_1_3_la_carga_nueva_del_terreno_declarado_reemplaza_a_la_del_requisito(nueva_solicitud, usuarios):
    """P-48: el terreno declarado vigente es la carga más reciente; antes el archivo del requisito ganaba siempre y
    «Actualizar terreno declarado» parecía no hacer nada."""
    exp = nueva_solicitud()
    del_req = _requisito_terreno(exp, usuarios)
    assert servicios.documento_terreno_de(exp) == del_req
    nuevo = cuadro_en_municipio(exp.predio.municipio, 4, (1500, 0))
    doc = servicios.subir_terreno_declarado(
        usuarios["del_amecameca"], exp, SimpleUploadedFile("terreno_nuevo.geojson", nuevo.geojson.encode()))
    assert servicios.documento_terreno_de(exp) == doc
    geom, origen = servicios.geometria_terreno_declarado(exp)
    assert origen == doc and abs(geometria.superficie_ha(geom) - geometria.superficie_ha(nuevo)) < 0.01
    otra = servicios.subir_terreno_declarado(
        usuarios["del_amecameca"], exp, SimpleUploadedFile("terreno_tercero.geojson", nuevo.geojson.encode()))
    assert servicios.documento_terreno_de(exp) == otra
    assert [d.pk for d in servicios.documentos_terreno(exp)] == [otra.pk, doc.pk, del_req.pk]


def test_hu_1_3_el_historial_de_poligonos_incluye_el_terreno_declarado(client, nueva_solicitud, usuarios, contrasena):
    """P-48: el historial muestra cada carga del terreno declarado (requisito y Ubicación) con su fecha, quién la
    cargó, su origen, su superficie y cuál es la vigente, junto con los polígonos levantados en campo."""
    exp = nueva_solicitud()
    _requisito_terreno(exp, usuarios)
    servicios.subir_terreno_declarado(
        usuarios["del_amecameca"], exp,
        SimpleUploadedFile("terreno_nuevo.geojson", cuadro_en_municipio(exp.predio.municipio, 4).geojson.encode()))
    _registrar(usuarios, exp, cuadro_en_municipio(exp.predio.municipio, 3))
    client.login(username="del_amecameca", password=contrasena)
    html = client.get(f"/recepcion/expediente/{exp.folio}/?pestana=ubicacion").content.decode()
    tabla = html.split('id="historial-poligonos"', 1)[1].split("</table>", 1)[0]
    filas = re.findall(r"<tr[^>]*>.*?</tr>", tabla, flags=re.S)[1:]
    terreno = [f for f in filas if 'data-prueba="historial-terreno-declarado"' in f]
    assert len(filas) == 3 and len(terreno) == 2
    assert "Terreno declarado vigente" in terreno[0] and "Cargado en Ubicación" in terreno[0]
    assert "Terreno declarado anterior" in terreno[1] and "Archivo del requisito CC-REQ-13" in terreno[1]
    assert all(" ha" in f and "Dentro del municipio" in f for f in terreno)
    assert "Vigente" in filas[0] and "Primer polígono" in filas[0]  # el levantado en campo es el más reciente
    assert "Sin polígonos" not in tabla
