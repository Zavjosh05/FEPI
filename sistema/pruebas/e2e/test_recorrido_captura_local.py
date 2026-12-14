"""U18 · Lo que el navegador guarda para no perder una captura fallida (D-68) no pasa a otra cuenta ni sobrevive a la salida
de la sesión, y nunca incluye contraseñas ni material de firma."""
from playwright.sync_api import expect

from nucleo.demo import pdf_prueba
from pruebas.fixtures_m3 import aprobadas, delegado_de, en_delegacion, modelo_validado, notificadas  # noqa: F401

LEER = """async () => {
  const db = await new Promise((ok, mal) => { const r = indexedDB.open('probosque-formularios', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('envios'); r.onsuccess = () => ok(r.result); r.onerror = mal; });
  const v = await new Promise(ok => { const r = db.transaction('envios').objectStore('envios').get('ultimo');
    r.onsuccess = () => ok(r.result || null); });
  db.close();
  return v && {cuenta: v.cuenta, campos: v.campos.map(c => c.n), t: v.t};
}"""
ESPERAR_BORRADO = f"async () => (await ({LEER})()) === null"
PONER = """async (v) => {
  const db = await new Promise((ok, mal) => { const r = indexedDB.open('probosque-formularios', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('envios'); r.onsuccess = () => ok(r.result); r.onerror = mal; });
  await new Promise(ok => { const tx = db.transaction('envios', 'readwrite');
    tx.objectStore('envios').put({...v, t: Date.now() - (v.hace || 0)}, 'ultimo'); tx.oncomplete = ok; });
  db.close();
}"""


def test_hu_1_1_la_captura_fallida_se_recupera_sin_material_de_firma_y_se_borra_al_salir(  # noqa: F811
        datos_e2e, en_delegacion, usuarios, page, live_server, entrar, tmp_path):
    _, (exp,) = en_delegacion("PS")
    archivos = {}
    for nombre in ("contrato.pdf", "persona.cer", "persona.key"):
        archivos[nombre] = tmp_path / nombre
        archivos[nombre].write_bytes(pdf_prueba("Contrato") if nombre.endswith("pdf") else b"material de firma")
    url = f"{live_server.url}/contrato/contratos/{exp.folio}/firmar/"
    quieta = f"{live_server.url}/salud/"  # del mismo sitio y sin guiones: permite ver lo que quedó guardado

    def llenar():
        page.goto(url)
        page.fill("#id_firmante_nombre", "Nombre de prueba")
        page.check("input[name=tipo_firma][value=electronica]")
        page.set_input_files("#id_archivo", str(archivos["contrato.pdf"]))
        page.set_input_files("#id_certificado_efirma", str(archivos["persona.cer"]))
        page.set_input_files("#id_llave_efirma", str(archivos["persona.key"]))
        page.fill("#id_contrasena_efirma", "secreta")

    # Con error del servidor: vuelven los datos y el contrato; el certificado, la llave y la contraseña, no.
    entrar(delegado_de(usuarios, exp).username)
    llenar()
    page.click("button:has-text('Registrar la firma')")
    expect(page.locator("[data-prueba=datos-conservados]")).to_contain_text("el certificado")
    expect(page.locator("#id_firmante_nombre")).to_have_value("Nombre de prueba")
    elegidos = "i => document.querySelector(i).files.length"
    assert page.evaluate(elegidos, "#id_archivo") == 1
    assert page.evaluate(elegidos, "#id_certificado_efirma") == 0 and page.evaluate(elegidos, "#id_llave_efirma") == 0

    # Sin conexión la captura queda en el equipo, con su cuenta y sin material de firma.
    llenar()
    page.route(url, lambda ruta: ruta.abort() if ruta.request.method == "POST" else ruta.continue_())
    with page.expect_event("requestfailed", predicate=lambda r: r.url == url and r.method == "POST"):
        page.click("button:has-text('Registrar la firma')", no_wait_after=True)
    page.unroute(url)
    page.goto(quieta)
    guardado = page.evaluate(LEER)
    assert guardado["cuenta"] == str(delegado_de(usuarios, exp).pk) and "firmante_nombre" in guardado["campos"]
    assert not {"certificado_efirma", "llave_efirma", "contrasena_efirma", "csrfmiddlewaretoken"} & set(guardado["campos"])

    # Al salir se borra, y la salida no espera a nada: navegar enseguida no deja la sesión abierta.
    resto = {"cuenta": guardado["cuenta"], "pagina": "/x/", "accion": "/x/", "indice": 0, "campos": []}
    page.goto(f"{live_server.url}/bandeja/")
    page.evaluate(PONER, resto)
    assert page.evaluate(LEER) is not None
    page.click("nav.barra-probosque button:has-text('Salir')")
    page.goto(f"{live_server.url}/bandeja/")
    expect(page.locator("#id_username")).to_be_visible()
    page.wait_for_function(ESPERAR_BORRADO)
    page.goto(quieta)
    assert page.evaluate(LEER) is None

    # También si la pantalla de entrada no llega a cargar.
    entrar(delegado_de(usuarios, exp).username)
    page.evaluate(PONER, resto)
    assert page.evaluate(LEER) is not None
    # Interceptar la petición original. La redirección automática no pasa por una ruta de /entrar/.
    salidas = []

    def cortar_salida(ruta):
        respuesta = ruta.fetch(max_redirects=0)
        salidas.append((respuesta.status, respuesta.headers.get("location")))
        ruta.abort()

    salida = f"{live_server.url}/salir/"
    page.route(salida, cortar_salida)
    with page.expect_event("requestfailed", predicate=lambda r: r.url == salida and r.method == "POST"):
        page.click("nav.barra-probosque button:has-text('Salir')", no_wait_after=True)
    page.unroute(salida, cortar_salida)
    assert salidas == [(302, "/entrar/")]
    page.goto(quieta)
    assert page.evaluate(LEER) is None
    page.goto(f"{live_server.url}/bandeja/")
    expect(page.locator("#id_username")).to_be_visible()


