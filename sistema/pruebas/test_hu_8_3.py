"""Pruebas de HU-8.3 · Catálogo de programas y convocatorias (Paso 02)."""
import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from convocatorias import demo as conv_demo, servicios
from convocatorias.models import BloqueConvocatoria, Convocatoria, EstadoConvocatoria, ProgramaHistorico
from nucleo.models import Ejercicio, Programa


@pytest.mark.django_db
def test_hu_8_3_alta_edicion_con_bloques_y_markdown_seguro(client, usuarios):
    client.force_login(usuarios["admin"])
    cc = Programa.objects.get(clave="CC")
    resp = client.post(reverse("admin_convocatorias:convocatoria_nueva"), {
        "programa": cc.pk,
        "anio": 2026,
        "titulo": "Convocatoria 2026 · Capturando Carbono",
        "estado": EstadoConvocatoria.BORRADOR,
        "abre_recepcion": "1",
        "resumen": "Apoyo para captura de carbono.",
    })
    assert resp.status_code == 302
    conv = Convocatoria.objects.get(programa=cc, anio=2026)

    # Agregar bloque libre con intento de XSS: debe escaparse
    r_blq = client.post(reverse("admin_convocatorias:convocatoria_editar", args=[conv.pk]), {
        "_accion": "agregar_bloque",
        "bloque_titulo": "Requisitos especiales",
        "bloque_contenido": "Texto **importante** <script>alert(1)</script>\n- Punto uno",
        "bloque_orden": "1",
    })
    assert r_blq.status_code == 302
    bloque = conv.bloques.get(titulo="Requisitos especiales")
    html_render = str(bloque.contenido_html)
    assert "<strong>importante</strong>" in html_render
    assert "<script>" not in html_render
    assert "&lt;script&gt;" in html_render


@pytest.mark.django_db
def test_hu_8_3_prellenado_desde_reglas_con_numeral(usuarios):
    cc = Programa.objects.get(clave="CC")
    datos = servicios.prellenar_desde_reglas(cc, 2026)
    assert "ROP" in datos["quien_no_puede"]
    assert "ROP" in datos["que_apoya"]
    assert "ROP" in datos["superficie_texto"]
    assert datos["apertura_recepcion"] is not None


@pytest.mark.django_db
def test_hu_8_3_no_se_borra_convocatoria_con_solicitudes_solo_se_archiva(usuarios, nueva_solicitud):
    exp = nueva_solicitud(nombre="Predio Convocatoria")
    cc = exp.ejercicio.programa
    conv = servicios.guardar_convocatoria(
        usuarios["admin"], programa=cc, anio=2026,
        titulo="Conv CC 2026", estado=EstadoConvocatoria.PUBLICADA, abre_recepcion=True,
    )
    assert conv.tiene_solicitudes is True
    res = servicios.eliminar_o_archivar_convocatoria(usuarios["admin"], conv)
    assert res == "archivada"
    conv.refresh_from_db()
    assert conv.estado == EstadoConvocatoria.ARCHIVADA

    # Sin solicitudes sí se elimina
    conv_2027 = servicios.duplicar_siguiente_anio(usuarios["admin"], conv)
    assert conv_2027.anio == 2027
    assert conv_2027.ejercicio is not None
    assert conv_2027.ejercicio.generado_de == exp.ejercicio
    res2 = servicios.eliminar_o_archivar_convocatoria(usuarios["admin"], conv_2027)
    assert res2 == "eliminada"
    assert not Convocatoria.objects.filter(pk=conv_2027.pk).exists()


@pytest.mark.django_db
def test_hu_8_3_programa_sin_reglas_publica_informativa_pero_no_abre_recepcion(usuarios):
    nuevo = servicios.guardar_programa(
        usuarios["admin"], clave="PRN", nombre="Programa Nuevo Experimental",
        usa_poligono=False, descripcion="En diseño", activo=True,
    )
    # Publicar con abre_recepcion=True falla con mensaje claro
    with pytest.raises(ValidationError, match="no tiene reglas cargadas"):
        servicios.guardar_convocatoria(
            usuarios["admin"], programa=nuevo, anio=2026,
            titulo="Conv PRN 2026", estado=EstadoConvocatoria.PUBLICADA, abre_recepcion=True,
        )
    # Publicar como informativa (abre_recepcion=False) sí procede
    conv = servicios.guardar_convocatoria(
        usuarios["admin"], programa=nuevo, anio=2026,
        titulo="Conv PRN 2026 Informativa", estado=EstadoConvocatoria.PUBLICADA, abre_recepcion=False,
    )
    assert conv.estado == EstadoConvocatoria.PUBLICADA
    assert conv.abre_recepcion is False


@pytest.mark.django_db
def test_hu_8_3_solo_administrador_entra_y_trazabilidad(client, usuarios):
    for nombre in ("del_amecameca", "dir_drff", "comite", "tec_amecameca"):
        client.force_login(usuarios[nombre])
        assert client.get(reverse("admin_convocatorias:programas")).status_code == 403
        assert client.get(reverse("admin_convocatorias:convocatorias")).status_code == 403

    # Carga de demostración de las 6 convocatorias 2026 y nombres históricos
    conv_demo.cargar_convocatorias_demo()
    assert Convocatoria.objects.filter(anio=2026).count() == 6
    assert ProgramaHistorico.objects.filter(nombre="PROCARBONO", programa__clave="CC").exists()
    assert ProgramaHistorico.objects.filter(nombre="PRORRIM", programa__clave="MFS").exists()

    # Trazabilidad al editar una convocatoria
    conv_cc = Convocatoria.objects.get(programa__clave="CC", anio=2026)
    servicios.guardar_convocatoria(
        usuarios["admin"], convocatoria=conv_cc, programa=conv_cc.programa, anio=2026,
        titulo="Convocatoria 2026 · Capturando Carbono (editada)", estado=EstadoConvocatoria.PUBLICADA,
        abre_recepcion=True,
    )
    assert conv_cc.history.count() >= 2
    assert conv_cc.history.first().history_user == usuarios["admin"]
