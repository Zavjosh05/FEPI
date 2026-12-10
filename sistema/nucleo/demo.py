"""Datos de demostración: usuarios por unidad y solicitudes de Capturando Carbono 2026 en varios estados.

Las contraseñas son de prueba (documentadas en el README); nunca usar en un servidor real.
Todo se crea con las mismas funciones que usan las pantallas, así que los acuses, la bitácora y
los estados son los que produciría el sistema.
"""
from datetime import timedelta
from decimal import Decimal
import json
import math

from django.contrib.gis.geos import MultiPolygon, Polygon
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from . import reloj
from .demo_calendario import cuando
from .models import ClaveRol, Ejercicio, Expediente, Municipio, Predio, RolUsuario, Tecnico, TipoUnidad, Unidad, Usuario

CONTRASENA_DEMO = "Probosque2026"

USUARIOS = [
    # usuario, nombre, apellido, clave de unidad, cargo, es_staff, rfc, curp (ficticios para pruebas locales V-02)
    ("admin", "Administración", "del sistema", None, "Administración de catálogos", True, "ADMS800101AB1", "ADMS800101HMCDMS09"),
    ("del_amecameca", "Laura", "Mendoza Ruiz", "AMECAMECA", "Ventanilla de la Delegación", False, "MERL820418AB1", "MERL820418MMCNDR03"),
    ("del_toluca", "Jorge", "Salinas Pérez", "TOLUCA", "Ventanilla de la Delegación", False, "SAPJ810612CD2", "SAPJ810612HMCLRN01"),
    ("del_valle", "Rosa", "Albarrán Díaz", "VALLE_DE_BRAVO", "Ventanilla de la Delegación", False, "ALDR830925EF3", "ALDR830925MMCLBD04"),
    ("dir_drff", "Martha", "Galindo Torres", "DRFF", "Área técnica de Capturando Carbono", False, "GATM790210GH4", "GATM790210MMCLTR08"),
    ("dir_dpf", "Ernesto", "Vargas Lima", "DPF", "Área responsable de Guardabosques", False, "VALE770815IJ5", "VALE770815HMCRLM02"),
    ("juridica", "Andrea", "Cortés Nava", "UJ", "Dictamen jurídico", False, "CONA841103KL6", "CONA841103MMCRNV07"),
    ("comite", "Raúl", "Hernández Sosa", "STC", "Secretaría Técnica del Comité", False, "HESR760522MN7", "HESR760522HMCRNS05"),
    ("finanzas", "Sofía", "Reyes Olvera", "DAFGD", "Pagos", False, "REOS850719OP8", "REOS850719MMCYSL00"),
    ("vivero", "Tomás", "Pliego Luna", "VIVERO-DEMO", "Entrega de planta", False, "PILT801008QR9", "PILT801008HMCLGN06"),
    ("fiduciaria", "Iván", "Montes Cruz", "FIDUCIARIA", "Cheques del FIPASAHEM", False, "MOCI820314ST0", "MOCI820314HMCNTR04"),
    # Roles operativos de campo, verificación y titulares (HU-8.4)
    ("tec_amecameca", "Carlos Alberto", "Morales Reyes", "AMECAMECA", "Técnico Forestal Comisionado", False, "MORC840512TU1", "MORC840512HMCRLR02"),
    ("ver_amecameca", "Mónica", "Salinas León", "AMECAMECA", "Personal verificador en campo", False, "SALM860720VW2", "SALM860720MMCLNL06"),
    ("tit_amecameca", "Ricardo", "Fuentes Estrada", "AMECAMECA", "Titular de Delegación Amecameca", False, "FUER750315XY3", "FUER750315HMCNTR01"),
    ("tec_valle", "Roberto Carlos", "Castañeda López", "VALLE_DE_BRAVO", "Técnico Forestal Comisionado", False, "CALR830808ZA4", "CALR830808HMCSLP05"),
    ("ver_valle", "Patricia", "Ríos Morales", "VALLE_DE_BRAVO", "Personal verificador en campo", False, "RIMP871014BC5", "RIMP871014MMCRMR03"),
    ("tit_valle", "Fernando", "Ávila Cruz", "VALLE_DE_BRAVO", "Titular de Delegación Valle de Bravo", False, "AICF740902DE6", "AICF740902HMCVCR08"),
    ("tit_toluca", "Gabriela", "Paredes Soto", "TOLUCA", "Titular de Delegación Toluca", False, "PASG781122FG7", "PASG781122MMCRST04"),
    ("tit_drff", "Arturo", "Mejía Luna", "DRFF", "Titular de la DRFF", False, "MELA730418HI8", "MELA730418HMCJLN09"),
    ("tit_dpf", "Claudia", "Benítez Solís", "DPF", "Titular de la DPF", False, "BESC790605JK9", "BESC790605MMCNTL07"),
]

