"""Registra solicitudes de prueba con la fecha del día, por la misma ventanilla que usa la Delegación (pedido del 10-dic-2026).

Sirve para tener expedientes recién registrados en otra máquina sin capturarlos a mano. Cada solicitud usa los
valores y los archivos de la guía de llenado del programa (``datos_prueba_programas/<CLAVE>/``), con otra persona
solicitante, otra CURP y otro predio, y pasa por todas las validaciones del registro: queda con su folio, su acuse
de recepción y el estado inicial del trámite, igual que si se hubiera capturado en la pantalla.

Variables de entorno:

- ``PROGRAMAS``: claves separadas por espacios, cada una con su cantidad si se quiere (``CLAVE:N``, de 1 a 3). Acepta
  los seis programas (``CC``, ``MFS``, ``PS``, ``RHF``, ``PSA`` y ``PEG``), por ejemplo ``PROGRAMAS=MFS:2`` para
  inyectar solo Manejo Forestal Sustentable. Por omisión ``CC:3 PS:3 PEG:2``.
- ``CANTIDAD``: cantidad para las claves que no la traen (por omisión 3).
- ``HASTA``: ``comite`` (por omisión) lleva cada solicitud hasta quedar **Dictaminada**, lista para la sesión del
  Comité: visita técnica con su polígono (salvo PEG), envío a la Dirección, validación, dictamen técnico factible y
  dictamen jurídico procedente. Así aparecen en «Programación de sesiones» y como candidatas al generar la propuesta
  de una sesión de aprobación. ``registro`` las deja recién registradas («Solicitud recibida»).
- ``SIMULAR=1``: hace todo y lo deshace al final (para probar sin dejar nada en la base). Los PDF sí se escriben
  en ``ARCHIVOS_RAIZ``: para simular sin tocar el volumen, agregar ``-e ARCHIVOS_RAIZ=/tmp/simulacion``.

Se corre con la imagen del sitio y el repositorio montado en ``/repo`` (desde ``sistema/``, con el sitio levantado)::

    docker compose run --rm --no-deps -e PREPARAR_SITIO=0 -v "$(realpath ..):/repo:ro" web \\
        python manage.py shell -c "import runpy; runpy.run_path('/repo/herramientas/inyectar_registros.py', run_name='__main__')"

Los archivos van al volumen de archivos del sitio, así que se ven desde el expediente. Volver a correrlo da un error
por persona ya registrada en el ejercicio (si el sistema lo valida) o folios nuevos: no se borra nada. Si una
solicitud falla no se guarda ninguna (la base se deshace; sus PDF quedan sueltos en el volumen, sin expediente).
La otra máquina necesita este repositorio actualizado (``git pull``) y el sitio levantado con su demostración.
"""
import copy
import importlib.util
import os
import sys
from datetime import date
from pathlib import Path

REPO = Path(os.environ.get("REPO", "/repo"))
# Desplazamientos (m) del polígono de cada solicitud desde un punto del municipio: se prueban en orden hasta dar con uno
# que el sistema acepte (dentro del municipio y sin encimarse con otro predio).
DESPLAZAMIENTOS = [(dx, dy) for dy in (-2400, 2400, -1200, 1200, -3600, 3600) for dx in (-2400, -1200, 1200, 2400, 0)]

