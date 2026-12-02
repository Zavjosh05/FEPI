"""Genera los documentos de prueba del sprint 2 (contrato firmado, carta compromiso, comprobante de cuenta y documentos de
sesión). Los polígonos, los PDF de requisitos y las fichas de solicitudes son los del sprint 1 (`documentacion/3_sprints/sprint_1/datos_prueba/`).

Se corre desde la raíz del repositorio con el entorno de la Calculadora (no necesita bibliotecas):

    python documentacion/3_sprints/sprint_2/datos_prueba/generar_datos_prueba.py

Todo es ficticio y sin validez oficial.
"""
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[4]
SALIDA = pathlib.Path(__file__).resolve().parent / "documentos"

DOCUMENTOS = [
    ("contrato_firmado_de_prueba", "Contrato firmado (digitalizado)",
     "Se sube en «Registrar la firma» (Delegación, HU-3.3).\nEn un contrato real llevaría las firmas de las partes y el sello."),
    ("carta_compromiso_de_prueba", "Carta compromiso de la persona beneficiaria",
     "Se sube al entregar un Vale de Planta antes de firmar el contrato (HU-3.4)."),
    ("comprobante_cuenta_bancaria", "Comprobante de la cuenta bancaria",
     "Estado de cuenta ficticio. Se sube en la pestaña «Pagos» (HU-5.1) en CC, PS y RHF."),
    ("documento_de_sesion_casos_de_seguimiento", "Casos para la sesión de seguimiento",
     "Documento de la convocatoria de una sesión de seguimiento (HU-2.4)."),
    ("documento_de_sesion_instruccion_de_pago", "Instrucción de pago del Comité Técnico",
     "Documento de la sesión en la que se acuerda la instrucción de pago de PSAHEM (HU-2.4 y HU-5.1)."),
]


TIPOS = {
    "contrato_firmado_de_prueba": ("contrato_firmado", None, {}),
    "carta_compromiso_de_prueba": ("carta_compromiso", None, {}),
    "comprobante_cuenta_bancaria": ("documento_bancario", None, {}),
    "documento_de_sesion_casos_de_seguimiento": ("documento_sesion", "Casos para la sesión de seguimiento", {}),
    "documento_de_sesion_instruccion_de_pago": ("documento_sesion", "Instrucción de pago del Comité Técnico",
                                                {"programa": "Pago por Servicios Ambientales Hidrológicos",
                                                 "clave_programa": "PSA"}),
}


def generar():
    """Documentos con apariencia real y datos inventados (``sistema/nucleo/documentos_prueba.py``), de la persona del
    escenario A del sprint 1 (Teresa Aguilar Montes, Predio Las Palomas)."""
    sys.path.insert(0, str(RAIZ / "sistema"))
    from nucleo import documentos_prueba as dp

    SALIDA.mkdir(exist_ok=True)
    for archivo, _, _ in DOCUMENTOS:
        tipo, titulo, extra = TIPOS[archivo]
        (SALIDA / f"{archivo}.pdf").write_bytes(dp.pdf(tipo, titulo, **{**dp.EJEMPLO, **extra}))
    return [a for a, _, _ in DOCUMENTOS]


if __name__ == "__main__":
    print(len(generar()), "documentos en", SALIDA)
