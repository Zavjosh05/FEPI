"""U42 · MFS desde la ventanilla hasta el cierre: el entregable lo revisa la Dirección, sin visita de conclusión.

* **ETF** (estudio técnico, 70 % y 30 %): la guía de llenado con el ZIP del predio, la visita inicial del técnico, la firma con el
  contrato de servicios técnicos y la carta compromiso del prestador, la Bitácora y la segunda ministración.
* **FSC** (certificación, 50 % y 50 %): sin prestador en la firma y con la solicitud de auditoría como entregable.
"""
from decimal import Decimal

import pytest
from playwright.sync_api import expect

from nucleo.demo import pdf_prueba
from nucleo.models import Modalidad

from ._guia import abrir_visible, captura as datos_guia
from ._pasos_registro import preparar_envio
from .tramite_guia import Tramite

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]
BITACORA = "Copia de la Bitácora"
AUDITORIA = "auditoría"


def _datos(**cambios):
    registro = {c["name"]: c.get("enviar") for s in datos_guia("MFS")["registro"] for c in s["campos"]}
    ejercicio = registro["ejercicio"]
    datos = {
        "visita_asignar": {"tecnico": "Ing. Carlos Alberto Morales Reyes", "fecha_programada": "{manana}",
                           "lugar_reunion": "Cabecera municipal de Amecameca"},
        "visita_campo": {"importar": "02_visita_tecnica/puntos_visita_tecnica_amecameca.csv",
                         "resultado": "Verificado: coincide con el terreno declarado"},
        # El polígono levantado mide 119.94 ha: la superficie solicitada (120) ya no se puede declarar factible completa.
        "dictamen_tecnico": {"superficie_factible_ha": "119",
                             "motivo": "El predio tiene potencial para el estudio solicitado."},
        "dictamen_juridico": {"tipo_documento": "Escritura pública",
                              "superficie_documento_ha": registro["superficie_solicitada_ha"],
                              "motivo": "Titular y documentos revisados."},
        "comite_sesion": {"ejercicio": ejercicio, "caracter": "Ordinaria", "presupuesto": "5000000",
                          "lugar": "Sala de juntas", "orden_del_dia": "Quórum y aprobación de listados"},
        "notificacion": {"medio": "En persona", "observaciones": "Recibió el comisariado."},
        "modelo_contrato": {"programa": "MFS 2026", "base_ejercicio": ejercicio, "observaciones": "Modelo revisado."},
        "firma": {"firmante_nombre": "Roberto Martínez Cruz",
                  "archivo": "complementarios/contrato_adhesion_firmado_MFS.pdf",
                  "elementos": {
                      "contrato_servicios_tecnicos": ("complementarios/contrato_servicios_tecnicos_PSF_MFS.pdf",
                                                      "RFN-L3-PF-V2-0145-2021"),
                      "carta_compromiso_psf": ("complementarios/carta_compromiso_prestador_MFS.pdf", None)}},
        "oficio_cuenta": {"comprobante": "03_oficio_y_cuenta/comprobante_cuenta_mancomunada_MFS.pdf"},
        "pago_m1": {"referencia": "SPEI-MFS-2026-0001", "fecha_pago": "{hoy}"},
        "pago_m2": {"referencia": "SPEI-MFS-2026-0002", "fecha_pago": "{hoy}"},
    }
    return (datos | cambios).__getitem__


def test_hu_4_2_guia_mfs_etf_del_registro_al_cierre(datos_e2e, page, live_server, entrar, captura, tmp_path):
    t = Tramite(page, live_server, entrar, captura, tmp_path, "MFS", _datos())
    exp = t.registrar()
    assert exp.modalidad.clave == "etf_pmf_maderable_95_250"
    t.del_registro_a_la_ministracion_1()
    _del_entregable_al_cierre(t, BITACORA, "04_entregable_etf/bitacora_autorizacion_PMF_MFS.pdf", "bitacora_etf",
                              [Decimal("45500.00"), Decimal("19500.00")])


