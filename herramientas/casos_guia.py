"""Sección «Cinco casos desde el registro» de las guías de llenado (G-32).

Lee los casos de ``sistema/nucleo/casos_inicio/`` (sin Django) y arma, para cada programa que los tenga:

- cómo se cargan y suben con los ``.bat`` de ``sistema/scripts_prueba/``;
- un resumen de los cinco casos (quién solicita, dónde, modalidad y qué revisa cada uno);
- la captura de cada caso en el orden de la pantalla, con lo que se marca y lo que se deja sin marcar, para registrarlo a mano;
- el estado en que queda cada caso después de cada ``.bat``.

``generar_datos_prueba_programas.py`` inserta ``html_casos`` en la guía y ``datos_casos`` en ``datos_captura.json``.
"""
import html as _html
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SISTEMA = RAIZ / "sistema"
if str(SISTEMA) not in sys.path:
    sys.path.insert(0, str(SISTEMA))

from nucleo.casos_inicio import ETAPAS_INICIO, casos, curp_ficticia, perfil_de  # noqa: E402

e = _html.escape

BATS = {
    "cargar": ("01_cargar.bat", "Registro en la ventanilla con todos sus documentos y acuse"),
    "visita": ("02_visita.bat", "Visita de campo: técnico asignado, polígono levantado y constancia"),
    "validada": ("03_validacion.bat", "Envío a la Dirección y validación (el caso con faltante recibe el aviso)"),
    "dictaminada": ("04_dictamen.bat", "Dictamen técnico y jurídico (el caso con faltante entrega otra copia y alcanza)"),
    "comite": ("05_comite.bat", "Sesión de aprobación del Comité con acta"),
    "publicada": ("06_publicar.bat", "Publicación de los listados"),
    "notificada": ("07_notificar.bat", "Notificación de resultados (y cita a firma)"),
    "contrato": ("08_contrato.bat", "Contrato elaborado y enviado a la Delegación"),
    "firmada": ("09_firma.bat", "Firma del contrato y acuse de acceso al portal"),
    "planta": ("10_planta.bat", "Vale de Planta y salida del vivero (PS y RHF)"),
    "pagada": ("11_pago.bat", "Primer pago (soportes, solicitud, revisión y primera ministración)"),
    "cerrada": ("12_cierre.bat", "Entrega, verificación, pagos restantes y cierre del expediente"),
}
# Lo que un .bat no hace o adapta en un programa específico.
NO_APLICA = {
    "CC": {"planta": "No aplica en CC: sin Vale de Planta"},
    "MFS": {"planta": "No aplica en MFS: sin Vale de Planta"},
    "PSA": {"planta": "No aplica en PSA: sin Vale de Planta"},
    "PEG": {
        "visita": "No aplica en PEG: sin visita de campo ni polígono; los casos siguen en «Solicitud recibida»",
        "planta": "No aplica en PEG: sin Vale de Planta",
        "pagada": "Primer pago de PEG: primer reporte mensual, acuse de recibido, evaluación/CASPEG y verificación de envío y recepción del pago",
        "cerrada": "Reportes mensuales restantes, acuses de recibido, pagos verificados (envío y recepción con acuse de depósito), informe al núcleo agrario y cierre del expediente",
    },
}


def que_hace(clave, etapa):
    """Descripción del .bat para el programa: la general o «No aplica …» si en ese programa no hace nada."""
    if etapa in NO_APLICA.get(clave, {}):
        return NO_APLICA[clave][etapa]
    return BATS[etapa][1]


TIPOS = {"fisica": "Persona física", "nucleo_agrario": "Núcleo agrario", "juridica_colectiva": "Persona jurídico colectiva",
         "institucion_educativa_o_osc": "Institución educativa u OSC", "dependencia_publica": "Dependencia pública"}
PROPIEDAD = {"escritura": "Escritura pública", "carpeta_basica": "Carpeta básica del núcleo agrario",
             "constancia_posesion": "Constancia de posesión", "usufructo": "Contrato de usufructo",
             "certificado_parcelario": "Certificado parcelario"}
CARGOS = {"presidente": "Presidencia", "secretario": "Secretaría", "tesorero": "Tesorería"}


