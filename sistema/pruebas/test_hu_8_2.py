"""Pruebas de HU-8.2 · Histórico de programas, resultados y estadísticas con dummy 2026 (Paso 06)."""
import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from convocatorias import demo as conv_demo, estadisticas
from convocatorias.models import ResultadoEjercicio
from nucleo.models import Programa


@pytest.mark.django_db
def test_hu_8_2_dummy_solo_existe_para_2026_y_se_muestra_marcado(client, catalogos):
    conv_demo.cargar_convocatorias_demo()
    cc = Programa.objects.get(clave="CC")

    # Validación impide crear dummy para cualquier año distinto de 2026
    with pytest.raises(ValidationError, match="2026"):
        ResultadoEjercicio.objects.create(programa=cc, anio=2025, es_demostracion=True)
    with pytest.raises(ValidationError, match="2026"):
        ResultadoEjercicio.objects.create(programa=cc, anio=2027, es_demostracion=True)

    # En /historico/ el dummy de 2026 se muestra con la marca visible obligatoria
    resp = client.get(reverse("historico:indice"))
    assert resp.status_code == 200
    html = resp.content.decode()
    assert "Datos de muestra: se reemplazan al cerrar el ejercicio 2026" in html
    assert "Muestra 2026" in html
    # Un año histórico muestra su nombre anterior, fuente y «sin dato publicado»
    assert "PROCARBONO" in html
    assert "PRORRIM" in html
    assert "sin dato publicado" in html


@pytest.mark.django_db
def test_hu_8_2_cierre_de_2026_borra_dummy_y_escribe_datos_reales(cc, usuarios, nueva_solicitud):
    conv_demo.cargar_convocatorias_demo()
    assert ResultadoEjercicio.objects.filter(programa=cc.programa, anio=2026, es_demostracion=True).exists()

    # Registrar una solicitud y simular cierre de estadísticas del ejercicio
    nueva_solicitud(nombre="Predio Estadistica Real")
    real = estadisticas.actualizar_resultado_ejercicio_al_cierre(cc, usuario=usuarios["dir_drff"])

    assert real.es_demostracion is False
    assert real.personas_solicitantes >= 1
    assert not ResultadoEjercicio.objects.filter(programa=cc.programa, anio=2026, es_demostracion=True).exists()


@pytest.mark.django_db
def test_hu_8_2_historico_no_aparece_antes_que_convocatorias_en_portada(client, catalogos):
    html = client.get("/").content.decode()
    assert html.index('data-prueba="seccion-convocatorias-vigentes"') < html.index('data-prueba="bloque-historico-secundario"')


@pytest.mark.django_db
def test_hu_8_1_historico_encabezados_y_barra(client, catalogos):
    import re
    from decimal import Decimal

    conv_demo.cargar_convocatorias_demo()
    cc = Programa.objects.get(clave="CC")
    # Asegurar un monto >= 1,000,000 con solicitantes para probar barra real y separador de miles
    ResultadoEjercicio.objects.update_or_create(
        programa=cc,
        anio=2025,
        defaults={
            "es_demostracion": False,
            "personas_solicitantes": 150,
            "personas_beneficiarias": 120,
            "monto_ejercido": Decimal("1241000.00"),
            "fuente": "PROBOSQUE",
        },
    )

    resp = client.get(reverse("historico:indice"))
    assert resp.status_code == 200
    html = resp.content.decode()

    # Títulos nuevos (A-12, S-12), íconos de ayuda en cada encabezado y nota explicativa
    assert "Personas beneficiarias" in html
    assert "Solicitudes aprobadas" in html
    assert "Proporción de beneficiarias" not in html
    assert ">Gráfica<" not in html
    assert "beneficiarias respecto al total de solicitudes recibidas" in html.lower()
    assert 'data-prueba="nota-proporcion-beneficiarias"' in html

    # Todos los <th> del encabezado van centrados (text-center) y llevan ícono de ayuda
    thead_match = re.search(r"<thead[^>]*>(.*?)</thead>", html, flags=re.S)
    assert thead_match is not None
    ths = re.findall(r"<th\b[^>]*>.*?</th>", thead_match.group(1), flags=re.S)
    assert len(ths) == 7
    for th in ths:
        assert "text-center" in th, f"Encabezado sin text-center: {th}"
        assert 'data-prueba="ayuda-columna"' in th, f"Encabezado sin ícono de ayuda: {th}"

    # CC 2026 muestra: «45» en Personas beneficiarias y «45 de 68 (66 %)» en Solicitudes aprobadas
    fila_cc = re.search(r'<tr[^>]*data-prueba="fila-historico-CC-2026"[\s\S]*?</tr>', html)
    assert fila_cc is not None
    txt_cc = fila_cc.group(0)
    assert "45 de 68 (66 %)" in txt_cc
    assert 'aria-valuenow="66"' in txt_cc
    # Personas beneficiarias muestra un solo número (45), sin repetir el número suelto junto a la barra
    celda_benef = re.search(r'data-prueba="celda-beneficiarias"[^>]*>([\s\S]*?)</td>', txt_cc)
    assert celda_benef is not None and celda_benef.group(1).strip() == "45"

    # PEG 2026: la superficie dice «No aplica» en lugar de «0.00 ha»
    fila_peg = re.search(r'<tr[^>]*data-prueba="fila-historico-PEG-2026"[\s\S]*?</tr>', html)
    assert fila_peg is not None
    celda_sup_peg = re.search(r'data-prueba="celda-superficie"[^>]*>([\s\S]*?)</td>', fila_peg.group(0))
    assert celda_sup_peg is not None
    assert "No aplica" in celda_sup_peg.group(1)
    assert "0.00 ha" not in celda_sup_peg.group(1)

    # Barra con clases de alto contraste (datos reales 2025 y muestra 2026)
    assert "barra-proporcion-wrap" in html
    assert "barra-proporcion-real" in html
    assert "barra-proporcion-muestra" in html
    assert "barra-proporcion-valor" in html
    assert "120 de 150 (80 %)" in html

    # Monto ejercido con separador de miles (filtro moneda)
    assert "$1,241,000.00" in html
    assert "$1241000.00" not in html
