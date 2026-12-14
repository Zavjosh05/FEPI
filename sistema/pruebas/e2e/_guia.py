"""C-04 (W-51) · Ayudantes de los recorridos que siguen al pie de la letra las guías de llenado.

Cada recorrido lee los valores y los archivos de ``datos_prueba_programas/<CLAVE>/`` (montada en el servicio de pruebas en
``/datos_prueba_programas``): el registro sale de ``datos_captura.json`` y los pasos siguientes, de su sección
``operacion``. Si la carpeta no está montada, el recorrido se omite con su motivo.
"""
import json
import os
import re
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.utils import timezone
from playwright.sync_api import expect

from nucleo.models import Ejercicio, Expediente, Usuario

DATOS = Path(os.environ.get("DATOS_PRUEBA_DIR", "/datos_prueba_programas"))
SELECTS_DE_LA_BASE = {"ejercicio", "tipo_persona", "modalidad", "municipio", "din_prestador_selector", "visita_tecnico",
                      "f502_dom_colonia_select"}


def guardar_version_y_relevar(page, recorrido):
    """HU-3.2. Comprobar el guardado antes de salir y la misma versión al entrar a Jurídica."""
    url_modelo = page.url
    titulo = page.locator("[data-prueba=version-vigente] .titulo-seccion")
    numero = int(titulo.inner_text().split()[-1]) + 1
    texto = page.locator("#id_texto").input_value()
    page.get_by_role("button", name="Guardar versión nueva").click()
    expect(page.locator("#mensajes .alert-success")).to_contain_text(f"Versión {numero} registrada")
    expect(page).to_have_url(url_modelo)
    expect(titulo).to_have_text(f"Versión vigente {numero}")

    nombre = page.locator("h1").inner_text()
    recorrido.relevo("juridica")
    panel = page.locator("[data-prueba=panel-modelos-por-validar]")
    expect(panel).to_be_visible()
    if not panel.evaluate("p => p.open"):
        panel.locator("summary").click()
    panel.get_by_role("link", name=nombre, exact=True).click()
    expect(page).to_have_url(url_modelo)
    expect(titulo).to_have_text(f"Versión vigente {numero}")
    expect(page.locator("[data-prueba=texto-modelo]")).to_have_text(texto)
    expect(page.locator("[data-prueba=estado-version]")).to_have_text("Por validar")


def carpeta(clave):
    ruta = DATOS / clave
    if not (ruta / "datos_captura.json").exists():
        pytest.skip(f"No está montada la carpeta de datos de prueba de {clave} ({ruta}).")
    return ruta


def captura(clave):
    return json.loads((carpeta(clave) / "datos_captura.json").read_text(encoding="utf-8"))


def archivo(clave, ruta_relativa):
    """Ruta absoluta de un archivo de la guía (como texto, para ``set_input_files``)."""
    ruta = carpeta(clave) / ruta_relativa
    assert ruta.exists(), f"La guía de {clave} pide {ruta_relativa} y no existe"
    return str(ruta)


def _opcion(html, nombre, texto):
    bloque = re.search(rf'<select[^>]*name="{re.escape(nombre)}"[^>]*>(.*?)</select>', html, re.S)
    assert bloque, f"El formulario no trae el campo {nombre}"
    for valor, etiqueta in re.findall(r'<option[^>]*value="([^"]*)"[^>]*>(.*?)</option>', bloque.group(1), re.S):
        etiqueta = " ".join(re.sub("<[^>]+>", " ", etiqueta).split())
        if valor and (etiqueta.startswith(texto) or texto in etiqueta):
            return valor
    if nombre == "f502_dom_colonia_select":   # las colonias llegan con el código postal: se envía el texto tal cual
        return texto
    raise AssertionError(f"«{texto}» no es una opción de {nombre}")


