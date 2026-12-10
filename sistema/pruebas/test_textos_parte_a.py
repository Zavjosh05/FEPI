"""A-13 (W-51): revisión automática de tildes y ñ en todas las pantallas visibles de la Parte A."""
from decimal import Decimal
from html.parser import HTMLParser
import importlib.util
from pathlib import Path
import re

import pytest
from django.conf import settings

from convocatorias import demo as conv_demo
from nucleo.demo import completar_requisitos
from nucleo.models import Ejercicio, Municipio
from recepcion import servicios

pytestmark = pytest.mark.django_db


def _cargar_modulo_revisor():
    """Carga ``herramientas/revisar_textos.py`` si está accesible; si no, usa la copia interna equivalente."""
    candidatos = [
        Path("/herramientas/revisar_textos.py"),
        Path(settings.BASE_DIR).parent / "herramientas" / "revisar_textos.py",
    ]
    for ruta in candidatos:
        if ruta.exists():
            spec = importlib.util.spec_from_file_location("revisar_textos", ruta)
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return mod
    return None


# Lista base sincronizada con herramientas/revisar_textos.py para ejecución dentro del contenedor estándar de pruebas.
_PALABRAS_SIN_TILDE = {
    "poligono": "polígono", "poligonos": "polígonos", "numero": "número", "numeros": "números",
    "tecnico": "técnico", "tecnicos": "técnicos", "tecnica": "técnica", "tecnicas": "técnicas",
    "telefono": "teléfono", "telefonos": "teléfonos", "revision": "revisión", "ubicacion": "ubicación",
    "validacion": "validación", "verificacion": "verificación", "direccion": "dirección",
    "anio": "año", "anios": "años", "informacion": "información", "pagina": "página", "paginas": "páginas",
    "razon": "razón", "sesion": "sesión", "tambien": "también", "credito": "crédito", "mexico": "México",
    "delegacion": "Delegación", "senor": "señor", "senora": "señora", "ano": "año", "anos": "años",
    "tramite": "trámite", "tramites": "trámites", "publicacion": "publicación", "notificacion": "notificación",
    "ministracion": "ministración", "comprobacion": "comprobación", "evaluacion": "evaluación",
    "sustitucion": "sustitución", "prorroga": "prórroga", "hectarea": "hectárea", "hectareas": "hectáreas",
    "codigo": "código", "codigos": "códigos", "unico": "único", "unica": "única", "juridico": "jurídico",
    "juridica": "jurídica", "comite": "Comité", "catalogo": "catálogo", "catalogos": "catálogos",
    "modulo": "módulo", "modulos": "módulos", "seccion": "sección", "descripcion": "descripción",
    "observacion": "observación", "justificacion": "justificación", "documentacion": "documentación",
    "autorizacion": "autorización", "programacion": "programación", "asignacion": "asignación",
    "cancelacion": "cancelación", "suspension": "suspensión", "conclusion": "conclusión",
    "proporcion": "proporción", "poblacion": "población", "operacion": "operación",
    "certificacion": "certificación", "plantacion": "plantación", "reforestacion": "reforestación",
    "restauracion": "restauración", "conservacion": "conservación", "proteccion": "protección",
    "administracion": "administración", "estadistica": "estadística", "estadisticas": "estadísticas",
    "historico": "histórico", "historica": "histórica", "geografico": "geográfico", "geografica": "geográfica",
    "cartografico": "cartográfico", "electronico": "electrónico", "electronica": "electrónica",
    "invalido": "inválido", "invalida": "inválida", "minimo": "mínimo", "minima": "mínima",
    "maximo": "máximo", "maxima": "máxima", "sabado": "sábado", "miercoles": "miércoles",
    "ultimo": "último", "ultima": "última", "dias": "días", "opcion": "opción", "eleccion": "elección",
    "inscripcion": "inscripción", "recepcion": "recepción", "resolucion": "resolución",
    "situacion": "situación", "institucion": "institución", "clasificacion": "clasificación",
    "especificacion": "especificación", "constitucion": "constitución", "modificacion": "modificación",
    "ratificacion": "ratificación", "designacion": "designación", "comision": "comisión",
    "emision": "emisión", "remision": "remisión", "omision": "omisión", "decision": "decisión",
    "precision": "precisión", "version": "versión", "extension": "extensión", "supervision": "supervisión",
    "organo": "órgano", "organos": "órganos", "nucleo": "núcleo", "nucleos": "núcleos",
    "area": "área", "areas": "áreas", "indice": "índice", "titulo": "título", "capitulo": "capítulo",
    "articulo": "artículo", "parrafo": "párrafo", "linea": "línea",
    "tamano": "tamaño", "contrasena": "contraseña", "espanol": "español",
}
_RE_PALABRA = re.compile(r"\b([A-Za-zÁÉÍÓÚáéíóúÜüÑñ]+)\b")
_RE_URL = re.compile(r"https?://\S+|/\S+/")


