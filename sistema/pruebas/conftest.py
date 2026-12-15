"""Fixtures comunes. Los catálogos (municipios, Delegaciones, estados, reglas de CC) se cargan con los
mismos comandos que usa el sistema, a partir de reglas/*.json y datos/*.json."""
import io
import json
import os
import re
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from nucleo.catalogos import cargar_catalogos, cargar_reglas_disponibles
from nucleo.demo import CONTRASENA_DEMO, _pdf_demo, crear_usuarios
from nucleo.models import Ejercicio, Municipio, Usuario

# La demostración toma por fecha de corte el día de la carga (D-32); las pruebas la fijan en la fecha de corte de referencia
# para ser deterministas (las que prueban otra la cambian con monkeypatch).
os.environ["DEMO_FECHA_CORTE"] = "2026-11-19"

RAIZ_SISTEMA = Path(__file__).resolve().parents[1]
ESPECIFICACION = RAIZ_SISTEMA / "especificacion"


# Pruebas que tardan de 20 s a 2 min solas (cargan la demostración completa o generan cientos de solicitudes): arrancan
# primero para que, en paralelo, no quede una sola al final con los demás procesos desocupados, y su límite es de 900 s.
# Con 10 procesos tardan unas tres veces más (U17, 12-dic-2026: volumen 100 s sola y más de 300 s en paralelo; P-33,
# 59 s y 227 s) por la espera de la base; no están colgadas, así que el límite ordinario tumbaba el proceso.
PESADAS = ("test_nucleo_volumen.py", "test_nucleo_reloj_demo.py", "test_correcciones_d38.py",
           "test_nucleo_apps_contrato_pagos.py::test_nucleo_demo_deja_aprobadas", "test_cierre_tecnico_interfaz.py::test_p_33",
           "test_nucleo_generador.py", "e2e/test_recorrido_sprint_", "e2e/test_guia_")
LIMITE_PESADAS = 900


def pytest_collection_modifyitems(items):
    """Todo lo que usa Playwright (fixture `page` o `live_server`, o está en pruebas/e2e) lleva el marcador
    `navegador`; esas pruebas van al final porque live_server vacía la base al terminar. Dentro de cada grupo, las
    ``PESADAS`` van primero, intercaladas con ligeras. Las ``PESADAS``, y con PDF_REAL=1 todas, tienen 900 s de límite
    en lugar de los 300 s de pytest.ini: la demostración con PDF verdaderos tarda ~5 min en cargar con 10 procesos, y el
    límite en modo «thread» no reprueba la prueba sino que termina el proceso completo («node down» en xdist)."""
    real = pdf_real_forzado()
    for it in items:
        if "e2e" in str(it.fspath) or {"page", "live_server"} & set(getattr(it, "fixturenames", ())):
            it.add_marker(pytest.mark.navegador)
        if it.get_closest_marker("timeout") is None and (real or any(p in it.nodeid for p in PESADAS)):
            it.add_marker(pytest.mark.timeout(LIMITE_PESADAS))
    ordenadas = []
    for navegador in (False, True):
        grupo = [it for it in items if (it.get_closest_marker("navegador") is not None) is navegador]
        pesadas = [it for it in grupo if any(p in it.nodeid for p in PESADAS)]
        ligeras = [it for it in grupo if it not in pesadas]
        # Intercaladas (pesada, ligera, pesada…): xdist reparte de dos en dos (docker/pruebas.sh) y así cada proceso
        # recibe una pesada y no dos.
        for i, pesada in enumerate(pesadas):
            ordenadas += [pesada] + ligeras[i:i + 1]
        ordenadas += ligeras[len(pesadas):]
    items[:] = ordenadas


def asegurar_catalogos():
    if not Municipio.objects.exists():
        cargar_catalogos()
        cargar_reglas_disponibles()
        # Las pruebas usan las reglas de 2026 con la fecha del día: si se corren después del fin del programa (D-47),
        # se alarga en la base de pruebas para que la ventanilla siga recibiendo solicitudes.
        hoy = timezone.localdate()
        Ejercicio.objects.filter(fecha_fin__lt=hoy).update(fecha_fin=hoy.replace(year=hoy.year + 1))
    if not Usuario.objects.filter(username="del_amecameca").exists():
        crear_usuarios()


def pdf_real_forzado():
    """PDF_REAL=1 obliga a renderizar con WeasyPrint en toda la batería (se corre antes de cada entrega)."""
    return os.environ.get("PDF_REAL", "").strip().lower() in ("1", "true", "si", "sí", "yes")


def _pdf_ligero(html):
    """Sustituto de WeasyPrint: un PDF mínimo válido (empieza con %PDF) con el texto visible del documento, para que
    cada documento tenga su propia huella y se pueda buscar su texto."""
    from nucleo.demo import _pdf_demo

    html = re.sub(r"(?is)<(?:style|head|script)[ >].*?</(?:style|head|script)>", " ", html)
    texto = re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", html)).strip()[:400]
    texto = texto.replace("\\", " ").replace("(", "[").replace(")", "]")
    return _pdf_demo(texto)