def test_hu_1_1_una_captura_de_otra_cuenta_o_caducada_no_se_recupera(  # noqa: F811
        datos_e2e, en_delegacion, usuarios, page, live_server, entrar):
    _, (exp,) = en_delegacion("PS")
    deleg = delegado_de(usuarios, exp)
    ruta = "/recepcion/registrar/"  # tiene campos de error desde que carga: es el caso en que se intenta recuperar
    entrar(deleg.username)
    page.goto(f"{live_server.url}{ruta}")
    accion = page.evaluate("() => new URL(document.getElementById('formulario-registro').action).pathname")
    indice = page.evaluate("a => [...document.querySelectorAll('form')].filter(f => new URL(f.action).pathname === a)"
                           ".findIndex(f => f.id === 'formulario-registro')", accion)
    base = {"pagina": ruta, "accion": accion, "indice": indice,
            "campos": [{"n": "nombre_predio", "t": "valor", "v": "Predio ajeno"}]}
    cinco_minutos = 5 * 60 * 1000
    for extra, valor in (({"cuenta": str(deleg.pk)}, "Predio ajeno"),             # la misma cuenta, a tiempo
                         ({"cuenta": str(deleg.pk + 1)}, ""), ({}, ""),            # otra cuenta o sin cuenta
                         ({"cuenta": str(deleg.pk), "hace": cinco_minutos + 1000}, "")):  # caducada
        page.goto(f"{live_server.url}/salud/")
        page.evaluate(PONER, {**base, **extra})
        assert page.evaluate(LEER) is not None
        page.goto(f"{live_server.url}{ruta}")
        page.wait_for_function(ESPERAR_BORRADO)
        expect(page.locator("#id_nombre_predio")).to_have_value(valor)
        page.goto(f"{live_server.url}/salud/")
        assert page.evaluate(LEER) is None  # sirve una sola vez
