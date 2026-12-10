#!/usr/bin/env python
"""Revisor de tildes y ñ en el texto visible de las pantallas del sistema (W-51 · Paso 0 · P0-3).

Uso (dentro de la imagen de pruebas o con Django configurado):
    python ../herramientas/revisar_textos.py --parte A
    python ../herramientas/revisar_textos.py --parte B
    python ../herramientas/revisar_textos.py --todo

Recorre las pantallas de cada parte con los usuarios de demostración usando el cliente de pruebas de Django,
extrae el texto visible (sin etiquetas HTML, <script>, <style>, <code/pre> ni URLs) y reporta palabras que
aparezcan sin tilde o sin ñ conforme a la lista base. No modifica ningún archivo.
"""
import argparse
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import sys

# Lista base de palabras sin tilde o sin ñ que son inequívocamente errores en texto visible en español.
# Las claves y los identificadores técnicos no se revisan porque se excluyen atributos, scripts y rutas.
PALABRAS_SIN_TILDE = {
    "poligono": "polígono",
    "poligonos": "polígonos",
    "numero": "número",
    "numeros": "números",
    "tecnico": "técnico",
    "tecnicos": "técnicos",
    "tecnica": "técnica",
    "tecnicas": "técnicas",
    "telefono": "teléfono",
    "telefonos": "teléfonos",
    "revision": "revisión",
    "ubicacion": "ubicación",
    "validacion": "validación",
    "verificacion": "verificación",
    "direccion": "dirección",
    "anio": "año",
    "anios": "años",
    "informacion": "información",
    "pagina": "página",
    "paginas": "páginas",
    "razon": "razón",
    "sesion": "sesión",
    "tambien": "también",
    "credito": "crédito",
    "mexico": "México",
    "delegacion": "Delegación",
    "senor": "señor",
    "senora": "señora",
    "ano": "año",
    "anos": "años",
    "tramite": "trámite",
    "tramites": "trámites",
    "publicacion": "publicación",
    "notificacion": "notificación",
    "ministracion": "ministración",
    "comprobacion": "comprobación",
    "evaluacion": "evaluación",
    "sustitucion": "sustitución",
    "prorroga": "prórroga",
    "hectarea": "hectárea",
    "hectareas": "hectáreas",
    "codigo": "código",
    "codigos": "códigos",
    "unico": "único",
    "unica": "única",
    "juridico": "jurídico",
    "juridica": "jurídica",
    "comite": "Comité",
    "catalogo": "catálogo",
    "catalogos": "catálogos",
    "modulo": "módulo",
    "modulos": "módulos",
    "seccion": "sección",
    "descripcion": "descripción",
    "observacion": "observación",
    "justificacion": "justificación",
    "documentacion": "documentación",
    "autorizacion": "autorización",
    "programacion": "programación",
    "asignacion": "asignación",
    "cancelacion": "cancelación",
    "suspension": "suspensión",
    "conclusion": "conclusión",
    "proporcion": "proporción",
    "poblacion": "población",
    "operacion": "operación",
    "certificacion": "certificación",
    "plantacion": "plantación",
    "reforestacion": "reforestación",
    "restauracion": "restauración",
    "conservacion": "conservación",
    "proteccion": "protección",
    "administracion": "administración",
    "estadistica": "estadística",
    "estadisticas": "estadísticas",
    "historico": "histórico",
    "historica": "histórica",
    "geografico": "geográfico",
    "geografica": "geográfica",
    "cartografico": "cartográfico",
    "electronico": "electrónico",
    "electronica": "electrónica",
    "invalido": "inválido",
    "invalida": "inválida",
    "minimo": "mínimo",
    "minima": "mínima",
    "maximo": "máximo",
    "maxima": "máxima",
    "sabado": "sábado",
    "miercoles": "miércoles",
    "ultimo": "último",
    "ultima": "última",
    "dias": "días",
    "opcion": "opción",
    "eleccion": "elección",
    "inscripcion": "inscripción",
    "recepcion": "recepción",
    "resolucion": "resolución",
    "situacion": "situación",
    "institucion": "institución",
    "clasificacion": "clasificación",
    "especificacion": "especificación",
    "constitucion": "constitución",
    "modificacion": "modificación",
    "ratificacion": "ratificación",
    "designacion": "designación",
    "comision": "comisión",
    "emision": "emisión",
    "remision": "remisión",
    "omision": "omisión",
    "decision": "decisión",
    "precision": "precisión",
    "version": "versión",
    "extension": "extensión",
    "supervision": "supervisión",
    "organo": "órgano",
    "organos": "órganos",
    "nucleo": "núcleo",
    "nucleos": "núcleos",
    "area": "área",
    "areas": "áreas",
    "indice": "índice",
    "titulo": "título",
    "capitulo": "capítulo",
    "articulo": "artículo",
    "parrafo": "párrafo",
    "linea": "línea",
    "periodo": "periodo",  # aceptado por RAE sin tilde; se elimina abajo
}
PALABRAS_SIN_TILDE.pop("periodo", None)

