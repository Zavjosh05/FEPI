"""Formulario de registro de cada programa, tal como lo pinta el sistema, para las guías de llenado (G-11).

Dos modos, según la variable de entorno ``MODO``:

- ``extraer``: pinta el formulario de registro de los seis programas con el caso de prueba de cada uno (programa, tipo
  de persona y modalidad de ``CASOS`` en ``generar_datos_prueba_programas.py``) y guarda en
  ``herramientas/formulario_registro.json`` sus secciones, campos y requisitos **en el orden de la pantalla**. El
  generador de ``datos_prueba_programas/`` arma con ese orden la guía de llenado y numera los archivos.
- ``validar``: llena el formulario con los valores y los archivos de la guía de cada programa y lo envía dentro de una
  transacción que se deshace al final: comprueba que la solicitud se registra con su acuse de recepción sin dejar nada
  en la base (los archivos van a ``ARCHIVOS_RAIZ``, que en el servicio de pruebas es temporal).

Se corre con el servicio de pruebas y el repositorio montado en ``/repo`` (desde ``sistema/``)::

    docker compose --profile pruebas run --rm -v "$(realpath ..):/repo" -e MODO=extraer pruebas \\
        python manage.py shell -c "import runpy; runpy.run_path('/repo/herramientas/revisar_formulario_registro.py', run_name='__main__')"

Solo lee la base de la demostración (programas, catálogos y usuarios); en ``validar`` todo se deshace.
"""
import importlib.util
import json
import os
import sys
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

REPO = Path(os.environ.get("REPO", "/repo"))
SALIDA_JSON = REPO / "herramientas" / "formulario_registro.json"
# Listas que dependen de la base (llaves primarias): se guardan solo sus textos, y solo si son pocas.
SELECTS_DE_LA_BASE = {"ejercicio", "tipo_persona", "modalidad", "municipio", "din_prestador_selector"}