# Personas y predios de cada solicitud (la CURP lleva su dígito verificador al armarse; el RFC son sus 10 primeros
# caracteres más homoclave). Los demás datos (municipio, superficie, modalidad, documentos) son los de la guía.
PERSONAS = {
    "CC": [
        ("Andrés", "Sánchez", "Vega", "1979-08-03", "H", "SAVA790803HMCNGN0", "Paraje El Ocotal de Nexapa"),
        ("Rosa Elena", "Torres", "Díaz", "1982-12-21", "M", "TODR821221MMCRZS0", "Predio Las Cruces Altas"),
        ("Miguel Ángel", "Castillo", "Ruiz", "1970-05-09", "H", "CARM700509HMCSZG0", "Paraje Tomacoco Norte"),
    ],
    "MFS": [
        ("Benito", "Juárez", "Molina", "1968-04-12", "H", "JUMB680412HMCRLN0", "Ejido Cerro del Pino"),
        ("Gregorio", "Paredes", "Nava", "1971-09-25", "H", "PANG710925HMCRVR0", "Ejido Loma del Oyamel"),
        ("Celia", "Mendoza", "Lara", "1975-06-18", "M", "MELC750618MMCNRL0", "Comunidad San Juan de la Sierra"),
    ],
    "PS": [
        ("Patricia", "Morales", "Ortega", "1986-03-17", "M", "MOOP860317MMCRRT0", "Rancho El Pinar"),
        ("Fernando", "Gómez", "Luna", "1977-10-30", "H", "GOLF771030HMCMNR0", "Predio La Joya"),
        ("Adriana", "Cruz", "Peña", "1990-07-11", "M", "CUPA900711MMCRXD0", "Rancho Los Encinos"),
    ],
    "RHF": [
        ("Hilario", "Rojas", "Téllez", "1967-02-14", "H", "ROTH670214HMCJLL0", "Ejido Cañada del Agua"),
        ("Estela", "Vargas", "Camacho", "1974-11-08", "M", "VACE741108MMCRMS0", "Comunidad Barranca del Río"),
        ("Octavio", "Salazar", "Fuentes", "1969-07-30", "H", "SAFO690730HMCLNC0", "Ejido Manantiales del Sur"),
    ],
    "PSA": [
        ("Rodolfo", "Aguirre", "Montiel", "1966-05-21", "H", "AUMR660521HMCGND0", "Ejido Cerro Pelón del Lago"),
        ("Marcela", "Ríos", "Delgado", "1978-10-16", "M", "RIDM781016MMCSLR0", "Comunidad Rincón del Bosque"),
        ("Arturo", "Pineda", "Serrano", "1972-01-28", "H", "PISA720128HMCNRR0", "Ejido San Gaspar del Monte"),
    ],
    # PEG: la persona es el Guardabosque y el «predio» es el núcleo agrario que lo propone (con su Comisariado).
    "PEG": [
        ("Ezequiel", "Galicia", "Romero", "1991-02-26", "H", "GARE910226HMCLMZ0", "Ejido Santa Isabel Chalma"),
        ("Maribel", "Castillo", "Huerta", "1987-06-14", "M", "CAHM870614MMCSRR0", "Ejido San Diego Huehuecalco"),
        ("Heriberto", "Salgado", "Téllez", "1983-11-19", "H", "SATH831119HMCLLR0", "Ejido San Pedro Nexapa"),
    ],
}


def _modulo(nombre):
    ruta = REPO / "herramientas" / f"{nombre}.py"
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _caso(gen, clave, i):
    """El caso de la guía con la persona y el predio número ``i``."""
    nombres, ap1, ap2, nacimiento, sexo, curp17, predio = PERSONAS[clave][i]
    info = copy.deepcopy(gen.CASOS[clave])
    s = info["solicitante"]
    curp = gen.curp_con_dv(curp17)
    if "guardabosque" in s:  # PEG
        g = s["guardabosque"]
        g.update({"nombre_completo": f"{nombres} {ap1} {ap2}", "nombres": nombres, "primer_apellido": ap1,
                  "segundo_apellido": ap2, "curp": curp, "fecha_nacimiento": nacimiento, "sexo": sexo,
                  "folio_identificacion": f"IDMEX{curp[4:10]}{i:02d}", "telefono": f"59797{90 + i:02d}{20 + i:03d}",
                  "correo": f"guardabosque.{ap1.lower()}@example.com".translate(str.maketrans("áéíóúñ", "aeioun"))})
        s["nombre"] = info["predio"] = predio
        info["localidad"] = predio.removeprefix("Ejido ").removeprefix("Comunidad ")
        return info
    nombre = f"{nombres} {ap1} {ap2}"
    correo = f"{nombres.split()[0].lower()}.{ap1.lower()}@example.com".translate(str.maketrans("áéíóúñ", "aeioun"))
    telefono = f"59797{80 + i:02d}{10 + i:03d}"
    if info.get("tipo_persona") == "nucleo_agrario":
        s.update({"nombre": predio, "nombres": nombres, "primer_apellido": ap1, "segundo_apellido": ap2,
                  "curp": curp, "rfc": f"N{clave[:2]}9{i}0315A{i}2", "fecha_nacimiento": nacimiento, "sexo": sexo,
                  "folio_identificacion": f"IDMEX{curp[4:10]}{i:02d}", "telefono": telefono, "correo": correo})
        s["comisariado"] = {**s["comisariado"], "presidente": nombre, "presidente_curp": curp}
        s["fo_pb_502"] = {**s.get("fo_pb_502", {}), "f502_telefono_fijo": telefono,
                          "f502_celular": f"55{curp[4:10]}{i:02d}", "f502_correo": correo}
        info["predio"] = predio
        info["localidad"] = predio.removeprefix("Ejido ").removeprefix("Comunidad ")
        return info
    s.update({"nombre": nombre, "nombres": nombres, "primer_apellido": ap1, "segundo_apellido": ap2,
              "curp": curp, "rfc": curp[:10] + f"A{i}1", "fecha_nacimiento": nacimiento, "sexo": sexo,
              "folio_identificacion": f"IDMEX{curp[4:10]}{i:02d}", "telefono": telefono, "correo": correo})
    s["fo_pb_502"] = {**s.get("fo_pb_502", {}), "f502_telefono_fijo": telefono, "f502_celular": f"55{curp[4:10]}{i:02d}",
                      "f502_correo": correo, "f502_notificacion_persona": f"Juan {ap1} {ap2}"}
    s["segunda_beneficiaria"] = {"nombre": "Juan", "primer_apellido": ap1, "segundo_apellido": ap2}
    info["predio"] = predio
    return info


