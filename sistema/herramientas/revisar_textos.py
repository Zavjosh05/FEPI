#!/usr/bin/env python3
"""Revisor de tildes y ñ en el texto visible de las pantallas del sistema (Paso 0 · P0-3, W-51).

Entra con roles de demostración y recorre las pantallas de ``--parte A``, ``--parte B`` o ``--todo``. Busca en el texto
visible palabras sin tilde o sin ñ de una lista base y reporta pantalla, palabra y fragmento. No modifica nada.

Uso, dentro de la imagen de pruebas (desde ``sistema/``):
    docker compose --profile pruebas run --rm pruebas python herramientas/revisar_textos.py --parte B

La lista ``PALABRAS_ERRONEAS`` se puede ampliar. Solo lleva palabras que sin tilde o sin ñ son siempre una falta en
texto visible (se dejaron fuera las que también existen sin tilde, como «publica», «valido» o «esta»).
"""
import argparse
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

PALABRAS_ERRONEAS = (
    "poligono", "poligonos", "numero", "numeros", "tecnico", "tecnicos", "tecnica", "tecnicas", "telefono",
    "telefonos", "revision", "ubicacion", "validacion", "verificacion", "direccion", "anio", "anios", "informacion",
    "pagina", "paginas", "razon", "sesion", "tambien", "credito", "creditos", "mexico", "delegacion", "senor",
    "senora", "ano", "anos", "publicacion", "notificacion", "asignacion", "observacion", "confirmacion",
    "documentacion", "aprobacion", "programacion", "votacion", "identificacion", "tramite", "tramites", "juridico",
    "juridica", "comite", "dictamenes", "hectarea", "hectareas", "geografico", "geografica", "automatico",
    "automatica", "automaticos", "automaticas", "historico", "historica", "codigo", "codigos", "unico", "unica",
    "minimo", "minima", "maximo", "maxima", "cercania", "quorum", "invalido", "invalida", "vertice", "vertices",
    "operacion", "accion", "seccion", "opcion", "correccion", "ejecucion", "evaluacion", "comprobacion",
    "ministracion", "sustitucion", "resolucion", "recepcion", "gestion", "region", "arbol", "arborea",
    "electronico", "electronica", "fisica", "fisico", "catalogo", "catalogos", "caracter", "basico", "basica",
    "proximo", "proxima", "diagnostico", "sabado", "miercoles", "dia", "dias", "titulo", "capitulo", "articulo",
    "fraccion", "disposicion", "justificacion", "fundamentacion", "declaracion", "autorizacion", "presentacion",
    "actualizacion", "instalacion", "conservacion", "restauracion", "plantacion", "reforestacion", "capacitacion",
    "compensacion", "liberacion", "reasignacion", "participacion", "priorizacion", "ponderacion", "tamanio",
    "espanol", "contrasena", "abstencion", "unanimidad_",
)

PATRON_PALABRAS = re.compile(
    r"(?<![A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9_/-])(" + "|".join(re.escape(p) for p in PALABRAS_ERRONEAS)
    + r")(?![A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9_/.@-])",
    re.IGNORECASE,
)

# Nombres de archivo, direcciones, correos y folios: no son texto redactado.
PATRON_TECNICO = re.compile(
    r"(https?://\S+|\S+@\S+|\S+\.(?:pdf|geojson|kml|shp|zip|csv|jpg|jpeg|png|docx|html|json|js|css)\b"
    r"|[A-Z]{2,4}-\d{4}-[A-Z]{3}-\d{4})",
    re.IGNORECASE,
)


