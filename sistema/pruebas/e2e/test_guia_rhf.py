"""U44 · RHF desde ventanilla hasta el cierre, con y sin entrega de planta."""
import pytest
from playwright.sync_api import expect

from nucleo.models import Modalidad

from ._guia import captura as datos_guia, carpeta
from ._pasos_registro import preparar_envio
from .test_guia_ps import recorrer_ps_rhf

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.navegador]


def test_hu_3_4_guia_rhf_con_vale_y_dos_pagos(datos_e2e, page, live_server, entrar, captura, tmp_path):
    datos = _datos()
    datos["visita_asignar"].update(en_cola=True, terreno="02_visita_tecnica/poligono_valido_amecameca.geojson")
    exp = recorrer_ps_rhf(page, live_server, entrar, captura, tmp_path, "RHF", datos.__getitem__)

    assert exp.modalidad.clave == "rfi_modalidad_dos"
    assert exp.visitas_campo.get().documento_terreno.clave == "terreno_declarado"
    assert exp.vales.get().total_entregado == 4800
    _comprobar_saldo(page, exp)
    vale = page.locator("[data-prueba=saldo-planta]")
    expect(vale).to_contain_text("4800 piezas entregadas")
    expect(vale.locator("strong").last).to_have_text("0 piezas")


def test_hu_3_4_guia_rhf_modalidad_uno_sin_vale(datos_e2e, page, live_server, entrar, captura, tmp_path):
    # La misma superficie en modalidad uno exige el proyecto técnico inicial (RHF 8.1.1.2 i.1).
    envio = preparar_envio("RHF")
    modalidad = Modalidad.objects.get(ejercicio_id=envio.datos["ejercicio"], clave="rfi_modalidad_uno")
    envio.datos["modalidad"] = str(modalidad.pk)
    envio.datos["din_rhf_mod_uno_ha"] = envio.datos.pop("din_rhf_mod_dos_ha")
    envio.datos.pop("doc_estado_RHF-REQ-23")
    envio.datos["doc_estado_RHF-REQ-22"] = "entregado"
    proyecto = carpeta("RHF") / "complementarios/ptrfi_proyecto_tecnico_RHF.pdf"
    envio.archivos["doc_archivo_RHF-REQ-22"] = (proyecto.name, proyecto.read_bytes())

    exp = recorrer_ps_rhf(page, live_server, entrar, captura, tmp_path, "RHF", _datos().__getitem__,
                          envio=envio, con_vale=False)
    assert exp.modalidad == modalidad
    assert not exp.vales.exists()
    _comprobar_saldo(page, exp)
    expect(page.locator("[data-prueba=saldo-planta]")).to_have_count(0)


def _comprobar_saldo(page, exp):
    """Contrastar el folio cerrado con las tarifas y los porcentajes de RHF 7.2.1.1 y 7.2.1.2."""
    verificacion = exp.verificaciones.get()
    assert verificacion.resultado == "cumple" and verificacion.superficie_verificada_ha == 8
    total = 8 * exp.ejercicio.montos.get(modalidad=exp.modalidad).monto
    reglas = exp.ejercicio.ministraciones.filter(regimen=exp.modalidad.clave).order_by("numero")
    pagos = exp.solicitudes_pago.order_by("ministracion").values_list("ministracion", "importe", "pago__importe")
    assert [m.numero for m in reglas] == [1, 2]
    assert list(pagos) == [(m.numero, total * m.porcentaje / 100, total * m.porcentaje / 100) for m in reglas]
    page.locator("a[data-pestana=pagos]").click()
    expect(page.locator(".folio-titulo")).to_have_text(exp.folio)
    expect(page.locator("[data-prueba=saldo-pago] dd")).to_have_text([f"${total:,.2f}", f"${total:,.2f}", "$0.00"])


def _datos():
    registro = {c["name"]: c.get("enviar") for s in datos_guia("RHF")["registro"] for c in s["campos"]}
    ejercicio = registro["ejercicio"]
    return {
        "visita_asignar": {"tecnico": "Ing. Carlos Alberto Morales Reyes", "fecha_programada": "{manana}",
                           "lugar_reunion": "Cabecera municipal de Amecameca"},
        "visita_campo": {"importar": "02_visita_tecnica/puntos_visita_tecnica_amecameca.csv",
                         "resultado": "Verificado: coincide con el terreno declarado"},
        "dictamen_tecnico": {"superficie_factible_ha": "8", "motivo": "Restauración integral en ocho hectáreas."},
        "dictamen_juridico": {"tipo_documento": "Escritura pública", "superficie_documento_ha": "8",
                              "motivo": "Titular y documentos revisados."},
        "comite_sesion": {"ejercicio": ejercicio, "caracter": "Ordinaria", "presupuesto": "5000000",
                          "lugar": "Sala de juntas", "orden_del_dia": "Quórum y aprobación de listados"},
        "notificacion": {"medio": "En persona", "observaciones": "Recibió el comisariado."},
        "modelo_contrato": {"programa": "RHF 2026", "base_ejercicio": ejercicio, "observaciones": "Modelo revisado."},
        "firma": {"firmante_nombre": registro["com_presidente_nombre"], "archivo": "03_firma/contrato_firmado_RHF.pdf"},
        "vale_planta": {"propuesta": "4800", "vivero": "Vivero Forestal de demostración (personal con usuario)",
                        "pino_patula": "3000", "oyamel": "1800"},
        "salida_planta": {"salida_1": "Pino patula · 3000", "salida_2": "Oyamel · 1800"},
        "oficio_cuenta": {"comprobante": "complementarios/comprobante_cuenta_mancomunada_RHF.pdf"},
        "pago_m1": {"referencia": "SPEI-RHF-2026-0001", "fecha_pago": "{hoy}"},
        "verificacion": {"tipo_documento": "Formato de verificación",
                         "archivo": "complementarios/formato_verificacion_campo_RHF.pdf",
                         "superficie_verificada": "8", "sobrevivencia": "85"},
        "pago_m2": {"referencia": "SPEI-RHF-2026-0002", "fecha_pago": "{hoy}"},
    }