ROLES_DEMO = {
    "admin": [ClaveRol.ADMINISTRADOR],
    "tec_amecameca": [ClaveRol.TECNICO_CAMPO],
    "ver_amecameca": [ClaveRol.VERIFICADOR],
    "tit_amecameca": [ClaveRol.TITULAR, ClaveRol.OPERADOR],
    "tec_valle": [ClaveRol.TECNICO_CAMPO],
    "ver_valle": [ClaveRol.VERIFICADOR],
    "tit_valle": [ClaveRol.TITULAR, ClaveRol.OPERADOR],
    "tit_toluca": [ClaveRol.TITULAR, ClaveRol.OPERADOR],
    "tit_drff": [ClaveRol.TITULAR, ClaveRol.OPERADOR],
    "tit_dpf": [ClaveRol.TITULAR, ClaveRol.OPERADOR],
}

TECNICOS_USUARIO_DEMO = {
    "tec_amecameca": "TEC-AME-01",
    "tec_valle": "TEC-VDB-01",
}


def _pdf_demo(texto):
    """PDF mínimo de una página (sin WeasyPrint, para no tardar)."""
    contenido = f"BT /F1 14 Tf 60 720 Td ({texto}) Tj ET".encode("latin-1", "replace")
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(contenido)).encode() + b" >>\nstream\n" + contenido + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    salida = bytearray(b"%PDF-1.4\n")
    posiciones = []
    for i, obj in enumerate(objetos, 1):
        posiciones.append(len(salida))
        salida += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
    for p in posiciones:
        salida += f"{p:010d} 00000 n \n".encode()
    salida += f"trailer << /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(salida)


def datos_documento(exp):
    """Los datos inventados de un expediente para llenar un documento de prueba (``nucleo.documentos_prueba``)."""
    if exp is None:
        return {}
    persona, predio = exp.solicitante, exp.predio
    datos = dict(
        persona=persona.nombre, curp=persona.curp, rfc=persona.rfc, telefono=persona.telefono, correo=persona.correo,
        domicilio=persona.domicilio, tipo_persona=persona.tipo, localidad=predio.localidad,
        municipio=predio.municipio.nombre, predio=predio.nombre,
        superficie=exp.superficie_solicitada_ha or predio.superficie_declarada_ha,
        programa=exp.ejercicio.programa.nombre, clave_programa=exp.ejercicio.programa.clave, anio=exp.ejercicio.anio,
        modalidad=exp.modalidad.nombre if exp.modalidad_id else "", folio=exp.folio,
        delegacion=exp.delegacion.nombre_corto if exp.delegacion_id else "",
        fecha=timezone.localtime(exp.fecha_recepcion).date() if exp.fecha_recepcion else None,
    )
    try:
        pol = exp.poligonos.order_by("-id").first()
        if pol is not None:
            g = pol.geom.transform(32614, clone=True)
            datos["vertices"] = list(g[0].exterior_ring.coords)[:-1][:12]
    except Exception:  # sin polígono o sin GDAL: el plano dibuja uno aproximado
        pass
    return datos


