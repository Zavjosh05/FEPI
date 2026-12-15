"""HU-1.1 · Cada programa emite su solicitud llena con el formato que le corresponde (W-70, A3)."""
from io import BytesIO
from zipfile import ZipFile

import pytest
from django.urls import reverse
from pypdf import PdfReader

from nucleo import escenario
from nucleo.models import Ejercicio


def _texto(pdf):
    # Conservar letras, acentos y signos aunque el PDF divida una celda en varias líneas.
    return "".join("".join(p.extract_text().split()) for p in pdf.pages)


@pytest.mark.pdf_real
@pytest.mark.parametrize("clave,perfil,formato,apartado", [
    ("CC", 0, "FO-PB-501-A", "III.d) Capturando Carbono"),
    ("PS", 0, "FO-PB-501-A", "III.c) Plantaciones Sustentables"),
    ("RHF", 0, "FO-PB-501-A", "III.b) Restauración Hidrológico-Forestal"),
    ("PSA", 0, "FO-PB-501-A", "III.a) PSAHEM"),
    ("MFS", 0, "FO-PB-501-B", "a) Estudios Técnicos Forestales"),
    ("MFS", 1, "FO-PB-501-B", "b) Certificación Internacional FSC"),
    ("PEG", 0, "SOLICITUD-PEG", "Persona propuesta como Guardabosque"),
])
def test_hu_1_1_formato_de_la_solicitud(client, catalogos, usuarios, tmp_path, clave, perfil, formato, apartado):
    ejercicio = Ejercicio.objects.get(programa__clave=clave, anio=2026)
    ejemplo = escenario.SOLICITUDES[clave][perfil]
    with escenario._paso("2026-03-24"):
        exp = escenario._registrar(usuarios, ejercicio, ejemplo, 1)

    client.force_login(usuarios[ejemplo.delegacion])
    url = reverse("recepcion:solicitud_generada_pdf", args=[exp.folio])
    respuesta = client.get(url, {"descargar": 1})
    nombre = f"Solicitud_{clave}-{exp.folio}.pdf"
    assert respuesta.status_code == 200 and nombre in respuesta["Content-Disposition"]
    archivo = tmp_path / nombre
    archivo.write_bytes(respuesta.content)
    pdf = PdfReader(archivo)
    texto = _texto(pdf)
    assert formato in texto and exp.folio in texto
    assert "".join(ejemplo.predio.split()) in texto
    assert "".join(apartado.split()) in texto
    assert "Checklistdedocumentospresentados" in texto
    assert "DECLARATORIA" in texto
    for otro in {"FO-PB-501-A", "FO-PB-501-B", "SOLICITUD-PEG"} - {formato}:
        assert otro not in texto
    if clave == "PEG":
        assert "FO-PB-502" not in texto
        assert "".join(exp.persona_beneficiaria.nombre.split()) in texto
        assert "PEG-REQ-14" not in texto
    else:
        assert "FO-PB-502" in texto
        assert texto.index("I.Datosgenerales") < texto.index("II.") < texto.index("III.") < texto.index("IV.")
    if clave == "MFS":
        assert "MFS-REQ-30" not in texto
        if perfil == 0:
            assert "PrestadordeServiciosForestalespropuesto" in texto
            assert "prestador@example.com" in texto
        else:
            assert "PrestadordeServiciosForestalespropuesto" not in texto
    if clave in {"CC", "MFS", "PEG"} and perfil == 0:
        # Comprobar las tres plantillas también en el ZIP, no solo el nombre del archivo.
        paquete = client.get(reverse("nucleo:expediente_digital_zip", args=[exp.folio]))
        assert paquete.status_code == 200
        with ZipFile(BytesIO(paquete.content)) as zip_pdf:
            ruta, = [n for n in zip_pdf.namelist() if n.endswith(nombre)]
            assert _texto(PdfReader(BytesIO(zip_pdf.read(ruta)))) == texto


def test_hu_1_1_formato_incompatible_no_genera_otra_solicitud(client, nueva_solicitud, usuarios):
    exp = nueva_solicitud()
    exp.datos_solicitud = {"formato": "FO-PB-501-B"}
    exp.save(update_fields=["datos_solicitud"])
    client.force_login(usuarios["del_amecameca"])
    for vista in ("recepcion:solicitud_generada_pdf", "nucleo:expediente_digital_zip"):
        respuesta = client.get(reverse(vista, args=[exp.folio]))
        assert respuesta.status_code == 409
        assert "revisar el formato" in respuesta.content.decode()