_RE_PALABRA = re.compile(r"\b([A-Za-zÁÉÍÓÚáéíóúÜüÑñ]+)\b")
_RE_URL = re.compile(r"https?://\S+|/\S+/")


class _ExtractorTextoVisible(HTMLParser):
    """Extrae texto visible de HTML ignorando script, style, code, pre, svg y noscript."""

    IGNORAR = {"script", "style", "code", "pre", "svg", "noscript", "title"}

    def __init__(self):
        super().__init__()
        self._pila_ignorar = []
        self._trozos = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() in self.IGNORAR:
            self._pila_ignorar.append(tag.lower())

    def handle_endtag(self, tag):
        if self._pila_ignorar and self._pila_ignorar[-1] == tag.lower():
            self._pila_ignorar.pop()

    def handle_data(self, data):
        if not self._pila_ignorar:
            txt = data.strip()
            if txt:
                self._trozos.append(txt)

    def texto(self):
        return " ".join(self._trozos)


def extraer_texto_visible(html):
    parser = _ExtractorTextoVisible()
    parser.feed(html)
    texto = parser.texto()
    return _RE_URL.sub(" ", texto)


def buscar_hallazgos_en_texto(texto, pantalla):
    """Devuelve lista de dicts {pantalla, palabra, sugerencia, fragmento}."""
    hallazgos = []
    for m in _RE_PALABRA.finditer(texto):
        orig = m.group(1)
        # Ignorar siglas/códigos todo en mayúsculas (p. ej. CURP, RFC, PDF, PEG)
        if orig.isupper() and len(orig) <= 6:
            continue
        clave = orig.lower()
        if clave in PALABRAS_SIN_TILDE:
            ini = max(0, m.start() - 35)
            fin = min(len(texto), m.end() + 35)
            fragmento = " ".join(texto[ini:fin].split())
            hallazgos.append({
                "pantalla": pantalla,
                "palabra": orig,
                "sugerencia": PALABRAS_SIN_TILDE[clave],
                "fragmento": fragmento,
            })
    return hallazgos


def _rutas_parte_a():
    """Rutas cubiertas por la Parte A: páginas públicas, ventanilla (6 programas), requisitos y validación."""
    from nucleo.models import Ejercicio, Expediente

    rutas = [
        (None, "/entrar/"),
        (None, "/"),
        (None, "/convocatorias/"),
        (None, "/historico/"),
    ]
    for clave in ("CC", "MFS", "PS", "RHF", "PSA", "PEG"):
        rutas.append((None, f"/convocatorias/{clave}/"))

    for ej in Ejercicio.objects.select_related("programa").filter(anio=2026).order_by("programa__clave"):
        usr = "del_valle" if ej.programa.clave == "PSA" else "del_amecameca"
        rutas.append((usr, f"/recepcion/registrar/?ejercicio={ej.pk}"))

    exp_cc = Expediente.objects.filter(ejercicio__programa__clave="CC").order_by("id").first()
    if exp_cc:
        rutas.append(("del_amecameca", f"/recepcion/expediente/{exp_cc.folio}/?pestana=requisitos"))
        rutas.append(("del_amecameca", f"/recepcion/expediente/{exp_cc.folio}/?pestana=documentos"))
        rutas.append(("dir_drff", f"/recepcion/expediente/{exp_cc.folio}/validar/"))
    exp_peg = Expediente.objects.filter(ejercicio__programa__clave="PEG").order_by("id").first()
    if exp_peg:
        rutas.append(("del_amecameca", f"/recepcion/expediente/{exp_peg.folio}/?pestana=requisitos"))
        rutas.append(("dir_dpf", f"/recepcion/expediente/{exp_peg.folio}/validar/"))
    return rutas


