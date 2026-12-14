"""Flujo de prueba del CRUD de programas y convocatorias (HU-8.3, Punto 19), con sus errores.

Es el mismo caso de la guía ``datos_prueba_programas/CRUD_PROGRAMAS/GUIA_CRUD_PROGRAMAS.pdf``: un programa nuevo sin
reglas (PRAI, ficticio) que solo publica convocatoria informativa, su edición, la convocatoria con documento y pregunta
frecuente, su vista pública, la duplicación al año siguiente, el borrado (o archivo, si hay solicitudes) y la
desactivación, que quita el programa de la ventanilla y de la página pública hasta reactivarlo.
"""
import re

import pytest
from playwright.sync_api import expect

from convocatorias.models import Convocatoria, EstadoConvocatoria
from nucleo.models import Ejercicio, Municipio, Programa, Usuario

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]

NOMBRE_PRAI = "Programa de Restauración de Áreas Incendiadas"


def _mensajes(page):
    return page.locator("#mensajes")


def _opciones_ejercicio(page, base):
    page.goto(f"{base}/recepcion/registrar/")
    page.wait_for_selector("#id_ejercicio")
    return page.locator("#id_ejercicio option").all_inner_texts()


def test_flujo_crud_programas_y_convocatorias(datos_e2e, page, live_server, entrar):
    base = live_server.url
    page.on("dialog", lambda d: d.accept())  # confirmaciones de «Eliminar o desactivar / archivar»

    # === Tramo 1: solo la administración entra ===
    for usuario in ("del_amecameca", "dir_drff"):
        entrar(usuario)
        resp = page.goto(f"{base}/administracion/programas/")
        assert resp.status == 403, usuario

    entrar("admin")
    page.goto(f"{base}/administracion/programas/")
    expect(page.locator("body")).to_contain_text("CC")

    # === Tramo 2: alta de programa con errores ===
    page.click("text=Nuevo programa")
    page.click("button:has-text('Guardar programa')")  # vacío: el navegador exige los campos obligatorios
    expect(page).to_have_url(re.compile(r"/programas/nuevo/$"))
    page.fill("#id_clave", "cc")
    page.fill("#id_nombre", "Programa repetido")
    page.click("button:has-text('Guardar programa')")
    expect(_mensajes(page)).to_contain_text("Ya existe un programa con la clave «CC»")
    expect(page.locator("#id_nombre")).to_have_value("Programa repetido")  # lo capturado se conserva

    page.fill("#id_clave", "PRAI")
    page.fill("#id_nombre", NOMBRE_PRAI)
    page.fill("#id_descripcion", "Programa ficticio para probar el catálogo.")
    page.uncheck("#id_usa_poligono")
    page.fill("#id_hist_nombre", "PRORAI")
    page.fill("#id_hist_anios", "2019-2023")
    page.click("button:has-text('Guardar programa')")
    expect(_mensajes(page)).to_contain_text(f"Programa «PRAI · {NOMBRE_PRAI}» creado")
    expect(page.locator("body")).to_contain_text("Reglas cargadas: No")
    prai = Programa.objects.get(clave="PRAI")
    assert prai.usa_poligono is False and prai.activo is True
    assert prai.nombres_historicos.filter(nombre="PRORAI").exists()

    # === Tramo 3: edición y trazabilidad ===
    page.fill("#id_nombre", NOMBRE_PRAI + " (piloto)")
    page.click("button:has-text('Guardar programa')")
    expect(_mensajes(page)).to_contain_text("Programa «PRAI» actualizado")
    prai.refresh_from_db()
    assert prai.nombre.endswith("(piloto)")
    assert prai.history.first().history_user.username == "admin"

    # La clave de un programa con historial no cambia.
    cc = Programa.objects.get(clave="CC")
    page.goto(f"{base}/administracion/programas/{cc.pk}/editar/")
    page.fill("#id_clave", "CCX")
    page.click("button:has-text('Guardar programa')")
    expect(_mensajes(page)).to_contain_text("no se puede cambiar")
    cc.refresh_from_db()
    assert cc.clave == "CC"

    # === Tramo 4: convocatoria del programa sin reglas ===
    page.goto(f"{base}/administracion/convocatorias/nueva/")
    page.select_option("#id_programa", str(prai.pk))
    page.fill("#id_anio", "2026")
    page.select_option("#id_estado", EstadoConvocatoria.PUBLICADA)
    page.fill("#id_titulo", "Convocatoria 2026 · PRAI")
    page.fill("#id_fap", "2026-12-15")
    page.fill("#id_fcie", "2026-12-01")
    page.click("button[value=guardar]")
    expect(_mensajes(page)).to_contain_text("cierre de recepción no puede ser anterior")
    page.fill("#id_fap", "2026-12-01")
    page.fill("#id_fcie", "2026-12-20")
    page.click("button[value=guardar]")
    expect(_mensajes(page)).to_contain_text("no tiene reglas cargadas")  # «Abrir recepción» sigue marcada
    page.uncheck("#id_abre_recepcion")
    page.click("button[value=guardar]")
    expect(_mensajes(page)).to_contain_text("Convocatoria «Convocatoria 2026 · PRAI» creada")
    conv = Convocatoria.objects.get(programa=prai, anio=2026)
    assert conv.estado == EstadoConvocatoria.PUBLICADA and conv.abre_recepcion is False

    # Una segunda convocatoria del mismo programa y año no se crea.
    page.goto(f"{base}/administracion/convocatorias/nueva/")
    page.select_option("#id_programa", str(prai.pk))
    page.fill("#id_anio", "2026")
    page.fill("#id_titulo", "Repetida")
    page.click("button[value=guardar]")
    expect(_mensajes(page)).to_contain_text("Ya existe una convocatoria de PRAI para 2026")

    # === Tramo 5: documento oficial y pregunta frecuente ===
    page.goto(f"{base}/administracion/convocatorias/{conv.pk}/editar/")
    page.fill("input[name=doc_titulo]", "Reglas de Operación 2026")
    page.fill("input[name=doc_url]", "https://probosque.edomex.gob.mx/reglas_prai_2026.pdf")
    page.fill("input[name=doc_formato]", "pdf")
    page.click("button:has-text('Agregar documento')")
    expect(_mensajes(page)).to_contain_text("Documento «Reglas de Operación 2026» agregado")
    page.fill("input[name=bloque_titulo]", "¿Quién puede participar?")
    page.fill("textarea[name=bloque_contenido]", "Ejidos con **superficie afectada**. <script>alert(1)</script>")
    page.check("#id_bfaq")
    page.click("button:has-text('Agregar bloque')")
    expect(_mensajes(page)).to_contain_text("Bloque «¿Quién puede participar?» agregado")

    # === Tramo 6: vista previa y página pública ===
    page.goto(f"{base}/administracion/convocatorias/{conv.pk}/vista-previa/")
    expect(page.locator("body")).to_contain_text("¿Quién puede participar?")
    assert "<script>alert(1)</script>" not in page.content()

    page.context.clear_cookies()
    page.goto(f"{base}/convocatorias/")
    expect(page.locator("body")).to_contain_text("PRAI")
    page.goto(f"{base}/convocatorias/PRAI/")
    expect(page.locator("body")).to_contain_text("Reglas de Operación 2026")
    expect(page.locator("a:has-text('Abrir PDF')")).to_have_attribute("href", re.compile(r"^https://probosque"))

    # Sin reglas, el programa no aparece en la ventanilla.
    entrar("del_amecameca")
    assert not any("Incendiadas" in o for o in _opciones_ejercicio(page, base))

    # === Tramo 7: duplicar al año siguiente ===
    entrar("admin")
    page.goto(f"{base}/administracion/convocatorias/{conv.pk}/editar/")
    page.click("button:has-text('Duplicar al año siguiente')")
    expect(_mensajes(page)).to_contain_text("Convocatoria duplicada para 2027 en borrador")
    conv_2027 = Convocatoria.objects.get(programa=prai, anio=2027)
    assert conv_2027.estado == EstadoConvocatoria.BORRADOR
    assert conv_2027.documentos.count() == 1 and conv_2027.bloques.count() == 1
    page.goto(f"{base}/administracion/convocatorias/{conv.pk}/editar/")
    page.click("button:has-text('Duplicar al año siguiente')")
    expect(_mensajes(page)).to_contain_text("Ya existe una convocatoria de PRAI para 2027")

    # === Tramo 8: borrar una convocatoria sin solicitudes; archivar una con solicitudes ===
    page.goto(f"{base}/administracion/convocatorias/{conv_2027.pk}/editar/")
    page.click("button:has-text('Eliminar o archivar')")
    expect(_mensajes(page)).to_contain_text("Convocatoria eliminada")
    assert not Convocatoria.objects.filter(pk=conv_2027.pk).exists()

    from convocatorias import servicios as conv_srv
    from recepcion import servicios as rec_srv

    ej_cc = Ejercicio.objects.get(programa=cc, anio=2026)
    admin = Usuario.objects.get(username="admin")
    conv_cc = Convocatoria.objects.filter(programa=cc, anio=2026).first() or conv_srv.guardar_convocatoria(
        admin, programa=cc, anio=2026, titulo="Convocatoria 2026 · Capturando Carbono",
        estado=EstadoConvocatoria.PUBLICADA, abre_recepcion=True,
    )
    rec_srv.registrar_solicitud(Usuario.objects.get(username="del_amecameca"), rec_srv.DatosSolicitud(
        ejercicio=ej_cc, municipio=Municipio.objects.get(nombre="Amecameca"), nombre_predio="Predio CRUD",
        tipo_persona=ej_cc.tipos_persona.get(clave="fisica"), modalidad=ej_cc.modalidades.get(clave="reforestacion"),
        solicitante_nombre="Persona Solicitante de Prueba", solicitante_tipo="fisica",
    ))
    page.goto(f"{base}/administracion/convocatorias/{conv_cc.pk}/editar/")
    page.click("button:has-text('Eliminar o archivar')")
    expect(_mensajes(page)).to_contain_text("se archivó en lugar de borrarse")
    conv_cc.refresh_from_db()
    assert conv_cc.estado == EstadoConvocatoria.ARCHIVADA

    # === Tramo 9: desactivar quita el programa de la ventanilla y de la página pública; reactivarlo lo regresa ===
    page.goto(f"{base}/administracion/programas/{cc.pk}/editar/")
    page.click("button:has-text('Eliminar o desactivar')")
    expect(_mensajes(page)).to_contain_text("solo se desactivó")
    cc.refresh_from_db()
    assert cc.activo is False
    entrar("del_amecameca")
    assert not any("Capturando Carbono" in o for o in _opciones_ejercicio(page, base))
    entrar("admin")
    page.goto(f"{base}/administracion/programas/{cc.pk}/editar/")
    page.check("#id_activo")
    page.click("button:has-text('Guardar programa')")
    expect(_mensajes(page)).to_contain_text("Programa «CC» actualizado")
    entrar("del_amecameca")
    # La ventanilla respeta la convocatoria (W-63): archivada no recibe; al publicarla de nuevo, sí.
    assert not any("Capturando Carbono" in o for o in _opciones_ejercicio(page, base))
    entrar("admin")
    page.goto(f"{base}/administracion/convocatorias/{conv_cc.pk}/editar/")
    page.select_option("#id_estado", EstadoConvocatoria.PUBLICADA)
    page.click("button[value=guardar]")
    expect(_mensajes(page)).to_be_visible()
    entrar("del_amecameca")
    assert any("Capturando Carbono" in o for o in _opciones_ejercicio(page, base))

    # PRAI con convocatoria publicada: solo se desactiva y su ficha deja de verse.
    entrar("admin")
    page.goto(f"{base}/administracion/programas/{prai.pk}/editar/")
    page.click("button:has-text('Eliminar o desactivar')")
    expect(_mensajes(page)).to_contain_text("solo se desactivó")
    page.context.clear_cookies()
    assert page.goto(f"{base}/convocatorias/PRAI/").status == 404

    # === Tramo 10: sin convocatorias ni ejercicios, el programa se elimina ===
    entrar("admin")
    page.goto(f"{base}/administracion/convocatorias/{conv.pk}/editar/")
    page.click("button:has-text('Eliminar o archivar')")
    expect(_mensajes(page)).to_contain_text("Convocatoria eliminada")
    page.goto(f"{base}/administracion/programas/{prai.pk}/editar/")
    page.click("button:has-text('Eliminar o desactivar')")
    expect(_mensajes(page)).to_contain_text("Programa «PRAI» eliminado")
    assert not Programa.objects.filter(clave="PRAI").exists()
    expect(page.locator("table.table-hover")).not_to_contain_text("PRAI")