def preparar(clave):
    """Traducir las opciones del formulario y reunir los archivos sin crear un expediente."""
    datos_guia = captura(clave)
    campos = [c for s in datos_guia["registro"] for c in s["campos"]]
    valor = {c["name"]: c.get("enviar") for c in campos}
    ejercicio = Ejercicio.objects.get(programa__clave=clave.split("_")[0], anio=2026)  # CC_PERSONA_MORAL es de CC
    cliente = Client()
    cliente.force_login(Usuario.objects.get(username=datos_guia["usuario_ventanilla"]))
    html = cliente.post("/recepcion/registrar/campos/", {"ejercicio": ejercicio.pk}, HTTP_HOST="localhost").content.decode()
    tipo = _opcion(html, "tipo_persona", valor["tipo_persona"])
    modalidad = _opcion(html, "modalidad", valor["modalidad"]) if valor.get("modalidad") else ""
    html = cliente.post("/recepcion/registrar/campos/", {"ejercicio": ejercicio.pk, "tipo_persona": tipo,
                                                          "modalidad": modalidad}, HTTP_HOST="localhost").content.decode()
    datos, archivos = {}, {}
    for c in campos:
        nombre, v = c["name"], c.get("enviar")
        if v is None:
            continue
        ruta = carpeta(clave) / str(v)
        if nombre.startswith("doc_archivo_") or (isinstance(v, str) and "/" in v and ruta.is_file()):
            archivos[nombre] = SimpleUploadedFile(ruta.name, ruta.read_bytes())
        elif nombre in SELECTS_DE_LA_BASE:
            datos[nombre] = _opcion(html, nombre, v)
        elif v == "{hoy}":
            # El día local del sistema, como lo valida el servidor: date.today() es el de UTC en el contenedor y de las
            # 18:00 a la medianoche de México ya es «mañana» (U17).
            datos[nombre] = timezone.localdate().isoformat()
        elif nombre in datos:
            previo = datos[nombre]
            datos[nombre] = (previo + [v]) if isinstance(previo, list) else [previo, v]
        else:
            datos[nombre] = v
    return cliente, datos, archivos


def registrar(clave):
    """Registro con el cliente Django para las pruebas de servicio y de reenvío."""
    cliente, datos, archivos = preparar(clave)
    antes = set(Expediente.objects.values_list("pk", flat=True))
    r = cliente.post("/recepcion/registrar/", {**datos, **archivos}, HTTP_HOST="localhost")
    nuevos = Expediente.objects.exclude(pk__in=antes)
    assert r.status_code == 302 and nuevos.count() == 1, f"La guía de {clave} no registró la solicitud ({r.status_code})"
    exp = nuevos.get()
    assert exp.acuses.filter(tipo="recepcion").exists(), "El registro de la guía no emitió el acuse de recepción"
    return exp


def paso(clave, ident):
    """Los valores de un paso de la sección ``operacion`` de la guía, como ``{campo: valor}``."""
    for p in captura(clave).get("operacion", []):
        if p["id"] == ident:
            return {c["clave"]: c.get("valor") for c in p.get("campos", []) if c.get("clave")}
    raise AssertionError(f"La guía de {clave} no trae el paso {ident}")


def abrir_visible(recorrido, folio, pestana=None):
    """Buscar por folio dentro del alcance de la cuenta, incluso si ya entregó el expediente."""
    page = recorrido.page
    recorrido.bandeja()
    with page.expect_response(lambda r: r.request.method == "POST" and "/bandeja/" in r.url):
        page.click("label[for=alcance-todos]")
    page.wait_for_function("() => !document.querySelector('.htmx-request, .htmx-swapping, .htmx-settling')")
    with page.expect_response(lambda r: r.request.method == "POST" and "/bandeja/" in r.url):
        page.fill("#filtro-q", folio)
    page.wait_for_function("() => !document.querySelector('.htmx-request, .htmx-swapping, .htmx-settling')")
    page.locator("#tabla-bandeja").get_by_role("link", name=folio, exact=True).click()
    expect(page.locator(".folio-titulo")).to_have_text(folio)
    if pestana:
        recorrido.pestana(pestana)
