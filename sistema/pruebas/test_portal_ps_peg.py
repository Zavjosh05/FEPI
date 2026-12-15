"""HU-4.1 · W-69. Primer acceso en PS y PEG con el acuse que se emitió al firmar."""
import re
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from threading import Barrier

import pypdfium2 as pdfium
import pytest
from django.core.exceptions import ValidationError
from django.db import connections
from django.test import Client

from portal import cuentas
from portal.models import CuentaExterna

from .fixtures_m3 import aprobadas, delegado_de, en_delegacion, modelo_validado, notificadas  # noqa: F401
from .fixtures_m4 import CONTRASENA_PORTAL, CURPS
from .test_portal import _firmar

pytestmark = [pytest.mark.django_db, pytest.mark.parametrize("programa", ["PS", "PEG"])]


def _preparar_firma(en_delegacion, programa):
    _, (exp,) = en_delegacion(programa)
    if programa == "PS":
        exp.solicitante.curp = CURPS["PS"]
        exp.solicitante.save(update_fields=["curp"])
    return exp


def _firmar_con_cuenta(usuarios, exp):
    # En PEG el núcleo solicita y la persona Guardabosque recibe el acceso.
    assert not exp.acuses.filter(tipo="alta_portal").exists()
    _firmar(usuarios, exp)
    acuse = exp.acuses.get(tipo="alta_portal")
    acceso = exp.accesos_portal.get()
    assert acceso.acuse == acuse and acceso.cuenta.persona == exp.beneficiaria
    assert acceso.cuenta.usuario.username == exp.beneficiaria.curp
    evento = exp.eventos.get(tipo="alta_portal", acuse=acuse, usuario=delegado_de(usuarios, exp))
    assert exp.beneficiaria.curp not in evento.descripcion and exp.beneficiaria.nombre not in evento.descripcion
    return acuse


def _codigo(acuse):
    return dict(acuse.contenido["renglones"])["Código de primer acceso (un solo uso)"]


def _activar(client, curp, codigo, confirmacion=CONTRASENA_PORTAL):
    return client.post("/portal/primer-acceso/", {
        "curp": curp, "codigo": codigo, "contrasena": CONTRASENA_PORTAL, "confirmacion": confirmacion,
    })


def _entrar(client, curp):
    r = client.post("/portal/entrar/", {"curp": curp, "contrasena": CONTRASENA_PORTAL})
    assert r.status_code == 302 and r.url == "/portal/"


@pytest.mark.pdf_real
def test_hu_4_1_codigo_del_pdf_y_reimpresion(programa, en_delegacion, usuarios, client, settings):
    """C01–C03, C05, C06 y C12. La reimpresión posterior no reactiva el código ni altera la contraseña."""
    settings.USAR_X_ACCEL = False
    exp = _preparar_firma(en_delegacion, programa)
    acuse = _firmar_con_cuenta(usuarios, exp)
    ventanilla = Client()
    ventanilla.force_login(delegado_de(usuarios, exp))
    descarga = ventanilla.get(f"/acuses/{acuse.folio}/?descargar=1")
    assert descarga.status_code == 200 and descarga["Content-Type"] == "application/pdf"
    with closing(pdfium.PdfDocument(b"".join(descarga.streaming_content))) as pdf:
        texto = " ".join(pagina.get_textpage().get_text_bounded() for pagina in pdf)
    # Leer los datos visibles del PDF, sin regenerar el código ni pedir otro acceso.
    texto = " ".join(texto.split())
    curp = exp.beneficiaria.curp
    assert curp in texto
    assert "Código de primer acceso" in texto
    codigos = re.findall(r"\b[A-Z2-9]{4}-[A-Z2-9]{4}\b", texto)
    impreso, = [valor for valor in codigos if valor == _codigo(acuse)]
    r = _activar(client, curp, impreso.replace("-", ""))
    assert r.status_code == 302 and r.url == "/portal/"
    cuenta = CuentaExterna.objects.get()
    assert cuenta.activada_en and not cuenta.codigo_hash
    client.post("/portal/salir/")

    copia = ventanilla.get(f"/acuses/{acuse.folio}/imprimir/")
    assert copia.status_code == 200 and acuse.folio in copia.content.decode()
    assert impreso in copia.content.decode()
    assert exp.acuses.filter(tipo="alta_portal").count() == 1
    r = _activar(client, curp, impreso)
    assert r.status_code == 200 and r.context["error"] and "_auth_user_id" not in client.session
    _entrar(client, curp)
    assert client.get(f"/portal/expediente/{exp.folio}/").status_code == 200