# Del nombre o la descripción de un archivo de la demostración al tipo de documento de prueba.
_TIPOS_POR_NOMBRE = [
    (r"sesi[oó]n|casos|pagos|propuestas|evaluaci[oó]n", "documento_sesion", "texto"),
    (r"informe.*firmad|firmad.*informe|informe_firmado", "informe_final_firmado", None),
    (r"formato.*verificaci|formato_", "formato_verificacion", None),
    (r"informe", "informe_final", None),
    (r"contrato", "contrato_firmado", None),
    (r"helada|caso fortuito|siniestro", "acta_caso_fortuito", None),
    (r"desistimiento", "desistimiento", None),
    (r"pr[oó]rroga", "prorroga", None),
    (r"dep[oó]sito|reintegro", "comprobante_deposito", None),
    (r"defunci[oó]n|fallecimiento", "aviso_fallecimiento", None),
    (r"reporte", "reporte_mensual", None),
    (r"bit[aá]cora", "bitacora", None),
    (r"listado|padr[oó]n", "listado", "texto"),
    (r"cuenta|bancari", "documento_bancario", None),
]


def pdf_prueba(texto, exp=None, **datos):
    """Un documento de prueba con apariencia real (``nucleo.documentos_prueba``) según el nombre o la descripción del
    archivo, con los datos del expediente si se da."""
    import re

    from . import documentos_prueba as dp

    datos = {**datos_documento(exp), **datos}
    texto = (texto or "").replace("_", " ")
    for patron, tipo, titulo in _TIPOS_POR_NOMBRE:
        if re.search(patron, texto, re.I):
            return dp.pdf(tipo, re.sub(r"\.pdf$", "", texto).strip().capitalize() if titulo else None, **datos)
    return dp.para_requisito(texto, **datos)


def archivo_demo(nombre, texto=None, exp=None, **datos):
    """Un archivo PDF de demostración que parece un documento real (inventado y con la marca «DOCUMENTO DE PRUEBA»)."""
    return ContentFile(pdf_prueba(texto or nombre, exp, **datos), name=nombre)


def archivo_requisito(revision):
    """El documento que la persona entregaría para el requisito de la revisión, con los datos de su expediente."""
    from . import documentos_prueba as dp

    exp = revision.expediente
    return ContentFile(dp.para_requisito(revision.requisito.texto, **datos_documento(exp)),
                       name=f"{revision.requisito.clave}.pdf")


def _jpg_demo():
    """Imagen JPEG mínima válida (160 × 200 px, cabecera JFIF) para PEG-REQ-17 en pruebas y demostración."""
    return (
        b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
        b"\xff\xdb\x00C\x00\x03\x02\x02\x03\x02\x02\x03\x03\x03\x03\x04\x03\x03\x04\x05\x08\x05\x05\x04\x04\x05\n\x07\x07\x06\x08\x0c\n\x0c\x0c\x0b\n\x0b\x0b\r\x0e\x12\x10\r\x0e\x11\x0e\x0b\x0b\x10\x16\x10\x11\x13\x14\x15\x15\x15\x0c\x0f\x17\x18\x16\x14\x18\x12\x14\x15\x14"
        b"\xff\xc0\x00\x0b\x08\x00\xc8\x00\xa0\x01\x01\x11\x00"
        b"\xff\xc4\x00\x14\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x09"
        b"\xff\xc4\x00\x14\x10\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00"
        b"\xff\xda\x00\x08\x01\x01\x00\x00?\x00\xd2\xcf \xff\xd9"
    )


def _geojson_demo(municipio, hectareas, nombre="Poligono demo"):
    geom = cuadro_en_municipio(municipio, float(hectareas or 10))
    fc = {
        "type": "FeatureCollection",
        "features": [{"type": "Feature", "properties": {"nombre": nombre}, "geometry": json.loads(geom.geojson)}],
    }
    return json.dumps(fc).encode("utf-8")


def cuadro_en_municipio(municipio, hectareas, desplazamiento_m=(0, 0)):
    """Polígono cuadrado de ``hectareas`` dentro del municipio (para la demostración y las pruebas)."""
    centro = municipio.geom.point_on_surface.transform(32614, clone=True)
    lado = math.sqrt(float(hectareas) * 10000)
    x, y = centro.x + desplazamiento_m[0], centro.y + desplazamiento_m[1]
    h = lado / 2
    p = Polygon(((x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h), (x - h, y - h)), srid=32614)
    p.transform(4326)
    return MultiPolygon(p, srid=4326)