def _avanzar_hasta_comite(exp, info, ocupados):
    """Lo que pasa entre el registro y la sesión del Comité, con los servicios del sistema y sus usuarios (como lo hace la
    demostración): visita con polígono, envío a la Dirección, validación y los dos dictámenes. Queda «Dictaminada»."""
    from django.core.exceptions import ValidationError
    from django.db import transaction

    from dictamen import juridico, tecnico
    from dictamen.demo import propiedad_en_regla, verificacion_revisada
    from nucleo.demo import cuadro_en_municipio, visita_y_poligono
    from nucleo.models import Usuario
    from recepcion import servicios as recepcion

    deleg = Usuario.objects.get(username=info["usuario_ventanilla"])
    direccion = Usuario.objects.get(username=info["usuario_direccion"])
    juridica = Usuario.objects.get(username="juridica")
    if exp.programa.usa_poligono:
        ha = info.get("superficie_ha") or 1
        levantado = "prestador" if exp.programa.clave == "MFS" else "delegacion"
        quien = "Prestador de servicios forestales (RFN)" if levantado == "prestador" else "Brigada de la Delegación"
        ultimo = None
        for d in DESPLAZAMIENTOS:
            if (exp.predio.municipio_id, d) in ocupados:
                continue
            try:
                with transaction.atomic():
                    visita_y_poligono(deleg, exp, cuadro_en_municipio(exp.predio.municipio, ha, d),
                                      levantado_por=levantado, quien=quien)
                ocupados.add((exp.predio.municipio_id, d))
                break
            except ValidationError as e:
                ultimo = e
        else:
            raise ValidationError(f"{exp.folio}: ningún polígono de prueba cupo en el municipio ({ultimo}).")
    recepcion.enviar_a_direccion(deleg, exp)
    recepcion.validar_expediente(direccion, exp)
    exp.refresh_from_db()
    tecnico.dictaminar(direccion, exp, "factible", "Cumple los criterios técnicos de elegibilidad de las reglas.",
                       verificacion_revisada(exp))
    exp.refresh_from_db()
    tipo_doc = "carpeta_basica" if exp.tipo_persona.clave == "nucleo_agrario" else "escritura"
    juridico.dictaminar(juridica, exp, "procedente", "Documentación legal completa y vigente.",
                        propiedad=propiedad_en_regla(exp, tipo_documento=tipo_doc))
    exp.refresh_from_db()
    return exp