def test_hu_4_1_rechaza_datos_incorrectos_y_separa_los_expedientes(programa, en_delegacion, usuarios, client):
    """C04, C07–C09. Ningún rechazo inicia sesión ni consume el código de cualquiera de las dos personas."""
    _, (exp, otro) = en_delegacion(programa, cuantas=2)
    if programa == "PS":
        for e, curp in zip((exp, otro), (CURPS["PS"], CURPS["CC"])):
            e.solicitante.curp = curp
            e.solicitante.save(update_fields=["curp"])
    acuse = _firmar_con_cuenta(usuarios, exp)
    ajeno = _firmar_con_cuenta(usuarios, otro)
    curp, codigo = exp.beneficiaria.curp, _codigo(acuse)
    for intento, confirmacion in [(codigo, CONTRASENA_PORTAL + "x"), ("0000-0000", CONTRASENA_PORTAL),
                                  (_codigo(ajeno), CONTRASENA_PORTAL)]:
        r = _activar(client, curp, intento, confirmacion)
        assert r.status_code == 200 and r.context["error"] and "_auth_user_id" not in client.session
        assert not CuentaExterna.objects.filter(activada_en__isnull=False).exists()
    assert _activar(client, curp, codigo).status_code == 302
    assert _activar(Client(), otro.beneficiaria.curp, _codigo(ajeno)).status_code == 302
    html = client.get("/portal/").content.decode()
    assert exp.folio in html and otro.folio not in html
    assert client.get(f"/portal/expediente/{exp.folio}/").status_code == 200
    assert client.get(f"/portal/expediente/{otro.folio}/").status_code == 404
    assert client.get(f"/portal/expediente/{exp.folio}/acuse/{acuse.folio}/").status_code == 404


def test_hu_4_1_nuevo_folio_misma_cuenta_activa(programa, en_delegacion, usuarios, client):
    """C13. Una persona recibe otro folio en un programa distinto y conserva su cuenta en ambos órdenes."""
    _, (ps,) = en_delegacion("PS")
    _, (peg,) = en_delegacion("PEG")
    ps.solicitante = peg.beneficiaria
    ps.save(update_fields=["solicitante"])
    primero, segundo = (ps, peg) if programa == "PS" else (peg, ps)
    original = _firmar_con_cuenta(usuarios, primero)
    curp = primero.beneficiaria.curp
    assert _activar(client, curp, _codigo(original)).status_code == 302
    client.post("/portal/salir/")
    cuenta = CuentaExterna.objects.get()

    nuevo = _firmar_con_cuenta(usuarios, segundo)
    assert CuentaExterna.objects.get() == cuenta
    assert not segundo.accesos_portal.get().cuenta.codigo_hash
    filas = dict(nuevo.contenido["renglones"])
    assert "Código de primer acceso (un solo uso)" not in filas
    assert "activa" in filas["Primer acceso"]
    assert "contraseña habitual" in nuevo.contenido["nota"] and "defina" not in nuevo.contenido["nota"]
    _entrar(client, curp)
    html = client.get("/portal/").content.decode()
    assert ps.folio in html and peg.folio in html


def test_hu_4_1_ayuda_y_consulta_no_restablecen_la_cuenta(programa, en_delegacion, usuarios, client):
    """C14. La consulta de respaldo no permite envíos ni vuelve a activar un código consumido."""
    exp = _preparar_firma(en_delegacion, programa)
    acuse = _firmar_con_cuenta(usuarios, exp)
    curp = exp.beneficiaria.curp
    assert _activar(client, curp, _codigo(acuse)).status_code == 302
    client.post("/portal/salir/")
    ayuda = client.get("/portal/entrar/").content.decode()
    assert "último acuse" in ayuda and "no restablece su contraseña" in ayuda
    consulta = dict(acuse.contenido["renglones"])["Consulta sin cuenta"].split()[-1]
    detalle = client.post("/portal/consulta/", {"folio": exp.folio, "codigo": consulta}, follow=True)
    assert detalle.status_code == 200 and detalle.context["con_cuenta"] is False
    assert 'id="form-envio-portal"' not in detalle.content.decode()
    assert _activar(client, curp, _codigo(acuse)).context["error"]
    assert "_auth_user_id" not in client.session
    _entrar(client, curp)


@pytest.mark.django_db(transaction=True)
def test_hu_4_1_solo_un_envio_simultaneo_activa_la_cuenta(programa, en_delegacion, usuarios):
    exp = _preparar_firma(en_delegacion, programa)
    codigo = _codigo(_firmar_con_cuenta(usuarios, exp))
    curp = exp.beneficiaria.curp
    inicio = Barrier(2, timeout=10)

    def activar(indice):
        try:
            inicio.wait()
            cuentas.primer_acceso(curp, codigo, CONTRASENA_PORTAL + str(indice))
            return True
        except ValidationError as error:
            assert "ya se usó" in str(error)
            return False
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as grupo:
        resultados = list(grupo.map(activar, range(2)))
    assert sum(resultados) == 1
    titular = CuentaExterna.objects.get().usuario
    assert titular.check_password(CONTRASENA_PORTAL + str(resultados.index(True)))
