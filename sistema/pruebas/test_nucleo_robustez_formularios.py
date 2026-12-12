"""Paso 16 (Punto 8): prueba de robustez de formularios y rutas POST/HTMX del sistema.

Recorre automáticamente todas las rutas del sistema (recepcion, dictamen, contrato, pagos, ejecucion,
seguimiento, convocatorias, administracion, portal y nucleo) enviando cuerpos vacíos, tipos equivocados,
textos de 10 000 caracteres, fechas imposibles, decimales con coma, archivos vacíos o con extensión falsa
y cadenas HTML/JS; exige que ninguna devuelva HTTP 500 ni excepción no controlada.
"""
import re

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import URLPattern, URLResolver, get_resolver, reverse

from convocatorias.models import Convocatoria
from nucleo.models import Programa, Unidad

pytestmark = pytest.mark.django_db

ESTADOS_ACEPTABLES = {200, 204, 302, 400, 403, 404, 405, 422}


def _cargas_hostiles():
    texto_largo = "X" * 10000
    xss = "<script>alert(1)</script><img src=x onerror=alert(1)>"
    return [
        ("vacio", {}),
        ("tipos_equivocados", {
            "ejercicio": "no_es_entero",
            "tipo_persona": "abc",
            "modalidad": "xyz",
            "municipio": "no_mun",
            "predio_existente": "???",
            "superficie_solicitada_ha": "muchas",
            "tecnico": "invalido",
            "programa": "invalido",
            "unidad": "invalido",
            "anio": "dosmil",
        }),
        ("texto_10000", {
            "nombre_predio": texto_largo,
            "solicitante_nombre": texto_largo,
            "localidad": texto_largo,
            "observaciones": texto_largo,
            "motivo": texto_largo,
            "titulo": texto_largo,
            "nombre": texto_largo,
            "username": texto_largo,
        }),
        ("fechas_imposibles", {
            "fecha": "2026-02-31",
            "fecha_programada": "9999-99-99",
            "fecha_realizada": "no-es-fecha",
            "fecha_levantamiento": "2026-13-45",
            "fecha_inicio": "0000-00-00",
            "fecha_fin": "31/02/2026",
            "fecha_documento": "ayer",
            "sol_fecha_nacimiento": "2026-02-30",
        }),
        ("decimales_coma_y_negativos", {
            "superficie_solicitada_ha": "12,5",
            "superficie_aprobada_ha": "-99,99",
            "monto": "NaN",
            "presupuesto": "Infinity",
            "sobrevivencia_pct": "-10,5",
            "puntaje": "1e999",
        }),
        ("archivo_vacio_y_falso", {
            "archivo": SimpleUploadedFile("vacio.pdf", b"", content_type="application/pdf"),
            "poligono_predio_archivo": SimpleUploadedFile("falso.geojson", b"%PDF-1.4 %%EOF", content_type="application/json"),
            "doc_archivo_CC-REQ-06": SimpleUploadedFile("malo.pdf", b"<script>alert(1)</script>", content_type="application/pdf"),
            "firma_cer": SimpleUploadedFile("cer.cer", b"basura", content_type="application/octet-stream"),
        }),
        ("html_js", {
            "nombre_predio": xss,
            "solicitante_nombre": xss,
            "observaciones": xss,
            "motivo": xss,
            "contenido_md": xss,
            "resumen": xss,
            "criterios": xss,
        }),
    ]


def _descubrir_rutas(exp, rev, cc):
    """Recorre el URLResolver de Django y resuelve todas las rutas de la aplicación."""
    prog = Programa.objects.first()
    conv = Convocatoria.objects.first()
    uni = Unidad.objects.first()
    acuse = exp.acuses.first()

    rutas = []

    def _recorrer(patrones, prefijo=""):
        for p in patrones:
            if isinstance(p, URLResolver):
                seg = str(p.pattern)
                if seg.startswith("admin/"):
                    continue
                _recorrer(p.url_patterns, prefijo + seg)
            elif isinstance(p, URLPattern):
                cruda = prefijo + str(p.pattern)
                if cruda.endswith("salir/") or cruda.startswith("static/") or "eliminar" in cruda:
                    continue
                # Sustituir convertidores <tipo:nombre>
                def _reemplazo(m):
                    nombre = m.group(2)
                    if "folio" in nombre and "acuse" in nombre:
                        return acuse.folio if acuse else "ACU-NOEXISTE"
                    if "folio" in nombre:
                        return exp.folio
                    if nombre == "clave":
                        return "CC"
                    if nombre == "anio":
                        return "2026"
                    if "requisito" in cruda:
                        return str(rev.pk)
                    if "programa" in cruda and prog:
                        return str(prog.pk)
                    if "convocatoria" in cruda and conv:
                        return str(conv.pk)
                    if "departamento" in cruda and uni:
                        return str(uni.pk)
                    return "1"

                url = "/" + re.sub(r"<([^:>]+):([^>]+)>", _reemplazo, cruda)
                url = re.sub(r"<([^>]+)>", "1", url)
                if "<" not in url and "(" not in url:
                    rutas.append(url)

    _recorrer(get_resolver().url_patterns)
    return sorted(set(rutas))