def test_hu_4_2_guia_mfs_fsc_del_registro_al_cierre(datos_e2e, page, live_server, entrar, captura, tmp_path):
    envio = preparar_envio("MFS")
    modalidad = Modalidad.objects.get(ejercicio_id=envio.datos["ejercicio"], clave="fsc_certificacion_manejo_grupal")
    envio.datos["modalidad"] = str(modalidad.pk)
    # La certificación grupal pide la autorización de aprovechamiento (MFS 8.1.1.2, XI B, fila 11) en lugar del terreno del estudio.
    envio.datos["doc_estado_MFS-REQ-21"] = "entregado"
    envio.archivos["doc_archivo_MFS-REQ-21"] = ("autorizacion_aprovechamiento.pdf", pdf_prueba("Autorización de aprovechamiento"))
    datos = _datos()
    firma = {k: v for k, v in datos("firma").items() if k != "elementos"}   # sin prestador de servicios técnicos
    visita = datos("visita_asignar") | {"terreno": "02_visita_tecnica/terreno_declarado_amecameca.geojson"}
    t = Tramite(page, live_server, entrar, captura, tmp_path, "MFS", _datos(firma=firma, visita_asignar=visita))
    exp = t.registrar(envio)
    assert exp.modalidad == modalidad
    t.del_registro_a_la_ministracion_1()
    _del_entregable_al_cierre(t, AUDITORIA, "04_entregable_etf/bitacora_autorizacion_PMF_MFS.pdf", "solicitud_auditoria_fsc",
                              [Decimal("300000.00")] * 2)   # acompañamiento 210,000, certificación 350,000 y administrador 40,000


def _del_entregable_al_cierre(t, entregable, ruta, tipo, importes):
    page, folio = t.page, t.folio
    # La Delegación recibe el entregable de esta modalidad y no puede registrar su resultado.
    t.abrir(t.deleg, "ejecucion")
    entrega = page.locator("#form-entrega")
    tipos = entrega.locator("[name=tipo] option").evaluate_all("os => os.map(o => o.value).filter(Boolean)")
    assert tipos == [tipo]
    entrega.locator("[name=tipo]").select_option(tipo)
    entrega.locator("[name=archivo]").set_input_files(t.archivo(ruta))
    entrega.locator("[name=persona_entrega]").fill("Roberto Martínez Cruz")
    entrega.locator("[name=descripcion]").fill("Entregable del apoyo.")
    with page.expect_navigation():
        entrega.locator("button[type=submit]").click()
    expect(page.locator("[data-prueba=comprobaciones]")).to_contain_text(entregable)
    expect(page.locator("#form-verificacion")).to_have_count(0)

    # Sin tarea de campo: el verificador no la recibe y al técnico no se le abre otra visita.
    t.entrar_en_campo("ver_amecameca", "verificacion")
    expect(page.locator("body")).not_to_contain_text(folio)
    t.entrar_en_campo("tec_amecameca", "campo")
    expect(page.locator("[data-prueba=lista-visitas-campo] .card", has_text=folio)).to_have_count(0)
    assert t.exp.visitas_campo.count() == 1

    # La Dirección revisa el entregable y registra el resultado.
    t.r.relevo(t.direc)
    abrir_visible(t.r, folio)
    t.r.siguiente_paso("Revisar el entregable y registrar el resultado")
    form = page.locator("#form-verificacion")
    expect(form).to_be_visible()
    documentos = form.locator("#id_tipo_documento option").evaluate_all("os => os.map(o => o.value).filter(Boolean)")
    assert documentos == ["revision_entregable"]
    # Es una revisión en gabinete: no pide fecha de visita, técnico ni superficie.
    for campo in ("fecha_visita", "tecnico", "superficie_verificada", "sobrevivencia"):
        expect(form.locator(f"#id_{campo}")).to_have_count(0)
    expect(page.locator("[data-prueba=titulo-verificacion]")).to_have_text("Revisión del entregable")
    form.locator("#id_tipo_documento").select_option("revision_entregable")
    form.locator("#id_archivo").set_input_files(t.archivo("05_revision_del_entregable/revision_entregable_MFS.pdf"))
    with page.expect_navigation():
        form.locator("button[type=submit]").click()
    expect(page.locator("[data-prueba=resultado-verificacion]")).to_have_text("Cumple lo comprometido")
    verificacion = t.exp.verificaciones.get()
    assert verificacion.unidad.tipo == "direccion"
    assert verificacion.fecha_visita is None and verificacion.superficie_verificada_ha is None

    t.ministrar(2)
    t.cerrar()
    t.comprobar_pagos(importes)