def crear_usuarios():
    for usuario, nombre, apellido, clave_unidad, cargo, staff, rfc, curp in USUARIOS:
        unidad = Unidad.objects.filter(clave=clave_unidad).first() if clave_unidad else None
        u, creado = Usuario.objects.get_or_create(username=usuario, defaults={
            "first_name": nombre, "last_name": apellido, "unidad": unidad, "cargo": cargo,
            "is_staff": staff, "is_superuser": staff, "rfc": rfc, "curp": curp,
        })
        if creado:
            u.set_password(CONTRASENA_DEMO)
            u.save()
        else:
            cambios = []
            if u.unidad != unidad:
                u.unidad = unidad
                cambios.append("unidad")
            if not u.rfc:
                u.rfc = rfc
                cambios.append("rfc")
            if not u.curp:
                u.curp = curp
                cambios.append("curp")
            if cambios:
                u.save()
        roles = ROLES_DEMO.get(usuario, [ClaveRol.OPERADOR] if unidad is not None else [])
        for rol in roles:
            RolUsuario.objects.get_or_create(usuario=u, rol=rol)
        clave_tec = TECNICOS_USUARIO_DEMO.get(usuario)
        if clave_tec:
            Tecnico.objects.filter(clave=clave_tec, usuario__isnull=True).update(usuario=u)
    asignar_municipios_base()


def asignar_municipios_base():
    """B-05 · Municipio base de cada técnico de la Delegación según ``datos/tecnicos.json`` (solo si no tiene uno)."""
    import json

    from django.conf import settings

    ruta = settings.DATOS_DIR / "tecnicos.json"
    if not ruta.exists():
        return 0
    with open(ruta, encoding="utf-8") as f:
        datos = json.load(f)
    n = 0
    for t in datos.get("tecnicos_delegacion", []):
        mun = Municipio.objects.filter(nombre=t.get("municipio_base", "")).first()
        if mun is not None:
            n += Tecnico.objects.filter(clave=t["clave"], municipio_base__isnull=True).update(municipio_base=mun)
    return n


def completar_requisitos(usuario, exp, faltar=(), fecha_archivo=None, con_visita=True):
    """Marca los requisitos: condicionales «no aplica», los demás entregados (o en archivo PROBOSQUE).
    Si el programa usa polígono y no hay faltantes, realiza también la visita técnica verificada (Paso 17)."""
    from recepcion import servicios
    from recepcion.models import EstadoRevision

    for r in exp.revisiones.select_related("requisito"):
        clave = r.requisito.clave
        if clave in faltar:
            servicios.revisar_requisito(usuario, r, EstadoRevision.FALTANTE, observaciones="No lo presentó")
        elif r.requisito.es_condicional:
            servicios.revisar_requisito(usuario, r, EstadoRevision.NO_APLICA)
        elif not r.requisito.requiere_documento:
            servicios.revisar_requisito(usuario, r, EstadoRevision.ENTREGADO)
        elif fecha_archivo and servicios.puede_usar_archivo_probosque(r):
            servicios.revisar_requisito(usuario, r, EstadoRevision.ENTREGADO, en_archivo_probosque=True,
                                        fecha_documento=fecha_archivo)
        elif clave == "MFS-REQ-17":
            ha = exp.superficie_solicitada_ha or Decimal("20")
            servicios.revisar_requisito(
                usuario, r, EstadoRevision.ENTREGADO,
                archivo=ContentFile(_geojson_demo(exp.predio.municipio, ha, exp.predio.nombre), name=f"{clave}.geojson"),
            )
        elif clave == "PEG-REQ-17":
            servicios.revisar_requisito(
                usuario, r, EstadoRevision.ENTREGADO,
                archivo=ContentFile(_jpg_demo(), name=f"{clave}.jpg"),
            )
        else:
            servicios.revisar_requisito(usuario, r, EstadoRevision.ENTREGADO,
                                        archivo=archivo_requisito(r))
    if not faltar and con_visita and exp.programa.usa_poligono and servicios.visita_verificada_vigente(exp) is None:
        ha = float(exp.superficie_solicitada_ha or Decimal("5"))
        visita_y_poligono(usuario, exp, cuadro_en_municipio(exp.predio.municipio, max(ha, 1.0)))