def inyectar():
    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.db import transaction

    from nucleo.models import Expediente

    rev = _modulo("revisar_formulario_registro")
    gen = _modulo("generar_datos_prueba_programas")
    formulario = __import__("json").loads(rev.SALIDA_JSON.read_text(encoding="utf-8"))
    por_omision = int(os.environ.get("CANTIDAD", "3"))
    programas = []
    for parte in os.environ.get("PROGRAMAS", "CC:3 PS:3 PEG:2").split():
        clave, _, n = parte.partition(":")
        clave, n = clave.upper(), int(n or por_omision)
        if clave not in PERSONAS:
            sys.exit(f"{clave}: no hay personas de prueba para ese programa (hay {', '.join(PERSONAS)}).")
        if not 1 <= n <= len(PERSONAS[clave]):
            sys.exit(f"{clave}: la cantidad va de 1 a {len(PERSONAS[clave])}.")
        programas.append((clave, n))
    simular = os.environ.get("SIMULAR") == "1"
    hasta = os.environ.get("HASTA", "comite")
    if hasta not in ("comite", "registro"):
        sys.exit("HASTA es «comite» o «registro».")
    ocupados = set()

    hechos, repetidas, fallas = [], 0, 0
    with transaction.atomic():
        for clave, cantidad in programas:
            for i in range(cantidad):
                info = _caso(gen, clave, i)
                cliente, ejercicio, tipo_persona, modalidad = rev._caso(clave, info)
                html = rev._pintar(cliente, ejercicio, tipo_persona, modalidad, rev._extra(info))
                datos, archivos = {}, {}
                for paso in gen.llenado_registro(clave, info, formulario[clave]):
                    nombre, valor = paso["name"], paso.get("enviar")
                    if valor is None:
                        continue
                    if paso.get("archivo"):
                        ruta = gen.SALIDA / clave / paso["archivo"]
                        archivos[nombre] = SimpleUploadedFile(ruta.name, ruta.read_bytes())
                    elif nombre in rev.SELECTS_DE_LA_BASE:
                        datos[nombre] = rev._opcion_por_texto(html, nombre, valor)
                    elif valor == "{hoy}":
                        datos[nombre] = date.today().isoformat()
                    elif nombre in datos:
                        prev = datos[nombre]
                        datos[nombre] = (prev + [valor]) if isinstance(prev, list) else [prev, valor]
                    else:
                        datos[nombre] = valor
                antes = Expediente.objects.order_by("-pk").values_list("pk", flat=True).first() or 0
                datos["coincidencia_motivo"] = "Solicitud de prueba de otra persona"  # comparten predio o núcleo (A10)
                r = cliente.post("/recepcion/registrar/", {**datos, **archivos}, HTTP_HOST="localhost")
                nuevo = Expediente.objects.filter(pk__gt=antes).order_by("-pk").first()
                if r.status_code == 302 and nuevo is not None and nuevo.acuses.filter(tipo="recepcion").exists():
                    if hasta == "comite":
                        try:
                            with transaction.atomic():
                                nuevo = _avanzar_hasta_comite(nuevo, info, ocupados)
                        except Exception as e:  # se informa y no se guarda nada (la transacción se deshace)
                            fallas += 1
                            print(f"{clave}: {nuevo.folio} se registró pero no llegó a «Dictaminada»: {e}")
                            continue
                    hechos.append(nuevo)
                    persona = info["solicitante"].get("guardabosque", {}).get("nombre_completo") or info["solicitante"]["nombre"]
                    print(f"{clave}: {nuevo.folio} · {persona} · {info['predio']} · "
                          f"{nuevo.fecha_recepcion:%Y-%m-%d} · {nuevo.estado}")
                elif r.status_code == 302 and nuevo is None and "/recepcion/expediente/" in r.headers["Location"]:
                    # El mismo envío del mismo día lleva al expediente que ya existe (U49): no es una falla.
                    repetidas += 1
                    folio = r.headers["Location"].split("/recepcion/expediente/")[1].split("/")[0]
                    print(f"{clave}: {info['solicitante']['nombre']} ya estaba registrada con el folio {folio}; se omite.")
                else:
                    fallas += 1
                    print(f"{clave}: NO se registró la solicitud de {info['solicitante']['nombre']} (respuesta {r.status_code})")
                    import re
                    texto = r.content.decode(errors="replace")
                    errores = re.findall(r"Corrija lo siguiente:</div>\s*<ul[^>]*>(.*?)</ul>", texto, re.S)
                    errores += re.findall(r'class="[^"]*(?:invalid-feedback|errorlist)[^"]*"[^>]*>(.*?)</(?:div|ul|span)>', texto, re.S)
                    for m in errores:
                        for item in re.split(r"<li>", m):
                            limpio = " ".join(re.sub("<[^>]+>", " ", item).split())
                            if limpio:
                                print("   -", limpio[:400])
        if fallas:
            print(f"{fallas} solicitud(es) no se registraron: no se guardó ninguna.")
            transaction.set_rollback(True)
        elif simular:
            print(f"SIMULAR=1: {len(hechos)} solicitudes registradas y deshechas (nada quedó en la base).")
            transaction.set_rollback(True)
        else:
            print(f"Listo: {len(hechos)} solicitudes registradas hoy"
                  + (" y dictaminadas, listas para la sesión del Comité" if hechos and hasta == "comite" else "")
                  + (f"; {repetidas} ya estaban." if repetidas else "."))
    if fallas:
        sys.exit(1)


if __name__ == "__main__":
    inyectar()