class _ExtractorTextoVisible(HTMLParser):
    IGNORAR = {"script", "style", "code", "pre", "svg", "noscript", "title"}

    def __init__(self):
        super().__init__()
        self._pila = []
        self._trozos = []

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t in self.IGNORAR:
            self._pila.append(t)
        if not self._pila:
            for k, v in attrs:
                if k in ("placeholder", "title", "aria-label") and v:
                    self._trozos.append(v)

    def handle_endtag(self, tag):
        if self._pila and self._pila[-1] == tag.lower():
            self._pila.pop()

    def handle_data(self, data):
        if not self._pila and data.strip():
            self._trozos.append(data.strip())

    def texto(self):
        return _RE_URL.sub(" ", " ".join(self._trozos))


def _buscar_en_html(html, pantalla, revisor_mod=None):
    parser = _ExtractorTextoVisible()
    parser.feed(html)
    texto = parser.texto()
    if revisor_mod is not None:
        return revisor_mod.buscar_hallazgos_en_texto(texto, pantalla)
    hallazgos = []
    for m in _RE_PALABRA.finditer(texto):
        orig = m.group(1)
        if orig.isupper() and len(orig) <= 6:
            continue
        cl = orig.lower()
        if cl in _PALABRAS_SIN_TILDE:
            ini, fin = max(0, m.start() - 35), min(len(texto), m.end() + 35)
            hallazgos.append({
                "pantalla": pantalla,
                "palabra": orig,
                "sugerencia": _PALABRAS_SIN_TILDE[cl],
                "fragmento": " ".join(texto[ini:fin].split()),
            })
    return hallazgos


def test_textos_parte_a_sin_faltas_de_tildes_ni_enie(client, catalogos, usuarios, nueva_solicitud):
    """A-13: todas las pantallas de la Parte A están libres de palabras sin tilde o sin ñ."""
    conv_demo.cargar_convocatorias_demo()
    conv_demo.cargar_historico_y_dummy()

    # Expedientes de muestra CC y PEG enviados a Dirección para cubrir Requisitos, Documentos y Validar
    del_ame = usuarios["del_amecameca"]
    exp_cc = nueva_solicitud(nombre="Predio Ortografía CC")
    completar_requisitos(del_ame, exp_cc)
    servicios.enviar_a_direccion(del_ame, exp_cc)

    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    mun = Municipio.objects.get(nombre="Amecameca")
    exp_peg = servicios.registrar_solicitud(
        del_ame,
        servicios.DatosSolicitud(
            ejercicio=peg, municipio=mun, nombre_predio="Ejido Ortografía PEG",
            tipo_persona=peg.tipos_persona.get(clave="nucleo_agrario"),
            modalidad=peg.modalidades.filter(vigente=True, seleccionable=True).first(),
            solicitante_nombre="Ejido San Miguel", solicitante_tipo="nucleo_agrario",
            localidad="Amecameca", superficie_solicitada_ha=Decimal("10.0000"),
            beneficiaria_nombre="Juan Guardabosque", correo="ejido@ejemplo.mx",
        ),
    )
    completar_requisitos(del_ame, exp_peg)
    servicios.enviar_a_direccion(del_ame, exp_peg)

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
    rutas.extend([
        ("del_amecameca", f"/recepcion/expediente/{exp_cc.folio}/?pestana=requisitos"),
        ("del_amecameca", f"/recepcion/expediente/{exp_cc.folio}/?pestana=documentos"),
        ("dir_drff", f"/recepcion/expediente/{exp_cc.folio}/validar/"),
        ("del_amecameca", f"/recepcion/expediente/{exp_peg.folio}/?pestana=requisitos"),
        ("dir_dpf", f"/recepcion/expediente/{exp_peg.folio}/validar/"),
    ])

    revisor_mod = _cargar_modulo_revisor()
    hallazgos = []
    revisadas = 0
    ultimo = "__ninguno__"
    for usr, ruta in rutas:
        if usr != ultimo:
            client.logout()
            if usr:
                client.force_login(usuarios[usr])
            ultimo = usr
        resp = client.get(ruta, follow=True)
        assert resp.status_code == 200, f"Error HTTP {resp.status_code} en {ruta}"
        revisadas += 1
        html = resp.content.decode("utf-8", errors="replace")
        hallazgos.extend(_buscar_en_html(html, f"{ruta} ({usr or 'público'})", revisor_mod=revisor_mod))

    assert revisadas == 21
    assert hallazgos == [], "Hallazgos de tildes o ñ en Parte A:\n" + "\n".join(
        f"  [{h['pantalla']}] «{h['palabra']}» → «{h['sugerencia']}» | …{h['fragmento']}…"
        for h in hallazgos
    )