def visita_y_poligono(usuario, exp, geom, fecha=None, levantado_por="delegacion", quien="", origen="dibujo",
                      motivo_cambio=""):
    """Asigna un técnico del catálogo y registra la visita de campo verificada con su polígono (HU-1.3, Cambio 1)."""
    from recepcion import formularios_dinamicos, servicios
    from recepcion.models import ResultadoVisita
    from .models import Tecnico, TipoTecnico

    fecha = fecha or timezone.localdate()
    if servicios.documento_terreno_de(exp) is None:
        servicios.subir_terreno_declarado(
            usuario, exp, ContentFile(pdf_prueba(f"Terreno declarado {exp.predio.nombre}"), name="terreno_declarado.pdf"),
            descripcion="Croquis / plano de referencia del predio",
        )
    if levantado_por == "prestador" and formularios_dinamicos.permite_prestador_externo(exp.ejercicio):
        tec = Tecnico.objects.filter(activo=True, vigente=True, tipo=TipoTecnico.PRESTADOR, programas=exp.programa).first()
    else:
        tec = Tecnico.objects.filter(
            activo=True, tipo=TipoTecnico.DELEGACION, delegacion=exp.delegacion, programas=exp.programa,
        ).first()
    if tec is None:
        clave = f"TEC-{exp.delegacion.clave[:6]}-{exp.programa.clave}"
        tec, _ = Tecnico.objects.get_or_create(
            clave=clave,
            defaults={
                "tipo": TipoTecnico.DELEGACION, "nombre": quien or f"Brigada {exp.delegacion.nombre_corto}",
                "delegacion": exp.delegacion, "cargo": "Técnico forestal", "activo": True, "vigente": True,
            },
        )
        tec.programas.add(exp.programa)
    visita = servicios.asignar_tecnico(usuario, exp, tec, fecha, f"Cabecera municipal de {exp.predio.municipio.nombre}")
    visita = servicios.registrar_resultado_visita(
        usuario, visita, fecha, ResultadoVisita.COINCIDE, geom=geom, origen=origen,
        motivo_cambio=motivo_cambio or ("Actualización en visita técnica de campo" if servicios.poligono_vigente(exp) else ""),
        observaciones="Verificación en campo conforme al terreno declarado.",
    )
    confirmar_en_campo_demo(visita)
    return visita.poligono


def confirmar_en_campo_demo(visita, respuesta="si"):
    """B-06 · En la demostración, el técnico confirma en campo los criterios del dictamen con datos plausibles."""
    from dictamen.tecnico import criterios_confirmar_en_campo

    criterios = criterios_confirmar_en_campo(visita.expediente)
    if not criterios:
        return visita
    mod = visita.expediente.modalidad.clave if visita.expediente.modalidad_id else ""
    programa = visita.expediente.programa.clave
    if programa == "PS":
        tipo = "agropecuario"
    elif "navide" in mod:
        tipo = "plantacion_navidena"
    elif "reforest" in mod:
        tipo = "reforestacion"
    elif programa == "CC":
        tipo = "plantacion_maderable"
    else:
        tipo = "bosque_natural"
    visita.confirmaciones = {c["clave"]: respuesta for c in criterios}
    visita.densidad_pct = Decimal("72.5")
    visita.edad_estimada_anios = 6
    visita.tipo_cobertura = tipo
    visita._change_reason = "Confirmaciones de campo (B-06)"
    visita.save(update_fields=["confirmaciones", "densidad_pct", "edad_estimada_anios", "tipo_cobertura"])
    return visita


