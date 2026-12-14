"""U44 · RHF modalidad dos, desde ventanilla hasta el cierre del mismo folio."""
import pytest

from ._guia import captura as datos_guia
from .test_guia_ps import recorrer_con_vale


@pytest.mark.django_db(transaction=True)
def test_hu_3_4_guia_rhf_con_vale_y_dos_pagos(datos_e2e, page, live_server, entrar, captura, tmp_path):
    recorrer_con_vale(page, live_server, entrar, captura, tmp_path, "RHF", _datos().__getitem__)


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