def _json(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def _catalogos(clave):
    forms = _json(SISTEMA / "datos" / "formularios_programas.json")
    reglas = _json(SISTEMA / "reglas" / f"{clave}.json")
    estados = {x["clave"]: x["nombre"] for x in _json(SISTEMA / "datos" / "flujo_tramite.json")["estados"]}
    prog = forms["programas"][clave]
    dinamicos = {c["clave"]: c for s in prog.get("secciones", []) for c in s.get("campos", [])}
    dinamicos.update({c["clave"]: c for c in prog.get("campos_predio", [])})
    return {
        "grupos": forms["catalogos_generales"]["grupos_prioritarios"],
        "modalidades": {m["clave"]: m.get("nombre", m["clave"]) for m in reglas.get("modalidades", [])},
        "requisitos": {r["clave"]: r["texto"] for r in reglas.get("requisitos", [])},
        "estados": estados,
        "dinamicos": dinamicos,
        "prog": prog,
    }


def _nombre(p):
    return " ".join(x for x in p[:3] if x)


def _fecha(iso):
    a, m, d = str(iso).split("-")
    return f"{d}/{m}/{a}"


def _sexo(s):
    return "Mujer" if s == "M" else "Hombre"


def _captura(clave, c, cat):
    """[(sección, campo, valor)] del caso en el orden de la pantalla."""
    peg = clave == "PEG"
    tipo = c.get("tipo", "fisica")
    nucleo, fisica = tipo == "nucleo_agrario", tipo == "fisica"
    persona = c["persona"]
    r = [("1. Programa", "Tipo de persona", TIPOS.get(tipo, tipo)),
         ("1. Programa", "Modalidad", cat["modalidades"].get(c["modalidad"], c["modalidad"])),
         ("1. Programa", "Es refrendo", "Sin marcar")]
    if not peg:
        rep = c.get("representante_legal")
        rep = (not fisica) if rep is None else rep
        r.append(("1. Programa", "Se solicita por medio de representante legal", "Marcar" if rep else "Sin marcar"))
    s2 = "2. Persona solicitante"
    if not peg:
        calidad = {"escritura": "Propietario(a)", "constancia_posesion": "Poseedor(a)", "usufructo": "Otro: Usufructuario(a)",
                   "certificado_parcelario": "Otro: Ejidatario(a)", "carpeta_basica": "Núcleo agrario"}
        r.append((s2, "Calidad jurídica", calidad.get(c.get("propiedad", "escritura"), "Sociedad") if fisica or nucleo
                  else "Sociedad"))
        marcados = set(c.get("grupos", ("ninguno",)))
        for g in cat["grupos"]:
            r.append((s2, f"Grupo prioritario · {g['etiqueta']}", "Marcar" if g["clave"] in marcados else "Sin marcar"))
    org = c.get("organizacion")
    r.append((s2, "Nombre del ejido o comunidad" if peg else "Nombre de la persona solicitante",
              org if org else _nombre(persona)))
    if fisica:
        r.append((s2, "CURP", curp_ficticia(*persona)))
    elif not peg:
        r.append((s2, "Representante (o quien preside)", _nombre(persona)))
    if nucleo:
        comisariado = {"presidente": persona, **c.get("comisariado", {})}
        for cargo in ("presidente", "secretario", "tesorero"):
            p = comisariado.get(cargo)
            if p:
                r.append((s2, f"Comisariado · {CARGOS[cargo]}", f"{_nombre(p)} · CURP {curp_ficticia(*p)}"))
            else:
                r.append((s2, f"Comisariado · {CARGOS[cargo]}", "El que propone el script (Amalia Nieto Franco o "
                                                                   "Rogelio Campos Duarte)"))
    gb = c.get("guardabosque")
    if gb:
        r += [(s2, "Guardabosque designado · Nombre", _nombre(gb)), (s2, "Guardabosque · CURP", curp_ficticia(*gb)),
              ("3. Guardabosque", "Fecha de nacimiento", _fecha(gb[3])), ("3. Guardabosque", "Sexo", _sexo(gb[4]))]
    seg = c.get("segunda")
    if seg:
        cargo = f" ({CARGOS.get(seg[3], seg[3])} del Comisariado)" if len(seg) > 3 else ""
        r.append((s2, "Segunda persona beneficiaria", _nombre(seg) + cargo))
    if not peg:
        quien = persona
        r += [("3. FO-PB-502", "Nombre(s) y apellidos", _nombre(quien)),
              ("3. FO-PB-502", "Fecha de nacimiento · Sexo", f"{_fecha(quien[3])} · {_sexo(quien[4])}"),
              ("3. FO-PB-502", "Estado civil · Grado de estudios",
               f"{c.get('estado_civil', 'casado')} · {c.get('grado_estudios', 'bachillerato')}")]
    calle = c.get("calle") or "Calle Morelos"
    r.append(("3. Domicilio", "Calle", calle))
    s4 = "4. Predio"
    r += [(s4, "Municipio", c["municipio"]), (s4, "Nombre del predio", c["predio"]),
          (s4, "Localidad", c.get("localidad") or c["municipio"])]
    if c.get("ha") is not None:
        r.append((s4, "Superficie solicitada (ha)", str(c["ha"])))
    for campo, valor in c.get("predio_extra", {}).items():
        etiqueta = cat["dinamicos"].get(campo, {}).get("etiqueta", campo)
        texto = {"si": "Sí", "no": "No"}.get(str(valor), str(valor))
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", texto):
            texto = _fecha(texto)
        r.append((s4, etiqueta, texto))
    for campo, ha in c.get("desglose", {}).items():
        etiqueta = cat["dinamicos"].get(campo, {}).get("etiqueta", campo)
        r.append(("5. Desglose", etiqueta, str(ha)))
    extra = c.get("extra", {})
    criterios = [k for k, x in cat["dinamicos"].items() if k.startswith("peg_criterio_") and x.get("tipo") == "boolean"]
    for k in criterios:
        r.append(("5. Criterios 8.1.2", cat["dinamicos"][k]["etiqueta"], "Marcar" if extra.get(k) else "Sin marcar"))
    if peg:
        cob = extra.get("peg_registrar_cobeneficiaria")
        r.append(("5. Cobeneficiaria", "Registrar una persona cobeneficiaria", "Marcar" if cob else "Sin marcar"))
        if cob:
            r.append(("5. Cobeneficiaria", "Nombre y CURP", f"{extra.get('peg_cobeneficiaria_nombre', '')} · "
                                                            f"{extra.get('peg_cobeneficiaria_curp', '')}"))
    for campo, valor in extra.items():
        if campo.startswith("peg_criterio_") or campo.startswith("peg_cobeneficiaria") or \
                campo == "peg_registrar_cobeneficiaria":
            continue
        etiqueta = cat["dinamicos"].get(campo, {}).get("etiqueta", campo)
        r.append(("5. Datos del programa", etiqueta, str(valor)))
    s6 = "6. Documentos"
    if c.get("propiedad"):
        r.append((s6, "Documento de propiedad", PROPIEDAD.get(c["propiedad"], c["propiedad"])))
    for rc in c.get("opcionales", ()):
        r.append((s6, f"{rc} (condicional u opcional)", "Entregado: se sube el archivo"))
    for rc in c.get("archivo_probosque", ()):
        r.append((s6, rc, "Marcar «Ya obra en PROBOSQUE» y su fecha, sin subir archivo"))
    r += list(c.get("captura_extra", ()))
    r.append(("7. Declaratoria", "Declaratoria oficial", "Marcar"))
    return r


def html_casos(clave, *, en_linea, tabla):
    """Bloque HTML de los cinco casos, o cadena vacía si el programa todavía no tiene casos."""
    lista = casos(clave)
    if not lista:
        return ""
    cat = _catalogos(clave)
    etapas = [x for x in ETAPAS_INICIO if x in BATS]
    h = [f"<h2>Cinco casos desde el registro (scripts por etapa)</h2>",
         "<div class='caja'><strong>Para qué sirven.</strong> Son cinco solicitudes distintas de "
         f"{e(clave)}: otras personas, otros tipos de persona y núcleos agrarios, otros municipios y Delegaciones, y "
         "opciones marcadas o sin marcar. <code>01_cargar.bat</code> las deja «Solicitud recibida» con su acuse; cada "
         "<code>.bat</code> siguiente las sube <strong>juntas</strong> una etapa. Entre un <code>.bat</code> y otro "
         "revisa en pantalla lo que dice la tabla de cada caso. También puedes registrar a mano cualquiera de ellos con su "
         "tabla de captura: los demás campos van como en el Paso 1.</div>",
         "<ol><li>Base limpia (<code>docker compose down -v</code> y <code>docker compose up --build</code>, con "
         "<code>DEMO_ESCENARIO=por_programa</code> en <code>sistema/.env</code>).</li>"
         f"<li>Doble clic en <code>sistema/scripts_prueba/01_cargar.bat</code> y escribe <code>{e(clave)}</code> "
         "(o varios programas separados con espacio).</li>"
         "<li>Corre los demás <code>.bat</code> en orden. Antes de una etapa que quieras repetir, "
         "<code>guardar_punto.bat</code>; para volver, <code>regresar_punto.bat</code>.</li></ol>",
         tabla(["Archivo", "Qué hace"], [[f"<code>{BATS[x][0]}</code>", e(que_hace(clave, x))] for x in etapas],
               anchos=["22%", "78%"])]
    resumen = []
    for c in lista:
        quien = c.get("organizacion") or _nombre(c["persona"])
        if c.get("guardabosque"):
            quien += f"<br>Guardabosque: {e(_nombre(c['guardabosque']))}"
        resumen.append([str(c["caso"]), f"<strong>{e(c['perfil'])}</strong>", quien if c.get("guardabosque") else e(quien),
                        f"<code>{e(c['delegacion'])}</code><br>{e(c['municipio'])}",
                        "<br>".join(en_linea(e(x)) for x in c.get("prueba", ()))])
    h.append("<h3>Los cinco casos</h3>")
    h.append(tabla(["#", "Caso", "Solicita", "Ventanilla y municipio", "Qué revisa"], resumen, {0: "n"},
                   ["4%", "20%", "22%", "16%", "38%"]))
    renglones = []
    for x in etapas:
        fila = [f"<code>{BATS[x][0]}</code>"]
        for c in lista:
            clave_estado = "recibida" if x == "cargar" else c.get("estados", {}).get(x, "")
            fila.append(e(cat["estados"].get(clave_estado, clave_estado)))
        renglones.append(fila)
    h.append("<h3>Dónde queda cada caso después de cada .bat</h3>")
    h.append(tabla(["Archivo", *[f"Caso {c['caso']}" for c in lista]], renglones, anchos=["16%"] + ["16.8%"] * 5))
    for c in lista:
        h.append(f"<h3>{e(perfil_de(c))}</h3>")
        if c.get("faltante"):
            rc, obs = c["faltante"]
            h.append(f"<p class='aviso'><strong>Con aviso de faltantes:</strong> en <code>03_validacion.bat</code> la "
                     f"Dirección devuelve <code>{e(rc)}</code> («{e(obs)}»), la Delegación notifica el aviso y el caso queda "
                     "«Aviso de faltantes». En <code>04_dictamen.bat</code> se entrega otra copia, se reenvía, se valida y "
                     "se dictamina junto con los demás.</p>")
        if c.get("destino", "factible") != "factible":
            h.append(f"<p class='aviso'><strong>Dictamen no favorable:</strong> {e(c.get('motivo', ''))}</p>")
        renglones = []
        seccion = None
        for sec, campo, valor in _captura(clave, c, cat):
            vacio = valor == "Sin marcar"
            renglones.append([e(sec) if sec != seccion else "", e(campo), (e(valor), "vacio" if vacio else "v")])
            seccion = sec
        h.append(tabla(["Sección", "Campo", "Qué capturar o marcar"], renglones, anchos=["16%", "50%", "34%"]))
    return "\n".join(h)


def datos_casos(clave):
    """Los casos para ``datos_captura.json``: captura, CURP calculadas y estado esperado tras cada etapa."""
    lista = casos(clave)
    if not lista:
        return []
    cat = _catalogos(clave)
    salida = []
    for c in lista:
        salida.append({
            "caso": c["caso"], "perfil": perfil_de(c), "ventanilla": c["delegacion"],
            "captura": [{"seccion": s, "campo": k, "valor": v} for s, k, v in _captura(clave, c, cat)],
            "estados_por_bat": {BATS[x][0]: "recibida" if x == "cargar" else c.get("estados", {}).get(x, "")
                                for x in ETAPAS_INICIO if x in BATS},
        })
    return salida