def _solicitud(usuario, ejercicio, municipio, predio, persona, tipo, modalidad, superficie, **extra):
    from recepcion import servicios

    tp = ejercicio.tipos_persona.get(clave=tipo)
    mod = ejercicio.modalidades.get(clave=modalidad) if modalidad else None
    datos = servicios.DatosSolicitud(
        ejercicio=ejercicio, municipio=Municipio.objects.get(nombre=municipio), nombre_predio=predio,
        tipo_persona=tp, modalidad=mod, solicitante_nombre=persona,
        solicitante_tipo=tipo if tipo in {"fisica", "juridica_colectiva", "nucleo_agrario"} else "juridica_colectiva",
        superficie_solicitada_ha=Decimal(superficie) if superficie is not None else None,
        observaciones="Solicitud de demostración.", **extra,
    )
    return servicios.registrar_solicitud(usuario, datos)


def paso(fecha, hora=10, minuto=0):
    """Reloj simulado en la fecha (con un tic de 2 s por lectura, para que cada renglón tenga su segundo)."""
    return reloj.en(cuando(fecha, hora, minuto), tic=2)


def crear_solicitudes():
    """Lote de CC 2026 de la recepción: cada paso en su fecha del calendario de la Convocatoria (recepción del 28-ene al
    27-mar; la validación de la Dirección se hace en el plazo de la ventanilla)."""
    from recepcion import servicios

    ejercicio = Ejercicio.objects.filter(programa__clave="CC", reglas_cargadas__isnull=False).order_by("-anio").first()
    if ejercicio is None:
        return 0
    u = {x.username: x for x in Usuario.objects.all()}
    creadas = 0

    def existe(nombre):
        return Predio.objects.filter(nombre=nombre, expedientes__ejercicio=ejercicio).exists()

    # 1) Recibida, revisión a medias (Amecameca): se registró en los últimos días de la recepción y el plazo de 5 días hábiles
    #    de la ventanilla (topado a la fecha límite de recepción, 27-mar) venció sin que la Delegación completara la revisión.
    if not existe("Los Ocotes"):
        with paso("2026-03-23", 9, 30):
            exp = _solicitud(u["del_amecameca"], ejercicio, "Amecameca", "Los Ocotes", "María Elena Castillo Rojas",
                             "fisica", "reforestacion", "6.5", curp="CARM700312MMCSJR05", localidad="San Pedro Nexapa")
        with paso("2026-03-23", 11):
            revs = list(exp.revisiones.select_related("requisito"))[:4]
            for r in revs:
                servicios.revisar_requisito(u["del_amecameca"], r, "entregado", archivo=archivo_requisito(r))
        creadas += 1

    # 2) Recibida, completa y con polígono: lista para enviar (Tlalmanalco, núcleo agrario)
    if not existe("Ejido San Rafael, paraje El Mirador"):
        with paso("2026-02-10", 10):
            exp = _solicitud(u["del_amecameca"], ejercicio, "Tlalmanalco", "Ejido San Rafael, paraje El Mirador",
                             "Ejido San Rafael", "nucleo_agrario", "plantacion_maderable", "48",
                             representante="Comisariado ejidal: Pedro Ramírez Solís", con_representante_legal=True)
            completar_requisitos(u["del_amecameca"], exp)
        with paso("2026-02-12", 12):
            visita_y_poligono(u["del_amecameca"], exp, cuadro_en_municipio(exp.predio.municipio, 47.2),
                              timezone.localdate() - timedelta(days=1), "delegacion",
                              "Ing. Carlos Ortega (Delegación Amecameca)")
        creadas += 1

    # 3) Enviada a la Dirección (Atlautla)
    if not existe("La Cañada"):
        with paso("2026-02-16", 10):
            exp = _solicitud(u["del_amecameca"], ejercicio, "Atlautla", "La Cañada", "Juan Carlos Pérez Galicia",
                             "fisica", "plantacion_navidena", "3.2", curp="PEGJ810523HMCRLN08")
            completar_requisitos(u["del_amecameca"], exp)
        with paso("2026-02-18", 12):
            visita_y_poligono(u["del_amecameca"], exp, cuadro_en_municipio(exp.predio.municipio, 3.1),
                              timezone.localdate() - timedelta(days=2), "delegacion",
                              "Brigada técnica de la Delegación Amecameca")
        with paso("2026-02-19", 10):
            servicios.enviar_a_direccion(u["del_amecameca"], exp)
        creadas += 1

    # 4) Aviso de faltantes notificado (Valle de Bravo, Amanalco), dentro de su plazo de 5 días hábiles
    if not existe("Rancho El Capulín"):
        with paso("2026-02-23", 10):
            exp = _solicitud(u["del_valle"], ejercicio, "Amanalco", "Rancho El Capulín", "Agroforestal Amanalco, S.P.R. de R.L.",
                             "juridica_colectiva", "reforestacion", "12", rfc="AAM120415K21",
                             representante="Lic. Beatriz Nava Ortiz", con_representante_legal=True)
            completar_requisitos(u["del_valle"], exp)
        with paso("2026-02-25", 10):
            servicios.enviar_a_direccion(u["del_valle"], exp)
        with paso("2026-03-04", 11):
            plano = exp.revisiones.filter(requisito__clave="CC-REQ-13").first()
            ine = exp.revisiones.filter(requisito__clave="CC-REQ-06").first()
            marcados = [r for r in (plano, ine) if r is not None]
            servicios.validar_expediente(
                u["dir_drff"], exp, [r.pk for r in marcados],
                "Se notifican dos faltantes; la persona solicitante los entrega en la Delegación.",
                observaciones_requisitos={
                    **({plano.pk: "El plano no trae la coordenada de un vértice del predio ni la escala."} if plano else {}),
                    **({ine.pk: "La identificación del representante legal está vencida (vigencia 2025)."} if ine else {}),
                })
        with paso("2026-03-05", 12):
            servicios.registrar_notificacion(u["del_valle"], servicios.aviso_vigente(exp))
        creadas += 1

    # 5) Refrendo validado con documentación vigente en PROBOSQUE y cambio de lugar del polígono (Zinacantepec)
    if not existe("Predio Agua Blanca"):
        with paso("2026-02-03", 10):
            exp = _solicitud(u["del_toluca"], ejercicio, "Zinacantepec", "Predio Agua Blanca", "Hilario Gómez Becerril",
                             "fisica", "reforestacion", "8", es_refrendo=True, curp="GOBH650101HMCMCL02")
            hoy = timezone.localdate()
            completar_requisitos(u["del_toluca"], exp, fecha_archivo=hoy.replace(year=hoy.year - 2))
        municipio = exp.predio.municipio
        with paso("2026-02-05", 12):
            visita_y_poligono(u["del_toluca"], exp, cuadro_en_municipio(municipio, 8.4),
                              timezone.localdate() - timedelta(days=1), "delegacion", "Téc. Ana Laura Zepeda")
        with paso("2026-02-10", 12):
            visita_y_poligono(u["del_toluca"], exp, cuadro_en_municipio(municipio, 7.9, (900, 600)),
                              timezone.localdate() - timedelta(days=1), "delegacion", "Téc. Ana Laura Zepeda",
                              motivo_cambio="La persona beneficiaria cambió el área por un incendio en la parte baja.")
        with paso("2026-02-11", 10):
            servicios.enviar_a_direccion(u["del_toluca"], exp)
        with paso("2026-02-17", 11):
            servicios.validar_expediente(u["dir_drff"], exp, [], "Refrendo: documentación legal vigente en archivo.")
        creadas += 1

    # 6) Desechada: no completó la documentación en los 5 días hábiles (vencían el 4-mar) (flujo alterno A) (Ozumba)
    if not existe("El Tecolote"):
        with paso("2026-02-24", 10):
            exp = _solicitud(u["del_amecameca"], ejercicio, "Ozumba", "El Tecolote", "Gregorio Linares Peña",
                             "fisica", "reforestacion", "2")
            completar_requisitos(u["del_amecameca"], exp, faltar=("CC-REQ-10",))
        with paso("2026-03-05", 10):
            exp.cambiar_estado("desechada", u["del_amecameca"],
                               motivo="No presentó el documento de propiedad dentro de los 5 días hábiles (8.1.1.2 fr. XIV).")
        creadas += 1
    return creadas


@transaction.atomic
def cargar_demo():
    crear_usuarios()
    return crear_solicitudes()