def _rutas_parte_b():
    """Rutas cubiertas por la Parte B: /campo/, ubicación, dictámenes, Comité, bandeja y expediente digital."""
    from dictamen.models import SesionComite
    from nucleo.models import Expediente
    from recepcion.models import VisitaCampo

    rutas = [
        ("del_amecameca", "/bandeja/"),
        ("dir_drff", "/bandeja/"),
        ("juridica", "/bandeja/"),
        ("comite", "/bandeja/"),
        ("tec_amecameca", "/campo/"),
        ("ver_amecameca", "/verificacion/"),
        ("comite", "/dictamen/sesiones/"),
        ("comite", "/dictamen/sesiones/programacion/"),
    ]
    visita = VisitaCampo.objects.order_by("id").first()
    if visita:
        rutas.append(("tec_amecameca", f"/campo/visita/{visita.pk}/"))
    exp_cc = Expediente.objects.filter(ejercicio__programa__clave="CC").order_by("id").first()
    if exp_cc:
        rutas.append(("del_amecameca", f"/recepcion/expediente/{exp_cc.folio}/?pestana=ubicacion"))
        rutas.append(("dir_drff", f"/dictamen/tecnico/{exp_cc.folio}/"))
        rutas.append(("juridica", f"/dictamen/juridico/{exp_cc.folio}/"))
        rutas.append(("dir_drff", f"/expediente/{exp_cc.folio}/digital/"))
    sesion = SesionComite.objects.order_by("id").first()
    if sesion:
        rutas.append(("comite", f"/dictamen/sesiones/{sesion.pk}/"))
    return rutas


def revisar_parte(parte="todo", *, asegurar_demo=False):
    """Recorre las pantallas de la parte indicada ('A', 'B' o 'todo') y devuelve lista de hallazgos."""
    from django.test import Client
    from convocatorias import demo as conv_demo
    from nucleo.models import Usuario

    if asegurar_demo:
        from django.core.management import call_command

        call_command("migrate", verbosity=0)
        call_command("cargar_catalogos", verbosity=0)
        call_command("cargar_reglas", verbosity=0)
        call_command("cargar_demo", verbosity=0)

    conv_demo.cargar_convocatorias_demo()
    conv_demo.cargar_historico_y_dummy()

    parte_norm = (parte or "todo").strip().upper()
    if parte_norm == "A":
        rutas = _rutas_parte_a()
    elif parte_norm == "B":
        rutas = _rutas_parte_b()
    else:
        rutas = _rutas_parte_a() + _rutas_parte_b()

    usuarios = {u.username: u for u in Usuario.objects.all()}
    hallazgos = []
    revisadas = 0
    client = Client()
    ultimo_usr = "__ninguno__"

    for usr, ruta in rutas:
        if usr != ultimo_usr:
            client.logout()
            if usr and usr in usuarios:
                client.force_login(usuarios[usr])
            ultimo_usr = usr
        resp = client.get(ruta, follow=True, HTTP_HOST="localhost")
        if resp.status_code != 200:
            continue
        ct = resp.get("Content-Type", "")
        if "text/html" not in ct:
            continue
        revisadas += 1
        html = resp.content.decode("utf-8", errors="replace")
        texto = extraer_texto_visible(html)
        etiqueta = f"{ruta} ({usr or 'público'})"
        hallazgos.extend(buscar_hallazgos_en_texto(texto, etiqueta))
    return hallazgos, revisadas


def main():
    parser = argparse.ArgumentParser(description="Revisor de tildes y ñ en pantallas visibles de PROBOSQUE.")
    parser.add_argument("--parte", choices=["A", "B", "todo"], default="todo")
    parser.add_argument("--asegurar-demo", action="store_true", help="Carga catálogos, reglas y demo antes de revisar.")
    args = parser.parse_args()

    for candidato in (Path("/app"), Path.cwd(), Path(__file__).resolve().parents[1] / "sistema"):
        if (candidato / "probosque").exists() and str(candidato) not in sys.path:
            sys.path.insert(0, str(candidato))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "probosque.settings")

    import django

    django.setup()
    hallazgos, revisadas = revisar_parte(args.parte, asegurar_demo=args.asegurar_demo)
    print(f"Pantallas revisadas ({args.parte}): {revisadas}")
    if not hallazgos:
        print(f"Sin hallazgos de tildes o ñ en la parte {args.parte}.")
        return 0
    for h in hallazgos:
        print(f"[{h['pantalla']}] «{h['palabra']}» → «{h['sugerencia']}» | …{h['fragmento']}…")
    print(f"\nTotal de hallazgos ({args.parte}): {len(hallazgos)}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
