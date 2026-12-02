"""Núcleo · inicio y fin de cada programa por ejercicio, y ejercicios de años futuros (D-41)."""
import json
import shutil
from datetime import date

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command

from nucleo.catalogos import cargar_reglas_disponibles, cargar_reglas_programa, vigencia
from nucleo.ejercicios import generar_ejercicio, mover_fecha
from nucleo.models import Ejercicio

pytestmark = pytest.mark.django_db


def test_ejercicio_tiene_inicio_y_fin_del_programa_desde_sus_reglas(catalogos):
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    assert (cc.fecha_inicio, cc.fecha_fin) == (date(2026, 1, 27), date(2026, 12, 31))
    assert cc.vigencia_supuesta                       # el fin (cierre del ejercicio fiscal) es un supuesto por confirmar
    assert cc.en_vigor(date(2026, 11, 19)) and not cc.en_vigor(date(2027, 1, 2))
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    if peg.tiene_reglas:                              # en las ramas sin reglas de PEG queda sin fechas hasta cargarlas
        assert peg.fecha_inicio == date(2026, 3, 23)  # sus ROP y su Convocatoria se publicaron en marzo
    else:
        assert peg.fecha_inicio is None and peg.en_vigor(date(2026, 6, 1)) is None


def test_sin_bloque_de_vigencia_el_ejercicio_va_del_1_de_enero_al_31_de_diciembre():
    assert vigencia({"clave": "X", "ejercicio": 2030}) == (date(2030, 1, 1), date(2030, 12, 31), True)
    con_fechas = {"clave": "X", "ejercicio": 2030, "vigencia": {"inicio": {"fecha": "2030-02-01"}, "fin": {"fecha": "2030-11-30"}}}
    assert vigencia(con_fechas) == (date(2030, 2, 1), date(2030, 11, 30), False)
    with pytest.raises(ValueError):
        vigencia({"clave": "X", "ejercicio": 2030, "vigencia": {"inicio": {"fecha": "2030-05-01"}, "fin": {"fecha": "2030-01-01"}}})


def test_mover_fecha_conserva_dia_y_mes_y_el_29_de_febrero_pasa_al_28():
    assert mover_fecha(date(2026, 3, 27), 1) == date(2027, 3, 27)
    assert mover_fecha(date(2028, 2, 29), 1) == date(2029, 2, 28)
    assert mover_fecha(None, 1) is None


def test_generar_el_ejercicio_de_un_anio_futuro_copia_las_reglas_con_las_fechas_recorridas(catalogos):
    base = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    nuevo = generar_ejercicio("CC", 2027)
    assert nuevo.generado_de == base and nuevo.tiene_reglas and not nuevo.vigente and nuevo.vigencia_supuesta
    assert (nuevo.fecha_inicio, nuevo.fecha_fin) == (date(2027, 1, 27), date(2027, 12, 31))
    for relacion in ("tipos_persona", "modalidades", "requisitos", "plazos", "montos", "ministraciones"):
        assert getattr(nuevo, relacion).count() == getattr(base, relacion).count(), relacion
    assert len(nuevo.datos.get("formatos", [])) == len(base.datos.get("formatos", []))
    recepcion = nuevo.plazo("recepcion_solicitudes")
    assert recepcion.fecha_fin == date(2027, 3, 27) and "2027" in recepcion.corre_desde
    req, req_base = nuevo.requisitos.order_by("orden").first(), base.requisitos.order_by("orden").first()
    assert {t.clave for t in req.tipos_persona.all()} == {t.clave for t in req_base.tipos_persona.all()}
    assert nuevo.datos["calendario_convocatoria"][0]["inicio"] == "2027-01-27" and nuevo.datos["generado"]["desde"] == 2026
    assert not Ejercicio.objects.filter(vigente=True, reglas_cargadas__isnull=False, anio=2027).exists()  # en preparación
    with pytest.raises(ValidationError, match="ya tiene reglas"):
        generar_ejercicio("CC", 2027)
    siguiente = generar_ejercicio("CC", 2029)        # desde el más reciente anterior (2027), dos años después
    assert siguiente.generado_de == nuevo and siguiente.plazo("recepcion_solicitudes").fecha_fin == date(2029, 3, 27)
    with pytest.raises(ValidationError, match="no tiene un ejercicio anterior"):
        generar_ejercicio("CC", 2020)


def test_comando_genera_el_anio_de_todos_los_programas(catalogos, capsys):
    call_command("generar_ejercicio", "todos", "2027", "--vigente")
    salida = capsys.readouterr().out
    con_reglas = Ejercicio.objects.filter(anio=2026, reglas_cargadas__isnull=False).count()
    assert Ejercicio.objects.filter(anio=2027, vigente=True, generado_de__isnull=False).count() == con_reglas
    assert "CC 2027: del 27/01/2027 al 31/12/2027" in salida