def _generador():
    ruta = REPO / "herramientas" / "generar_datos_prueba_programas.py"
    spec = importlib.util.spec_from_file_location("generar_datos_prueba_programas", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


class _Lector(HTMLParser):
    """Recorre el formulario en orden: secciones (``titulo-seccion``), etiquetas, campos y renglones de requisitos."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items, self.etiquetas = [], {}
        self.modo, self.texto, self.para = None, "", None
        self.select = self.opcion = None
        self.ultima_etiqueta = ""
        self.requisito = None
        self.ocultos = []  # un valor por <div> abierto: los campos que no aplican al perfil van en un <div hidden> (U25.b)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "div":
            self.ocultos.append("hidden" in a)
        clase = (a.get("class") or "").split()
        if "titulo-seccion" in clase:
            self.modo, self.texto = "seccion", ""
        elif tag == "tr" and a.get("data-req-clave"):
            self.requisito = {"k": "requisito", "clave": a["data-req-clave"], "obligatorio": "req-obligatorio" in clase}
            self.items.append(self.requisito)
        elif tag == "label":
            self.modo, self.texto, self.para = "etiqueta", "", a.get("for")
        elif tag in ("input", "select", "textarea"):
            tipo = a.get("type", "text") if tag == "input" else tag
            nombre = a.get("name")
            if (not nombre or tipo in ("hidden", "submit", "button") or nombre == "csrfmiddlewaretoken"
                    or any(self.ocultos)):
                return
            campo = {"k": "campo", "name": nombre, "id": a.get("id"), "tipo": tipo, "requerido": "required" in a,
                     "aria": a.get("aria-label"), "etiqueta_previa": self.ultima_etiqueta, "opciones": [],
                     "accept": a.get("accept"), "placeholder": a.get("placeholder"), "value": a.get("value")}
            if self.requisito is not None and nombre.startswith("doc_"):
                campo["requisito"] = self.requisito["clave"]
            self.items.append(campo)
            if tag == "select":
                self.select = campo
        elif tag == "option" and self.select is not None:
            self.opcion = {"v": a.get("value") or "", "t": ""}
            self.select["opciones"].append(self.opcion)

    def handle_endtag(self, tag):
        if tag == "div" and self.ocultos:
            self.ocultos.pop()
        if self.modo == "seccion" and tag == "div":
            self.items.append({"k": "seccion", "titulo": " ".join(self.texto.split())})
            self.modo = None
        elif self.modo == "etiqueta" and tag == "label":
            texto = " ".join(self.texto.split())
            self.ultima_etiqueta = texto
            if self.para:
                self.etiquetas[self.para] = texto
            self.modo = None
        elif tag == "select":
            self.select = None
        elif tag == "option":
            self.opcion = None
        elif tag == "tr":
            self.requisito = None

    def handle_data(self, datos):
        if self.modo in ("seccion", "etiqueta"):
            self.texto += datos
        if self.opcion is not None:
            self.opcion["t"] = (self.opcion["t"] + " " + datos.strip()).strip()


def _leer_formulario(html):
    """[{titulo, campos: [...], requisitos: [...]}] en el orden de la pantalla."""
    lector = _Lector()
    lector.feed(html)
    secciones = []
    for it in lector.items:
        if it["k"] == "seccion":
            secciones.append({"titulo": it["titulo"], "campos": [], "requisitos": []})
        elif not secciones:
            continue
        elif it["k"] == "requisito":
            secciones[-1]["requisitos"].append({"clave": it["clave"], "obligatorio": it["obligatorio"]})
        else:
            etiqueta = lector.etiquetas.get(it["id"]) or it["aria"] or it["placeholder"] or it["etiqueta_previa"]
            campo = {"name": it["name"], "etiqueta": etiqueta.rstrip(" *:").strip(), "tipo": it["tipo"],
                     "obligatorio": it["requerido"] or etiqueta.rstrip().endswith("*") or etiqueta.rstrip().endswith("*:")}
            if it.get("accept"):
                campo["admite"] = it["accept"]
            if it["opciones"]:
                if it["name"] in SELECTS_DE_LA_BASE:
                    campo["opciones"] = [{"t": o["t"]} for o in it["opciones"] if o["v"]] if len(it["opciones"]) <= 40 else []
                else:
                    campo["opciones"] = [{"v": o["v"], "t": o["t"]} for o in it["opciones"]]
            if it.get("requisito"):
                campo["requisito"] = it["requisito"]
            if it.get("value") and it["tipo"] in ("checkbox", "radio"):
                campo["value"] = it["value"]
            secciones[-1]["campos"].append(campo)
    return secciones


def _pintar(cliente, ejercicio, tipo_persona, modalidad, extra=None):
    datos = {"ejercicio": ejercicio.pk, "tipo_persona": tipo_persona.pk, "modalidad": modalidad.pk if modalidad else ""}
    datos.update(extra or {})
    r = cliente.post("/recepcion/registrar/campos/", datos, HTTP_HOST="localhost")
    assert r.status_code == 200, f"El formulario de {ejercicio} respondió {r.status_code}"
    return r.content.decode()


def _extra(info):
    """Casillas del paso 1 que cambian el formulario (p. ej. «Se solicita por medio de representante legal»)."""
    return {"con_representante_legal": "on"} if info.get("con_representante_legal") else {}


def _caso(clave, info):
    from django.test import Client

    from nucleo.models import Ejercicio, Usuario
    from recepcion.forms import RegistroSolicitudForm

    ejercicio = Ejercicio.objects.filter(programa__clave=info.get("programa", clave), anio=2026).first()
    assert ejercicio, f"No hay ejercicio 2026 de {clave} en la base"
    tipos = RegistroSolicitudForm(initial={"ejercicio": ejercicio.pk}).fields["tipo_persona"].queryset
    tipo_persona = next(t for t in tipos if t.clave == info["tipo_persona"])
    modalidad = ejercicio.modalidades.filter(clave=info["modalidad"]).first()
    cliente = Client()
    cliente.force_login(Usuario.objects.get(username=info["usuario_ventanilla"]))
    return cliente, ejercicio, tipo_persona, modalidad


def extraer():
    gen = _generador()
    salida = {}
    for clave, info in gen.CASOS.items():
        cliente, ejercicio, tipo_persona, modalidad = _caso(clave, info)
        salida[clave] = _leer_formulario(_pintar(cliente, ejercicio, tipo_persona, modalidad, _extra(info)))
        campos = sum(len(s["campos"]) for s in salida[clave])
        print(f"{clave}: {len(salida[clave])} secciones, {campos} campos")
    SALIDA_JSON.write_text(json.dumps(salida, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Guardado {SALIDA_JSON}")


def _opcion_por_texto(html, nombre, texto):
    """Valor (llave) de la opción de ``nombre`` cuyo texto empieza con ``texto`` (o lo contiene)."""
    lector = _Lector()
    lector.feed(html)
    for it in lector.items:
        if it["k"] == "campo" and it["name"] == nombre:
            for o in it["opciones"]:
                if o["v"] and (o["t"].startswith(texto) or texto in o["t"]):
                    return o["v"]
    raise AssertionError(f"«{texto}» no está entre las opciones de {nombre}")


def validar():
    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.db import transaction

    from nucleo.models import Estado, Expediente

    gen = _generador()
    formulario = json.loads(SALIDA_JSON.read_text(encoding="utf-8"))
    fallas = 0
    for clave, info in gen.CASOS.items():
        cliente, ejercicio, tipo_persona, modalidad = _caso(clave, info)
        html = _pintar(cliente, ejercicio, tipo_persona, modalidad, _extra(info))
        guia = gen.llenado_registro(clave, info, formulario[clave])
        datos, archivos = {}, {}
        for paso in guia:
            nombre, valor = paso["name"], paso.get("enviar")
            if valor is None:
                continue
            if paso.get("archivo"):
                ruta = gen.SALIDA / clave / paso["archivo"]
                archivos[nombre] = SimpleUploadedFile(ruta.name, ruta.read_bytes())
            elif nombre in SELECTS_DE_LA_BASE:
                datos[nombre] = _opcion_por_texto(html, nombre, valor)
            elif valor == "{hoy}":
                datos[nombre] = date.today().isoformat()
            elif nombre in datos:
                prev = datos[nombre]
                datos[nombre] = (prev + [valor]) if isinstance(prev, list) else [prev, valor]
            else:
                datos[nombre] = valor
        antes = Expediente.objects.count()
        with transaction.atomic():
            # La base puede tener ya registrada a la persona de la guía (PEG admite una solicitud activa por persona,
            # P-113): se aparta aquí dentro y vuelve a quedar como estaba al deshacer la transacción.
            if datos.get("beneficiaria_curp"):
                Expediente.objects.filter(
                    ejercicio=ejercicio, persona_beneficiaria__curp__iexact=datos["beneficiaria_curp"],
                ).update(estado=Estado.objects.get(clave="desechada"))
            # La base de la demostración puede tener ya a esas personas o predios (A10).
            datos.update(coincidencia_motivo="Comprobación de la guía", reingreso_acuerdo="Comprobación de la guía",
                         reingreso_causa="Comprobación de la guía")
            r = cliente.post("/recepcion/registrar/", {**datos, **archivos}, HTTP_HOST="localhost")
            nuevo = Expediente.objects.order_by("-pk").first() if Expediente.objects.count() > antes else None
            if r.status_code == 302 and nuevo is not None and nuevo.acuses.filter(tipo="recepcion").exists():
                print(f"{clave}: registrada {nuevo.folio} con acuse de recepción "
                      f"({len(datos)} campos y {len(archivos)} archivos de la guía)")
            else:
                fallas += 1
                print(f"{clave}: NO se registró (respuesta {r.status_code})")
                texto = r.content.decode(errors="replace")
                import re
                errores = re.findall(r"Corrija lo siguiente:</div>\s*<ul[^>]*>(.*?)</ul>", texto, re.S)
                errores += re.findall(r'class="[^"]*(?:invalid-feedback|errorlist)[^"]*"[^>]*>(.*?)</(?:div|ul|span)>', texto, re.S)
                for m in errores:
                    for item in re.split(r"<li>", m):
                        limpio = " ".join(re.sub("<[^>]+>", " ", item).split())
                        if limpio:
                            print("   -", limpio[:400])
            transaction.set_rollback(True)
    if fallas:
        sys.exit(1)


if __name__ == "__main__":
    {"extraer": extraer, "validar": validar}[os.environ.get("MODO", "extraer")]()