def test_nucleo_robustez_todas_las_rutas_post_nunca_devuelven_500(client, nueva_solicitud, usuarios, cc):
    """Ninguna ruta POST del sistema truena (HTTP 500) con entradas vacías, inválidas, largas o maliciosas."""
    exp = nueva_solicitud()
    rev = exp.revisiones.first()
    rutas = _descubrir_rutas(exp, rev, cc)
    assert len(rutas) >= 30, f"Se esperaban al menos 30 rutas descubiertas, solo hay {len(rutas)}"
    cargas = _cargas_hostiles()

    fallos = []
    for url in rutas:
        # Elegir un rol acorde a la ruta para que el POST llegue hasta la lógica real de la vista
        if url.startswith("/administracion/"):
            client.force_login(usuarios["admin"])
        elif url.startswith("/portal/"):
            client.logout()
        elif url.startswith("/dictamen/"):
            client.force_login(usuarios["dir_drff"])
        elif url.startswith("/contrato/") or url.startswith("/pagos/"):
            client.force_login(usuarios.get("dafgd", usuarios["admin"]))
        else:
            client.force_login(usuarios["del_amecameca"])

        for nombre_carga, payload in cargas:
            datos = {}
            for k, v in payload.items():
                if isinstance(v, SimpleUploadedFile):
                    v.seek(0)
                    datos[k] = SimpleUploadedFile(v.name, v.read(), content_type=v.content_type)
                else:
                    datos[k] = v
            try:
                resp = client.post(url, datos)
                if resp.status_code not in ESTADOS_ACEPTABLES:
                    fallos.append(f"POST {url} ({nombre_carga}) -> HTTP {resp.status_code}")
            except Exception as exc:
                fallos.append(f"POST {url} ({nombre_carga}) -> {type(exc).__name__}: {exc}")

    assert not fallos, "Rutas con error 500 o excepción:\n" + "\n".join(fallos[:25])


def test_nucleo_robustez_htmx_parciales_con_datos_invalidos(client, usuarios, cc):
    """Las vistas HTMX parciales responden de forma controlada ante parámetros inválidos sin dejar el formulario roto."""
    client.force_login(usuarios["del_amecameca"])
    pruebas_get = [
        reverse("recepcion:delegacion_municipio") + "?municipio=no_numero",
        reverse("recepcion:delegacion_municipio") + "?municipio=-999",
        reverse("recepcion:registrar") + "?ejercicio=abc&tipo_persona=xyz&modalidad=bad",
        reverse("convocatorias:lista") + "?programa=NOEXISTE&municipio=abc",
        reverse("historico:indice") + "?anio=no_anio&programa=XXX",
    ]
    for url in pruebas_get:
        r = client.get(url)
        assert r.status_code in ESTADOS_ACEPTABLES, f"GET {url} -> {r.status_code}"

    for nombre in ("antecedentes_registro", "antecedente_vista"):
        for ejercicio in ("abc", str(cc.pk)):
            r = client.post(reverse(f"recepcion:{nombre}"), {
                "ejercicio": ejercicio, "modalidad": "bad", "buscar_antecedente": "A" * 500, "folio_elegido": "'\x00<b>"})
            assert r.status_code in ESTADOS_ACEPTABLES, f"POST {nombre} -> {r.status_code}"

    r_htmx = client.post(reverse("recepcion:campos_registro"), {
        "ejercicio": "abc",
        "tipo_persona": "xyz",
        "modalidad": "bad",
        "municipio": "no_num",
        "superficie_solicitada_ha": "12,5",
    })
    assert r_htmx.status_code == 200
    assert 'id="formulario-registro"' in r_htmx.content.decode()