@pytest.fixture(autouse=True)
def pdf_ligero(request, monkeypatch):
    """Por omisión las pruebas no renderizan los PDF con WeasyPrint (4 a 8 s cada uno): usan `_pdf_ligero`.
    Conservan el render verdadero las marcadas `@pytest.mark.pdf_real`, las de navegador (descargan y abren
    documentos) y toda la batería con `PDF_REAL=1`."""
    if pdf_real_forzado() or request.node.get_closest_marker("pdf_real") or request.node.get_closest_marker("navegador"):
        return
    from nucleo import acuses

    monkeypatch.setattr(acuses, "_render_pdf", _pdf_ligero)


@pytest.fixture(autouse=True)
def convocatoria_de_demostracion_abierta(request, monkeypatch):
    """W-63: la ventanilla respeta el cierre de la convocatoria y el de demostración es el 20-dic-2026. Los recorridos de
    navegador registran con la fecha del día, así que después de ese cierre lo alargan al fin del ejercicio."""
    if not request.node.get_closest_marker("navegador"):
        return
    from convocatorias import demo
    from convocatorias.models import Convocatoria

    cargar = demo.cargar_convocatorias_demo

    def _cargar():
        n = cargar()
        for c in Convocatoria.objects.filter(cierre_recepcion__lt=timezone.localdate(), ejercicio__isnull=False):
            Convocatoria.objects.filter(pk=c.pk).update(cierre_recepcion=c.ejercicio.fecha_fin)
        return n

    monkeypatch.setattr(demo, "cargar_convocatorias_demo", _cargar)


@pytest.fixture(scope="session", autouse=True)
def archivos_temporales(tmp_path_factory):
    """Los archivos subidos y los acuses de las pruebas van a una carpeta temporal nueva."""
    from django.conf import settings

    settings.MEDIA_ROOT = str(tmp_path_factory.mktemp("archivos"))


@pytest.fixture(scope="session", autouse=True)
def hash_rapido():
    """Las contraseñas de demostración se cifran con MD5 solo en las pruebas (PBKDF2 tarda ~0.5 s por inicio de
    sesión). Va antes de crear los usuarios de la base de pruebas."""
    from django.test.utils import override_settings

    with override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]):
        yield


@pytest.fixture(scope="session")
def django_db_setup(hash_rapido, django_db_setup, django_db_blocker):
    """Carga los catálogos una sola vez en la base de pruebas (cada prueba corre en su transacción)."""
    with django_db_blocker.unblock():
        asegurar_catalogos()


@pytest.fixture
def catalogos(db):
    asegurar_catalogos()


@pytest.fixture
def cc(catalogos):
    return Ejercicio.objects.get(programa__clave="CC", anio=2026)


@pytest.fixture
def usuarios(catalogos):
    # Orden fijo (el de alta): sin él Postgres puede devolver las filas en otro orden con la carga de la batería y
    # las ayudas que toman «el primer usuario de la unidad» elegían a veces a la titular (pruebas intermitentes).
    return {u.username: u for u in Usuario.objects.select_related("unidad").order_by("id")}


def _leer_contexto(nombre):
    ruta = ESPECIFICACION / nombre
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def modelo():
    return _leer_contexto("modelo.json")


@pytest.fixture
def necesidades():
    return _leer_contexto("necesidades_v12.json")


def historia(modelo, hu):
    return next(h for h in modelo["historias"] if h["id"] == hu)


@pytest.fixture
def pdf():
    def _crear(nombre="documento.pdf"):
        from nucleo.demo import pdf_prueba

        return SimpleUploadedFile(nombre, pdf_prueba(nombre), content_type="application/pdf")
    return _crear


@pytest.fixture
def nueva_solicitud(cc, usuarios):
    """Registra una solicitud de CC con los servicios del sistema."""
    from recepcion import servicios

    def _crear(usuario="del_amecameca", municipio="Amecameca", tipo="fisica", modalidad="reforestacion",
               refrendo=False, nombre="Predio de prueba", **extra):
        datos = servicios.DatosSolicitud(
            ejercicio=cc, municipio=Municipio.objects.get(nombre=municipio), nombre_predio=nombre,
            tipo_persona=cc.tipos_persona.get(clave=tipo),
            modalidad=cc.modalidades.get(clave=modalidad) if modalidad else None,
            solicitante_nombre="Persona Solicitante de Prueba", solicitante_tipo=tipo if tipo != "dependencia_publica" else "juridica_colectiva",
            es_refrendo=refrendo, **extra,
        )
        return servicios.registrar_solicitud(usuarios[usuario], datos)
    return _crear


@pytest.fixture
def recepcion_en_marzo():
    """Las solicitudes que se registren en la prueba quedan recibidas el 2-mar-2026 a las 10:00.

    Desde W-69 parte 2 la visita y el levantamiento del polígono no pueden ser anteriores a la recepción. Las pruebas de
    ubicación y de campo usan fechas fijas de marzo y abril de 2026, así que la recepción se fija antes de ellas."""
    from datetime import datetime

    from django.db.models.signals import post_save

    from nucleo.models import Expediente

    momento = timezone.make_aware(datetime(2026, 3, 2, 10, 0))

    def _recibir_en_marzo(sender, instance, created, **kwargs):
        if created:
            Expediente.objects.filter(pk=instance.pk).update(fecha_recepcion=momento)
            instance.fecha_recepcion = momento

    post_save.connect(_recibir_en_marzo, sender=Expediente, dispatch_uid="recepcion_en_marzo")
    yield momento
    post_save.disconnect(sender=Expediente, dispatch_uid="recepcion_en_marzo")


@pytest.fixture
def contrasena():
    return CONTRASENA_DEMO