class _ExtractorTextoVisible(HTMLParser):
    """Texto visible de un documento HTML, sin scripts, estilos ni plantillas ocultas (incluye placeholder y title)."""

    IGNORADAS = {"script", "style", "noscript", "template", "svg"}
    BLOQUES = {"p", "div", "li", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "br", "tr", "option", "label",
               "button"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self._pila = []
        self._partes = []

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t in self.IGNORADAS:
            self._pila.append(t)
        elif not self._pila:
            for k, v in attrs:
                if k in ("placeholder", "title", "aria-label") and v:
                    self._partes.append(f"\n{v}\n")

    def handle_endtag(self, tag):
        t = tag.lower()
        if self._pila and self._pila[-1] == t:
            self._pila.pop()
        elif not self._pila and t in self.BLOQUES:
            self._partes.append("\n")

    def handle_data(self, data):
        if not self._pila and data:
            self._partes.append(data)

    def texto(self):
        return re.sub(r"[ \t]+", " ", " ".join(self._partes))


def extraer_texto_visible(html):
    parser = _ExtractorTextoVisible()
    parser.feed(html or "")
    parser.close()
    return parser.texto()


def buscar_hallazgos_en_texto(texto, pantalla):
    """Lista de ``{"pantalla", "palabra", "fragmento"}`` con cada palabra sin tilde o sin ñ de ``texto``."""
    hallazgos = []
    limpio = PATRON_TECNICO.sub(" ", texto or "")
    for m in PATRON_PALABRAS.finditer(limpio):
        fragmento = re.sub(r"\s+", " ", limpio[max(0, m.start() - 40):m.end() + 40]).strip()
        hallazgos.append({"pantalla": pantalla, "palabra": m.group(1), "fragmento": fragmento})
    return hallazgos


def rutas_para_parte(parte):
    """Pantallas por revisar: lista de ``(usuario o None, url, etiqueta)`` con los datos que haya en la base."""
    from dictamen.models import SesionComite
    from nucleo.models import Ejercicio, Expediente
    from recepcion.models import VisitaCampo

    rutas_a = [(None, "/", "Portada de convocatorias"), (None, "/entrar/", "Inicio de sesión"),
               (None, "/historico/", "Histórico público")]
    for clave in ("CC", "MFS", "PS", "RHF", "PSA", "PEG"):
        rutas_a.append((None, f"/convocatorias/{clave}/", f"Ficha {clave}"))
        ej = Ejercicio.objects.filter(programa__clave=clave, anio=2026).first()
        if ej:
            rutas_a.append(("del_amecameca", f"/recepcion/registrar/?ejercicio={ej.pk}", f"Registro {clave}"))
    exp_cc = Expediente.objects.filter(ejercicio__programa__clave="CC", delegacion__clave="AMECAMECA").order_by("id").first()
    if exp_cc:
        rutas_a += [
            ("del_amecameca", f"/recepcion/expediente/{exp_cc.folio}/?pestana=requisitos", f"Requisitos {exp_cc.folio}"),
            ("del_amecameca", f"/recepcion/expediente/{exp_cc.folio}/?pestana=documentos", f"Documentos {exp_cc.folio}"),
            ("dir_drff", f"/recepcion/expediente/{exp_cc.folio}/?pestana=validacion", f"Validación {exp_cc.folio}"),
        ]

    rutas_b = [
        ("tec_amecameca", "/campo/", "Visitas del técnico"),
        ("ver_amecameca", "/verificacion/", "Verificaciones"),
        ("del_amecameca", "/bandeja/", "Bandeja de la Delegación"),
        ("tit_amecameca", "/bandeja/", "Bandeja de la titular"),
        ("dir_drff", "/bandeja/", "Bandeja de la Dirección"),
        ("juridica", "/bandeja/", "Bandeja de la Unidad Jurídica"),
        ("comite", "/dictamen/sesiones/", "Sesiones del Comité"),
        ("comite", "/dictamen/sesiones/nueva/", "Nueva sesión del Comité"),
        ("comite", "/dictamen/sesiones/programacion/", "Programación del Comité"),
    ]
    for estado, etiqueta in (("asignada", "Visita abierta"), ("realizada", "Visita cerrada")):
        v = VisitaCampo.objects.filter(tecnico__usuario__username="tec_amecameca", estado=estado).first()
        if v:
            rutas_b.append(("tec_amecameca", f"/campo/visita/{v.pk}/", f"{etiqueta} {v.pk}"))
    if exp_cc:
        rutas_b += [
            ("del_amecameca", f"/recepcion/expediente/{exp_cc.folio}/?pestana=ubicacion", f"Ubicación {exp_cc.folio}"),
            ("del_amecameca", f"/recepcion/expediente/{exp_cc.folio}/", f"Encabezado {exp_cc.folio}"),
        ]
    for clave, direccion in (("CC", "dir_drff"), ("PEG", "dir_dpf")):
        exp = (Expediente.objects.filter(ejercicio__programa__clave=clave, estado__clave__in=("validada", "dictaminada"))
               .order_by("id").first())
        if exp:
            rutas_b.append((direccion, f"/dictamen/tecnico/{exp.folio}/", f"Dictamen técnico {exp.folio}"))
            rutas_b.append(("juridica", f"/dictamen/juridico/{exp.folio}/", f"Dictamen jurídico {exp.folio}"))
    for sesion in SesionComite.objects.order_by("-id")[:2]:
        rutas_b.append(("comite", f"/dictamen/sesiones/{sesion.pk}/", f"Sesión del Comité {sesion.pk}"))

    if parte == "A":
        return rutas_a
    if parte == "B":
        return rutas_b
    return rutas_a + rutas_b


def revisar_parte(parte="todo", rutas=None):
    """Recorre las pantallas con el cliente de pruebas de Django y devuelve los hallazgos."""
    from django.test import Client
    from nucleo.models import Usuario

    lista = rutas if rutas is not None else rutas_para_parte(parte)
    hallazgos, clientes = [], {}
    for username, url, etiqueta in lista:
        if username not in clientes:
            c = Client(HTTP_HOST="localhost")
            if username:
                u = Usuario.objects.filter(username=username).first()
                if u is None:
                    continue
                c.force_login(u)
            clientes[username] = c
        resp = clientes[username].get(url, follow=True)
        if resp.status_code != 200 or "text/html" not in resp.headers.get("Content-Type", ""):
            continue
        texto = extraer_texto_visible(resp.content.decode("utf-8", errors="replace"))
        hallazgos.extend(buscar_hallazgos_en_texto(texto, f"{etiqueta} ({url})"))
    return hallazgos


def main():
    parser = argparse.ArgumentParser(description="Revisa palabras sin tilde o sin ñ en el texto visible.")
    parser.add_argument("--parte", choices=("A", "B", "todo"), default="todo")
    parser.add_argument("--todo", action="store_true", help="Equivale a --parte todo.")
    args = parser.parse_args()
    parte = "todo" if args.todo else args.parte

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "probosque.settings")
    import django

    django.setup()
    hallazgos = revisar_parte(parte)
    if not hallazgos:
        print(f"Sin hallazgos en la parte {parte}.")
        return 0
    for h in hallazgos:
        print(f"[{h['pantalla']}] {h['palabra']} -> {h['fragmento']}")
    print(f"Total: {len(hallazgos)} hallazgo(s).")
    return 1


if __name__ == "__main__":
    sys.exit(main())