def test_accion_de_la_administracion_genera_el_anio_siguiente(catalogos, client, contrasena):
    client.login(username="admin", password=contrasena)
    cc = Ejercicio.objects.get(programa__clave="CC", anio=2026)
    r = client.post("/admin/nucleo/ejercicio/", {"action": "generar_anio_siguiente", "_selected_action": [cc.pk]}, follow=True)
    assert r.status_code == 200 and "CC 2027 generado del 27/01/2027" in r.content.decode()
    assert Ejercicio.objects.get(programa__clave="CC", anio=2027).generado_de == cc


def test_las_reglas_publicadas_de_un_anio_nuevo_se_cargan_de_su_propio_archivo(catalogos, tmp_path, settings):
    for f in settings.REGLAS_DIR.glob("*.json"):
        shutil.copy(f, tmp_path / f.name)
    datos = json.loads((tmp_path / "CC.json").read_text(encoding="utf-8"))
    datos["ejercicio"] = 2027
    datos["vigencia"]["inicio"]["fecha"], datos["vigencia"]["fin"]["fecha"] = "2027-01-26", "2027-12-31"
    datos["vigencia"] = {"inicio": {"fecha": "2027-01-26"}, "fin": {"fecha": "2027-12-31"}}
    (tmp_path / "CC_2027.json").write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    settings.REGLAS_DIR = tmp_path
    cargar_reglas_disponibles()
    cc27 = Ejercicio.objects.get(programa__clave="CC", anio=2027)
    assert (cc27.fecha_inicio, cc27.vigencia_supuesta, cc27.archivo_reglas) == (date(2027, 1, 26), False, "CC_2027.json")


def test_publicar_reglas_retira_las_claves_obsoletas_y_conserva_el_expediente(cc, usuarios, tmp_path, settings):
    from nucleo.models import Municipio
    from recepcion.forms import RegistroSolicitudForm
    from recepcion.servicios import DatosSolicitud, registrar_solicitud, requisitos_aplicables

    from nucleo import reloj

    proyeccion = generar_ejercicio("CC", 2027, vigente=True)
    tipo = proyeccion.tipos_persona.get(clave="fisica")
    modalidad = proyeccion.modalidades.get(clave="reforestacion")
    with reloj.en("2027-02-01 10:00"):  # dentro del periodo de CC 2027 (D-47)
        exp = registrar_solicitud(usuarios["del_amecameca"], DatosSolicitud(
            ejercicio=proyeccion, tipo_persona=tipo, modalidad=modalidad,
            municipio=Municipio.objects.get(nombre="Amecameca"), solicitante_nombre="Persona de prueba",
            nombre_predio="Predio de prueba", solicitante_tipo="fisica"))
    revision = exp.revisiones.first()
    clave_req = revision.requisito.clave
    datos = json.loads((settings.REGLAS_DIR / "CC.json").read_text(encoding="utf-8"))
    datos["ejercicio"] = 2027
    datos["vigencia"]["inicio"]["fecha"], datos["vigencia"]["fin"]["fecha"] = "2027-01-26", "2027-12-31"
    ruta = tmp_path / "CC_2027.json"
    completo = json.dumps(datos)
    claves_retiradas = {"tipos_persona": tipo.clave, "modalidades": modalidad.clave,
                        "requisitos": clave_req, "plazos": "recepcion_solicitudes"}
    for grupo, clave in claves_retiradas.items():
        datos[grupo] = [fila for fila in datos[grupo] if fila["clave"] != clave]
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    for _ in range(2):
        oficial = cargar_reglas_programa(ruta)
    assert oficial.generado_de is None and oficial.plazo("recepcion_solicitudes") is None
    with reloj.en("2027-02-01 10:00"):
        form = RegistroSolicitudForm(initial={"ejercicio": oficial.pk})
    assert form.fields["ejercicio"].initial == oficial.pk
    assert not form.fields["tipo_persona"].queryset.filter(pk=tipo.pk).exists()
    assert not form.fields["modalidad"].queryset.filter(pk=modalidad.pk).exists()
    assert not requisitos_aplicables(oficial, tipo, modalidad).filter(pk=revision.requisito_id).exists()
    exp.refresh_from_db()
    assert exp.tipo_persona.pk == tipo.pk and exp.modalidad.pk == modalidad.pk
    assert exp.revisiones.get(pk=revision.pk).requisito.clave == clave_req
    siguiente = generar_ejercicio("CC", 2028)
    for grupo, clave in claves_retiradas.items():
        assert not getattr(siguiente, grupo).filter(clave=clave).exists()
        assert getattr(cc, grupo).filter(clave=clave).exists()
    # Al reintroducir una clave vuelve a usarse el mismo registro.
    ruta.write_text(completo, encoding="utf-8")
    restaurado = cargar_reglas_programa(ruta)
    assert restaurado.modalidades.get(vigente=True, clave=modalidad.clave).pk == modalidad.pk
    assert restaurado.tipos_persona.get(vigente=True, clave=tipo.clave).pk == tipo.pk
    assert restaurado.requisitos.get(vigente=True, clave=clave_req).pk == revision.requisito_id
    assert restaurado.plazo("recepcion_solicitudes") is not None
