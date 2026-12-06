"""Genera la carpeta completa ``datos_prueba_programas/`` en la raíz del repositorio con todos los datos,
documentos PDF/JPG, polígonos GeoJSON/KML/Shapefile (.zip), certificados e.firma de prueba, archivos inválidos
y guías paso a paso para verificar los seis programas de PROBOSQUE (CC, MFS, PS, RHF, PSA y PEG).

Uso:
    python herramientas/generar_datos_prueba_programas.py
"""
import io
import json
import math
import struct
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SISTEMA = RAIZ / "sistema"
SALIDA = RAIZ / "datos_prueba_programas"

_ALFABETO_CURP = "0123456789ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"


def curp_con_dv(base17: str) -> str:
    """Completa una CURP de 17 caracteres con su dígito verificador RENAPO oficial (módulo 10)."""
    base = base17.strip().upper()[:17]
    suma = sum(_ALFABETO_CURP.index(c) * (18 - i) for i, c in enumerate(base))
    dv = (10 - (suma % 10)) % 10
    return f"{base}{dv}"


def pdf_simple(titulo, lineas):
    """Genera un PDF válido (PDF-1.4) legible con título y líneas de texto."""
    def esc(t):
        return (
            t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            .encode("latin-1", "replace").decode("latin-1")
        )

    cmds = [
        "BT",
        "/F1 14 Tf",
        "55 740 Td",
        f"({esc(titulo)}) Tj",
        "/F1 10 Tf",
        "0 -26 Td",
    ]
    for linea in lineas:
        cmds.append(f"({esc(linea)}) Tj")
        cmds.append("0 -16 Td")
    cmds.append("ET")
    stream = "\n".join(cmds).encode("latin-1", "replace")
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    pos = []
    for i, o in enumerate(objs, 1):
        pos.append(len(out))
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for p in pos:
        out += f"{p:010d} 00000 n \n".encode()
    out += f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


def jpg_160x200():
    """Genera una imagen JPEG baseline válida de 160x200 px (requisito PEG-REQ-17)."""
    # Encabezado JPEG mínimo válido (SOI + APP0 + DQT + SOF0 160x200 + DHT + SOS + EOI)
    soi = b"\xff\xd8"
    app0 = b"\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    dqt = b"\xff\xdb\x00\x43\x00" + bytes([16] * 64)
    # SOF0: precision=8, height=200 (0x00C8), width=160 (0x00A0), 1 component (Y)
    sof0 = b"\xff\xc0\x00\x0b\x08\x00\xc8\x00\xa0\x01\x01\x11\x00"
    # DHT DC table 0 & AC table 0 (minimal valid Huffman tables)
    dht_dc = b"\xff\xc4\x00\x14\x00" + bytes([1] + [0] * 15) + b"\x00"
    dht_ac = b"\xff\xc4\x00\x14\x10" + bytes([1] + [0] * 15) + b"\x00"
    sos = b"\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00"
    # 20x25 = 500 blocks of 8x8 -> each block is DC=0 (1 bit '0') + EOB (1 bit '0') = 2 zero bits -> 125 zero bytes
    scan = b"\x00" * 125
    eoi = b"\xff\xd9"
    return soi + app0 + dqt + sof0 + dht_dc + dht_ac + sos + scan + eoi


def centro_municipio(nombre_mun):
    """Obtiene un punto interior confiable del municipio desde sistema/datos/municipios_edomex.geojson."""
    capa = json.loads((SISTEMA / "datos" / "municipios_edomex.geojson").read_text(encoding="utf-8"))
    for f in capa["features"]:
        if f["properties"]["nombre"].lower() == nombre_mun.lower():
            g = f["geometry"]
            anillo = g["coordinates"][0][0] if g["type"] == "MultiPolygon" else g["coordinates"][0]
            xs = [p[0] for p in anillo]
            ys = [p[1] for p in anillo]
            return (sum(xs) / len(xs), sum(ys) / len(ys))
    raise KeyError(f"Municipio no encontrado: {nombre_mun}")


def cuadro_lonlat(lon, lat, hectareas, dx_m=0.0, dy_m=0.0):
    """Polígono cuadrado en lon/lat (WGS84) con superficie aproximada en hectáreas."""
    lado_m = math.sqrt(hectareas * 10000.0)
    m_por_deg_lat = 110700.0
    m_por_deg_lon = 111320.0 * math.cos(math.radians(lat))
    cx = lon + dx_m / m_por_deg_lon
    cy = lat + dy_m / m_por_deg_lat
    hx = (lado_m / 2.0) / m_por_deg_lon
    hy = (lado_m / 2.0) / m_por_deg_lat
    return [
        [round(cx - hx, 6), round(cy - hy, 6)],
        [round(cx + hx, 6), round(cy - hy, 6)],
        [round(cx + hx, 6), round(cy + hy, 6)],
        [round(cx - hx, 6), round(cy + hy, 6)],
        [round(cx - hx, 6), round(cy - hy, 6)],
    ]


def escribir_geojson(ruta, anillo, nombre):
    fc = {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {"nombre": nombre},
            "geometry": {"type": "Polygon", "coordinates": [anillo]},
        }],
    }
    ruta.write_text(json.dumps(fc, indent=2, ensure_ascii=False), encoding="utf-8")


def escribir_kml(ruta, anillo, nombre):
    coords = " ".join(f"{x},{y},0" for x, y in anillo)
    kml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>\n'
        f'  <Placemark><name>{nombre}</name><Polygon><outerBoundaryIs><LinearRing>'
        f'<coordinates>{coords}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>\n'
        '</Document></kml>\n'
    )
    ruta.write_text(kml, encoding="utf-8")


def escribir_shapefile_zip(ruta, anillo_lonlat):
    """Empaqueta un Shapefile válido en EPSG:4326 (shp, shx, dbf, prj) dentro de .zip."""
    anillo = list(anillo_lonlat)
    area2 = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(anillo, anillo[1:]))
    if area2 > 0:
        anillo = anillo[::-1]  # exterior horario
    xs = [p[0] for p in anillo]
    ys = [p[1] for p in anillo]
    caja = struct.pack("<4d", min(xs), min(ys), max(xs), max(ys))
    contenido = struct.pack("<i", 5) + caja + struct.pack("<2i", 1, len(anillo)) + struct.pack("<i", 0)
    contenido += b"".join(struct.pack("<2d", x, y) for x, y in anillo)
    palabras = len(contenido) // 2

    def enc(lp):
        return (
            struct.pack(">7i", 9994, 0, 0, 0, 0, 0, lp)
            + struct.pack("<2i", 1000, 5)
            + caja
            + struct.pack("<4d", 0, 0, 0, 0)
        )

    shp = enc(50 + 4 + palabras) + struct.pack(">2i", 1, palabras) + contenido
    shx = enc(50 + 4) + struct.pack(">2i", 50, palabras)
    dbf = struct.pack("<4BIHH20x", 3, 126, 1, 1, 1, 32 + 32 + 1, 1 + 4)
    dbf += b"ID".ljust(11, bytes(1)) + b"N" + bytes(4) + bytes([4, 0]) + bytes(14) + bytes([0x0D])
    dbf += b"    1" + bytes([0x1A])
    prj = (
        'GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137,298.257223563]],'
        'PRIMEM["Greenwich",0],UNIT["Degree",0.017453292519943295]]'
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("predio.shp", shp)
        z.writestr("predio.shx", shx)
        z.writestr("predio.dbf", dbf)
        z.writestr("predio.prj", prj)
    ruta.write_bytes(buf.getvalue())


CASOS = {
    "CC": {
        "nombre": "Capturando Carbono",
        "formato": "FO-PB-501-A + FO-PB-502",
        "usa_rfn": False,
        "usa_poligono": True,
        "usuario_ventanilla": "del_amecameca",
        "usuario_direccion": "dir_drff",
        "municipio": "Amecameca",
        "tipo_persona": "fisica",
        "modalidad": "reforestacion",
        "superficie_ha": 10.0,
        "predio": "Paraje Los Pinos de Nexapa",
        "localidad": "San Pedro Nexapa",
        "solicitante": {
            "nombre": "Carlos Alberto Mendoza Soto",
            "nombres": "Carlos Alberto", "primer_apellido": "Mendoza", "segundo_apellido": "Soto",
            "curp": curp_con_dv("MESC840620HMCNDR0"), "rfc": "MESC8406204A1",
            "fecha_nacimiento": "1984-06-20", "sexo": "H", "estado_civil": "casado",
            "grado_estudios": "bachillerato", "tipo_identificacion": "INE",
            "folio_identificacion": "IDMEX84062001", "telefono": "5979781020",
            "correo": "carlos.mendoza@example.com",
            "calidad_juridica": "propietario",
            "domicilio": {"calle": "Av. Hidalgo", "num_ext": "45", "colonia": "Centro", "cp": "56900"},
            "fo_pb_502": {
                "f502_telefono_fijo": "5979781020", "f502_celular": "5512345678",
                "f502_correo": "carlos.mendoza@example.com",
                "f502_notificacion_persona": "Laura Mendoza Soto",
            },
            "segunda_beneficiaria": {"nombre": "Laura", "primer_apellido": "Mendoza", "segundo_apellido": "Soto"},
        },
        "campos_programa": {
            "pmf_vigente": "no", "predio_certificado": "no",
            "sup_reforestacion_ha": 10.0, "anio_establecimiento": 2019,
        },
        "tecnico_sugerido": "Ing. Carlos Alberto Morales Reyes (Delegación Amecameca — CC NO usa RFN)",
        "docs_etapas_posteriores": [
            ("contrato_firmado_CC.pdf", "Contrato de Adhesión firmado — Capturando Carbono"),
            ("comprobante_cuenta_bancaria_CC.pdf", "Estado de cuenta con CLABE interbancaria — CC"),
            ("propuesta_actividades_FO_PB_520_B.pdf", "FO-PB-520-B Propuesta de actividades CC"),
            ("informe_final_FO_PB_509_A.pdf", "FO-PB-509-A Informe Final de Actividades CC"),
            ("minuta_verificacion_campo_CC.pdf", "Minuta de verificación en campo — CC"),
        ],
    },
    "MFS": {
        "nombre": "Manejo Forestal Sustentable",
        "formato": "FO-PB-501-B + FO-PB-502",
        "usa_rfn": True,
        "usa_poligono": True,
        "usuario_ventanilla": "del_amecameca",
        "usuario_direccion": "dir_drff",
        "municipio": "Amecameca",
        "tipo_persona": "nucleo_agrario",
        "modalidad": "etf_pmf_maderable_95_250",
        "superficie_ha": 120.0,
        "predio": "Ejido Bosque Los Volcanes",
        "localidad": "San Antonio Zoyatzingo",
        "solicitante": {
            "nombre": "Ejido San Antonio Zoyatzingo",
            "nombres": "Roberto", "primer_apellido": "Martínez", "segundo_apellido": "Cruz",
            "curp": curp_con_dv("MACR780315HMCRTN0"), "rfc": "ESZ900101AB2",
            "fecha_nacimiento": "1978-03-15", "sexo": "H", "estado_civil": "casado",
            "grado_estudios": "secundaria", "tipo_identificacion": "INE",
            "folio_identificacion": "IDMEX78031502", "telefono": "5979782040",
            "correo": "ejido.zoyatzingo@example.com",
            "calidad_juridica": "ejido",
            "domicilio": {"calle": "Plaza Ejidal", "num_ext": "S/N", "colonia": "Centro", "cp": "56910"},
            "fo_pb_502": {
                "f502_telefono_fijo": "5979782040", "f502_celular": "5523456789",
                "f502_correo": "ejido.zoyatzingo@example.com",
                "f502_notificacion_persona": "Lucía Gómez Nava",
            },
            "comisariado": {
                "presidente": "Roberto Martínez Cruz",
                "presidente_curp": curp_con_dv("MACR780315HMCRTN0"),
                "secretario": "Lucía Gómez Nava",
                "secretario_curp": curp_con_dv("GONL810722MMCMNV0"),
                "tesorero": "Pedro Sánchez Díaz",
                "tesorero_curp": curp_con_dv("SADP751109HMCNDZ0"),
            },
            "segunda_beneficiaria": {
                "cargo": "secretario",
                "nombre": "Lucía", "primer_apellido": "Gómez", "segundo_apellido": "Nava",
            },
        },
        "campos_programa": {
            "recursos_aprovechar": "maderables",
            "prestador_rfn": "Ing. Raúl Antonio Ortega Villalobos — RFN-L3-PF-V2-0145-2021 (Libro 3, Persona Física, Vol. II, Núm. 0145, Año 2021)",
        },
        "tecnico_sugerido": "Ing. Raúl Antonio Ortega Villalobos (RFN-L3-PF-V2-0145-2021) o técnico de Delegación",
        "docs_etapas_posteriores": [
            ("contrato_adhesion_firmado_MFS.pdf", "Contrato de Adhesión firmado — MFS"),
            ("contrato_servicios_tecnicos_PSF_MFS.pdf", "Contrato de Prestación de Servicios Técnicos (RFN vigente)"),
            ("carta_compromiso_prestador_MFS.pdf", "Carta compromiso bajo protesta de decir verdad (RFN vigente)"),
            ("comprobante_cuenta_mancomunada_MFS.pdf", "Cuenta bancaria mancomunada del Núcleo Agrario"),
            ("bitacora_autorizacion_PMF_MFS.pdf", "Copia de Bitácora para autorización del PMF (2ª ministración)"),
            ("revision_entregable_MFS.pdf", "Constancia de revisión de entregable MFS"),
        ],
    },
    "PS": {
        "nombre": "Plantaciones Sustentables",
        "formato": "FO-PB-501-A + FO-PB-502",
        "usa_rfn": False,
        "usa_poligono": True,
        "usuario_ventanilla": "del_amecameca",
        "usuario_direccion": "dir_drff",
        "municipio": "Tlalmanalco",
        "tipo_persona": "fisica",
        "modalidad": "plantacion_forestal_comercial",
        "superficie_ha": 4.0,
        "predio": "Rancho Plantación Los Pinos",
        "localidad": "San Rafael",
        "solicitante": {
            "nombre": "María Guadalupe Ramírez Flores",
            "nombres": "María Guadalupe", "primer_apellido": "Ramírez", "segundo_apellido": "Flores",
            "curp": curp_con_dv("RAFM881105MMCLRN0"), "rfc": "RAFM8811059K3",
            "fecha_nacimiento": "1988-11-05", "sexo": "M", "estado_civil": "soltero",
            "grado_estudios": "licenciatura", "tipo_identificacion": "INE",
            "folio_identificacion": "IDMEX88110503", "telefono": "5979773050",
            "correo": "guadalupe.ramirez@example.com",
            "calidad_juridica": "propietario",
            "domicilio": {"calle": "Calle Pino", "num_ext": "18", "colonia": "San Rafael", "cp": "56740"},
            "fo_pb_502": {
                "f502_telefono_fijo": "5979773050", "f502_celular": "5534567890",
                "f502_correo": "guadalupe.ramirez@example.com",
                "f502_notificacion_persona": "Jorge Ramírez Flores",
            },
            "segunda_beneficiaria": {"nombre": "Jorge", "primer_apellido": "Ramírez", "segundo_apellido": "Flores"},
        },
        "campos_programa": {
            "pmf_vigente": "no", "predio_certificado": "no", "otro_programa_apoyo": "no",
            "ps_maderable_ha": 4.0,
        },
        "tecnico_sugerido": "Ing. Patricia Hernández Gómez (Delegación Amecameca — PS NO usa RFN)",
        "docs_etapas_posteriores": [
            ("contrato_firmado_PS.pdf", "Contrato de Adhesión firmado — Plantaciones Sustentables"),
            ("comprobante_cuenta_bancaria_PS.pdf", "Estado de cuenta bancario — PS"),
            ("carta_compromiso_vale_planta_PS.pdf", "Carta compromiso para Vale de Planta anticipado (opcional)"),
            ("formato_verificacion_campo_PS.pdf", "Formato de verificación en campo — PS (sobrevivencia y superficie)"),
        ],
    },
    "RHF": {
        "nombre": "Restauración Hidrológico-Forestal",
        "formato": "FO-PB-501-A + FO-PB-502",
        "usa_rfn": True,
        "usa_poligono": True,
        "usuario_ventanilla": "del_amecameca",
        "usuario_direccion": "dir_drff",
        "municipio": "Amecameca",
        "tipo_persona": "nucleo_agrario",
        "modalidad": "rfi_modalidad_dos",
        "superficie_ha": 8.0,
        "predio": "Microcuenca Barranca Honda",
        "localidad": "Santiago Cuauhtenco",
        "solicitante": {
            "nombre": "Comunidad Agraria Santiago Cuauhtenco",
            "nombres": "Miguel Ángel", "primer_apellido": "Castillo", "segundo_apellido": "Herrera",
            "curp": curp_con_dv("CAHM720918HMCSRN0"), "rfc": "CAS850410CD4",
            "fecha_nacimiento": "1972-09-18", "sexo": "H", "estado_civil": "casado",
            "grado_estudios": "secundaria", "tipo_identificacion": "INE",
            "folio_identificacion": "IDMEX72091804", "telefono": "5979784060",
            "correo": "comunidad.cuauhtenco@example.com",
            "calidad_juridica": "comunidad",
            "domicilio": {"calle": "Av. Reforma", "num_ext": "7", "colonia": "Cuauhtenco", "cp": "56905"},
            "fo_pb_502": {
                "f502_telefono_fijo": "5979784060", "f502_celular": "5545678901",
                "f502_correo": "comunidad.cuauhtenco@example.com",
                "f502_notificacion_persona": "Rosa María Juárez Vega",
            },
            "comisariado": {
                "presidente": "Miguel Ángel Castillo Herrera",
                "presidente_curp": curp_con_dv("CAHM720918HMCSRN0"),
                "secretario": "Rosa María Juárez Vega",
                "secretario_curp": curp_con_dv("JUVR790512MMCRVG0"),
                "tesorero": "Antonio Morales León",
                "tesorero_curp": curp_con_dv("MOLA740228HMCRLN0"),
            },
            "segunda_beneficiaria": {
                "cargo": "tesorero",
                "nombre": "Antonio", "primer_apellido": "Morales", "segundo_apellido": "León",
            },
        },
        "campos_programa": {
            "pmf_vigente": "no", "predio_certificado": "no",
            "rhf_mod_dos_ha": 8.0,
            "prestador_rfn": "Ing. Mariana Leticia Peñaloza Guzmán — RFN-L3-PF-V4-0412-2023 (opcional PTRFI)",
        },
        "tecnico_sugerido": "Ing. Luis Fernando Aguilar Soto (Delegación) o Prestador RFN (PTRFI)",
        "docs_etapas_posteriores": [
            ("contrato_firmado_RHF.pdf", "Contrato de Adhesión firmado — RHF"),
            ("comprobante_cuenta_mancomunada_RHF.pdf", "Cuenta bancaria mancomunada — RHF"),
            ("ptrfi_proyecto_tecnico_RHF.pdf", "Proyecto Técnico de Restauración Forestal Integral (PTRFI)"),
            ("formato_verificacion_campo_RHF.pdf", "Formato de verificación de conclusión de actividades — RHF"),
        ],
    },
    "PSA": {
        "nombre": "Pago por Servicios Ambientales Hidrológicos (PSAHEM)",
        "formato": "FO-PB-501-A + FO-PB-502",
        "usa_rfn": True,
        "usa_poligono": True,
        "usuario_ventanilla": "del_valle",
        "usuario_direccion": "dir_drff",
        "municipio": "Valle de Bravo",
        "tipo_persona": "nucleo_agrario",
        "modalidad": "cuenca_alta",
        "superficie_ha": 50.0,
        "predio": "Bosque Hidrológico Monte Alto",
        "localidad": "Avándaro",
        "solicitante": {
            "nombre": "Ejido Monte Alto Valle de Bravo",
            "nombres": "Ernesto", "primer_apellido": "Domínguez", "segundo_apellido": "Peralta",
            "curp": curp_con_dv("DOPE760812HMCMRN0"), "rfc": "EMA800520EF5",
            "fecha_nacimiento": "1976-08-12", "sexo": "H", "estado_civil": "casado",
            "grado_estudios": "preparatoria", "tipo_identificacion": "INE",
            "folio_identificacion": "IDMEX76081205", "telefono": "7262625070",
            "correo": "ejido.montealto@example.com",
            "calidad_juridica": "ejido",
            "domicilio": {"calle": "Camino Real", "num_ext": "22", "colonia": "Avándaro", "cp": "51200"},
            "fo_pb_502": {
                "f502_telefono_fijo": "7262625070", "f502_celular": "7225678901",
                "f502_correo": "ejido.montealto@example.com",
                "f502_notificacion_persona": "Silvia Reyes Carbajal",
            },
            "comisariado": {
                "presidente": "Ernesto Domínguez Peralta",
                "presidente_curp": curp_con_dv("DOPE760812HMCMRN0"),
                "secretario": "Silvia Reyes Carbajal",
                "secretario_curp": curp_con_dv("RECS800403MMCYCR0"),
                "tesorero": "Héctor Luna Esquivel",
                "tesorero_curp": curp_con_dv("LUEH771019HMCNLQ0"),
            },
            "segunda_beneficiaria": {
                "cargo": "secretario",
                "nombre": "Silvia", "primer_apellido": "Reyes", "segundo_apellido": "Carbajal",
            },
        },
        "campos_programa": {
            "pmf_vigente": "si", "predio_certificado": "no",
            "psa_fondos_concurrentes": "no",
            "prestador_rfn": "Ing. Fernando Esteban Chávez Pineda — RFN-L2-PF-V1-0098-2020 (opcional)",
        },
        "tecnico_sugerido": "Ing. Verónica Estrada Salazar (Delegación Valle de Bravo) o Asesor Técnico RFN",
        "docs_etapas_posteriores": [
            ("contrato_firmado_PSAHEM.pdf", "Contrato de Adhesión y FO-PB-520-A firmados — PSAHEM"),
            ("informe_final_actividades_PSAHEM.pdf", "Informe final de actividades y comprobación de gastos — PSAHEM"),
            ("minuta_verificacion_campo_PSAHEM.pdf", "Minuta de verificación en campo firmada — PSAHEM"),
        ],
    },
    "PEG": {
        "nombre": "Programa Estatal de Guardabosques (PEG)",
        "formato": "SOLICITUD-PEG (sin FO-PB-502)",
        "usa_rfn": False,
        "usa_poligono": False,
        "usuario_ventanilla": "del_amecameca",
        "usuario_direccion": "dir_dpf",
        "municipio": "Amecameca",
        "tipo_persona": "nucleo_agrario",
        "modalidad": "apoyo_monetario_guardabosque",
        "superficie_ha": None,
        "predio": "Ejido San Juan Grande",
        "localidad": "San Juan Grande",
        "solicitante": {
            "nombre": "Ejido San Juan Grande",
            "calidad_juridica": "ejido",
            "comisariado": {
                "presidente": "Francisco Javier Nava Ortiz",
                "presidente_curp": curp_con_dv("NAOF730614HMCNVR0"),
                "secretario": "Teresa Mendoza Ríos",
                "secretario_curp": curp_con_dv("MERT790821MMCNDR0"),
                "tesorero": "Guillermo Paredes Salas",
                "tesorero_curp": curp_con_dv("PASG760110HMCRDS0"),
            },
            "vigencia_organo": {"inicio": "2024-06-01", "fin": "2027-05-31"},
            "guardabosque": {
                "nombre_completo": "Margarito Sánchez Ruiz",
                "nombres": "Margarito", "primer_apellido": "Sánchez", "segundo_apellido": "Ruiz",
                "curp": curp_con_dv("SARM850415HMCNZR0"),
                "fecha_nacimiento": "1985-04-15", "sexo": "H", "estado_civil": "casado",
                "grado_estudios": "secundaria", "tipo_identificacion": "INE",
                "folio_identificacion": "IDMEX85041509", "telefono": "5979789012",
                "correo": "guardabosque.sanjuangrande@example.com",
                "domicilio": {"calle": "Calle Bosque", "num_ext": "10", "colonia": "San Juan Grande", "cp": "56900"},
            },
        },
        "campos_programa": {
            "criterios_seleccion": ["8.1.2 a) Pueblo originario", "8.1.2 b) Sin otro apoyo PROBOSQUE", "8.1.2 f) Bosque de Agua"],
        },
        "tecnico_sugerido": "PEG NO usa polígono ni RFN ni verificación de campo (opera con reportes mensuales evaluados por DPF y CASPEG)",
        "docs_etapas_posteriores": [
            ("contrato_firmado_PEG.pdf", "Contrato de Adhesión firmado — Guardabosque y Comisariado"),
            ("credencial_guardabosque_PEG.pdf", "Credencial gratuita de Guardabosque entregada"),
            ("comprobante_cuenta_guardabosque_PEG.pdf", "Estado de cuenta bancaria a nombre del Guardabosque"),
            ("reporte_mensual_junio_PEG.pdf", "Reporte mensual de actividades — Junio 2026"),
            ("acuse_deposito_ministracion_1_PEG.pdf", "Acuse de recibo del depósito firmado por el Guardabosque"),
        ],
    },
}


# ---------------------------------------------------------------------------------------------------------------------
# Flujo completo por programa (G-10): pasos con los expedientes de la demostración (``cargar_demo``) para seguir el
# trámite después del Comité sin esperar plazos reales. Estados tal como quedan después de una carga nueva
# (``docker compose down -v`` y ``docker compose up --build``). Cada renglón: (etapa, usuario, predio, folio, qué hacer,
# estado esperado al terminar).
# ---------------------------------------------------------------------------------------------------------------------
FLUJO_DEMO = {
    "CC": [
        ("Comité (consulta)", "comite", "Sesiones SO-CC-2026-01 y SO-CC-2026-02", "—",
         "Menú «Dictamen y Comité» → «Sesiones del Comité»: revisa convocatoria, listados, acta y acuerdos de una sesión ya celebrada.",
         "Sin cambio"),
        ("Publicación", "dir_drff", "Predio Agua Blanca y Las Trojes", "CC-2026-TOL-0005 · CC-2026-VAL-0011",
         "Menú «Publicación y contrato» → «Publicación»: abre la sesión, indica dónde se publica y pulsa «Publicar los listados». Después busca el folio en `/contrato/resultados/` sin sesión.",
         "Resultados publicados · por notificar"),
        ("Notificación", "del_amecameca", "Potrero Viejo", "CC-2026-AME-0012",
         "Menú «Publicación y contrato» → «Notificaciones» → «Registrar notificación» (medio, fecha y hora).",
         "Persona beneficiaria notificada"),
        ("Modelo de contrato", "juridica", "Plantilla base de CC", "—",
         "Menú «Publicación y contrato» → «Modelos»: abre la plantilla base de CC y pulsa «Registrar la revisión» para validarla (antes, `dir_drff` quita la marca «BORRADOR» con «Guardar versión nueva»).",
         "Modelo validado"),
        ("Contrato", "dir_drff", "Potrero Viejo", "CC-2026-AME-0012",
         "Pestaña «Contrato» → «Elaborar el contrato» con el modelo validado y después «Enviar a la Delegación».",
         "Contrato en la Delegación · por firmar"),
        ("Firma", "del_amecameca", "Potrero Viejo", "CC-2026-AME-0012",
         "Menú «Publicación y contrato» → «Firmas» → «Registrar la firma»: firma autógrafa digitalizada con `documentos/contrato_firmado_CC.pdf` y todos los puntos de verificación marcados. Descarga el acuse «Acceso al portal».",
         "Contrato firmado · en ejecución"),
        ("Oficio y cuenta", "del_amecameca", "Predio Santa Cruz", "CC-2026-AME-0016",
         "Pestaña «Pagos»: «Emitir el oficio de solicitud de pago» y sube `documentos/comprobante_cuenta_bancaria_CC.pdf` como comprobante de la cuenta.",
         "Contrato firmado · en ejecución (con oficio y cuenta)"),
        ("Solicitud de pago", "dir_drff", "Predio Santa Cruz", "CC-2026-AME-0016",
         "Pestaña «Pagos»: revisa la lista de soportes y pulsa «Enviar la solicitud a Administración y Finanzas».",
         "Ministración solicitada"),
        ("Pago", "finanzas", "Predio Las Palomas", "CC-2026-TOL-0014",
         "Menú «Pagos» → «Pagos»: «Aceptar la solicitud» y «Registrar el pago» (transferencia, referencia, fecha e importe igual al solicitado).",
         "Ministración pagada"),
        ("Comprobación en ventanilla", "del_toluca", "Predio Las Palomas", "CC-2026-TOL-0014",
         "Pestaña «Ejecución» → «Registrar una entrega recibida en ventanilla»: Informe Final con `documentos/informe_final_FO_PB_509_A.pdf`. Si el primer envío solo registra el inicio de actividades, registra la entrega otra vez.",
         "Comprobación enviada · por verificar"),
        ("Revisión satelital", "del_toluca", "Predio Las Palomas", "CC-2026-TOL-0014",
         "Pestaña «Ejecución» → «Ejecutar revisión satelital». Sin los rásters de la Calculadora la tarjeta dice «Revisión satelital no disponible»: es lo esperado.",
         "Sin cambio (la revisión nunca cambia el estado)"),
        ("Verificación en campo", "del_toluca", "Predio Las Palomas", "CC-2026-TOL-0014",
         "Pestaña «Ejecución» → «Verificación en campo»: documento `documentos/minuta_verificacion_campo_CC.pdf`, fecha, técnico de la Delegación y superficie verificada; «Registrar el resultado con su acuse». La tarjeta liga la última revisión satelital.",
         "Verificada"),
        ("Conclusión", "dir_drff", "Predio Las Palomas", "CC-2026-TOL-0014",
         "Si ya no queda ministración por pagar, «Dar por concluidas las actividades»; si queda la segunda, solicítala (pago proporcional a lo verificado).",
         "Actividades concluidas (o Ministración solicitada)"),
        ("Cierre del expediente", "dir_drff", "Predio La Ciénega", "CC-2026-AME-0013",
         "Pestaña «Seguimiento» → «Cerrar el expediente».",
         "Ejercicio cerrado"),
        ("Alterno A · faltantes", "del_valle", "Rancho El Capulín", "CC-2026-VAL-0004",
         "Pestaña «Validación»: «Registrar notificación a la persona solicitante»; marca lo faltante como entregado en «Requisitos» y «Reenviar a la Dirección con los faltantes».",
         "En revisión de la Dirección"),
        ("Alterno B · no factible", "juridica", "Cerro de la Cruz", "CC-2026-VAL-0010",
         "Consulta: la persona está en el Listado de Incumplidas (menú «Incumplidas») y el expediente quedó no factible.",
         "No factible (sin cambio)"),
    ],
    "MFS": [
        ("Registro (demostración)", "del_toluca", "Predio Agua Fría", "MFS-2026-TOL-0004",
         "Pestañas «Requisitos» y «Ubicación»: compara con tu solicitud nueva (visita de campo y envío a la Dirección).",
         "Solicitud recibida"),
        ("Oficio y cuenta", "del_valle", "Predio El Mirador", "MFS-2026-VAL-0003",
         "Pestaña «Pagos»: «Emitir el oficio de solicitud de pago» y sube `documentos/comprobante_cuenta_mancomunada_MFS.pdf`.",
         "Contrato firmado · en ejecución (con oficio y cuenta)"),
        ("Solicitud y pago", "dir_drff → finanzas", "Predio El Mirador", "MFS-2026-VAL-0003",
         "`dir_drff` envía la solicitud a Administración y Finanzas; `finanzas` la acepta y registra el pago por transferencia.",
         "Ministración pagada"),
        ("Acceso del prestador", "del_amecameca", "Bosque Los Volcanes (ETF)", "MFS-2026-AME-0001",
         "Pestaña «Ejecución» → «Dar acceso con su acuse» al prestador forestal (nombre, CURP y RFN del catálogo, por ejemplo RFN-L3-PF-V2-0145-2021).",
         "Sin cambio (acuse con código de primer acceso)"),
        ("Entregable ETF", "del_amecameca", "Bosque Los Volcanes (ETF)", "MFS-2026-AME-0001",
         "Pestaña «Ejecución» → registra en ventanilla la Copia de la Bitácora con `documentos/bitacora_autorizacion_PMF_MFS.pdf` (o la envía el prestador por el portal).",
         "Comprobación enviada · por verificar"),
        ("Revisión del entregable", "dir_drff", "Bosque Los Volcanes (ETF)", "MFS-2026-AME-0001",
         "Pestaña «Ejecución»: en MFS no hay visita ni revisión satelital; el área revisa el entregable y registra el resultado con `documentos/revision_entregable_MFS.pdf`.",
         "Verificada"),
        ("Segunda ministración", "dir_drff → finanzas", "Bosque Los Volcanes (ETF)", "MFS-2026-AME-0001",
         "Solicita la segunda ministración (soporte: Bitácora) y págala; después «Dar por concluidas las actividades».",
         "Actividades concluidas"),
        ("Prórroga por causa externa", "dir_drff", "Aserradero La Cumbre (FSC)", "MFS-2026-TOL-0002",
         "Pestaña «Seguimiento» → «Resolver la prórroga»: autorizada con plazo nuevo y adendum firmado (sube cualquier PDF de `documentos/`), o negada con motivo.",
         "Actividades en ejecución"),
    ],
    "PS": [
        ("Notificación y cita a firma", "del_toluca", "Rancho La Huerta", "PS-2026-TOL-0002",
         "Menú «Publicación y contrato» → «Notificaciones» → «Registrar notificación»; la pantalla muestra el plazo de la cita a firma.",
         "Persona beneficiaria notificada"),
        ("Firma", "del_amecameca", "Plantación Los Pinos", "PS-2026-AME-0001",
         "Menú «Publicación y contrato» → «Firmas» → «Registrar la firma» con `documentos/contrato_firmado_PS.pdf`. Al cargar la demostración queda a un día hábil de vencer: si ya venció, el sistema no la recibe (es lo esperado).",
         "Contrato firmado · en ejecución"),
        ("Sin firma en plazo", "dir_drff", "Cañada Seca", "PS-2026-VAL-0005",
         "Pestaña «Contrato» → «Liberar el recurso» con motivo.",
         "Recurso liberado"),
        ("Vale de Planta", "del_amecameca", "Plantación Los Pinos (ya firmada)", "PS-2026-AME-0001",
         "Menú «Publicación y contrato» → «Vales» → «Entregar el vale» (planta propuesta, vivero, fecha). Vigencia: 30 días naturales.",
         "Vale de Planta entregado · por surtir"),
        ("Salida de planta", "vivero", "Mirador de los Pinos", "PS-2026-AME-0003",
         "Menú «Publicación y contrato» → «Planta»: «Validar el vale» con su folio y «Entregar planta» por lo que falta (sin pasar lo autorizado).",
         "Planta entregada"),
        ("Vale vencido (negativa)", "vivero", "Ladera Verde", "PS-2026-TOL-0004",
         "Intenta «Validar el vale»: un vale vencido no es válido. En PS las reglas no prevén reposición.",
         "Sin cambio"),
        ("Pago", "finanzas", "Plantación El Cedro", "PS-2026-AME-0006",
         "Menú «Pagos» → «Pagos»: acepta la solicitud y registra el pago (70 %).",
         "Ministración pagada"),
        ("Revisión satelital y verificación", "del_toluca", "Plantación La Mesa", "PS-2026-TOL-0007",
         "Pestaña «Ejecución»: revisa la verificación con ajuste ya registrada (superficie y sobrevivencia) y ejecuta una revisión satelital para comparar.",
         "Verificada (sin cambio)"),
        ("Segunda ministración proporcional", "dir_drff", "Plantación La Mesa", "PS-2026-TOL-0007",
         "Pestaña «Pagos»: solicita la segunda ministración; el importe es la superficie verificada por el monto por hectárea menos lo ya ministrado.",
         "Ministración solicitada"),
    ],
    "RHF": [
        ("Lista de espera y reasignación", "dir_drff → comite", "Cerro La Mina", "RHF-2026-VAL-0011",
         "Menú «Seguimiento y cierre» → «Seguimiento»: con recurso liberado, «Proponer al Comité la reasignación»; `comite` registra el acuerdo en una sesión de seguimiento y el área lo cumple.",
         "Aprobada (al cumplir el acuerdo)"),
        ("Contrato", "dir_drff", "Paraje El Rocío", "RHF-2026-TOL-0010",
         "Pestaña «Contrato» → «Elaborar el contrato» con el modelo de RHF ya validado y «Enviar a la Delegación».",
         "Contrato en la Delegación · por firmar"),
        ("Envío del contrato", "dir_drff", "Barranca Honda", "RHF-2026-AME-0001",
         "Pestaña «Contrato» → «Enviar a la Delegación».",
         "Contrato en la Delegación · por firmar"),
        ("Firma", "del_amecameca", "Barranca Honda", "RHF-2026-AME-0001",
         "Menú «Publicación y contrato» → «Firmas» → «Registrar la firma» con `documentos/contrato_firmado_RHF.pdf`; en núcleo agrario marca Presidencia, Secretaría, Tesorería y sello.",
         "Contrato firmado · en ejecución"),
        ("Vale de Planta", "del_amecameca", "Cañada Verde", "RHF-2026-AME-0006",
         "Menú «Publicación y contrato» → «Vales» → «Entregar el vale». Vigencia: 15 días hábiles.",
         "Vale de Planta entregado · por surtir"),
        ("Salida de planta", "vivero", "Arroyo Claro", "RHF-2026-AME-0003",
         "Menú «Publicación y contrato» → «Planta»: valida el vale y registra la salida.",
         "Planta entregada"),
        ("Reposición del vale", "del_valle", "Cerro Gordo", "RHF-2026-VAL-0004",
         "«Reponer el vale»: cubre solo lo no entregado y pide confirmar que el vivero tiene planta.",
         "Vale de Planta entregado · por surtir"),
        ("Verificación con caso fortuito", "del_valle → dir_drff", "Manantial Alto", "RHF-2026-VAL-0007",
         "Pestaña «Ejecución»: revisa la verificación con incidencia; en «Seguimiento», la Dirección propone al Comité el caso fortuito.",
         "Verificada (sin cambio hasta el acuerdo)"),
        ("Incumplimiento y reintegro (consulta)", "juridica · finanzas", "Loma del Aire", "RHF-2026-AME-0009",
         "Pestaña «Seguimiento»: revisa aviso de omisiones, cancelación, requerimiento con valor de la planta y depósito ya registrados.",
         "Ejercicio cerrado (sin cambio)"),
        ("Cierre del ejercicio", "dir_drff → comite", "RHF 2026", "—",
         "Menú «Seguimiento y cierre» → «Cierre del ejercicio» → «Ver resultados finales»; «Publicar el padrón» y «Enviar el informe anual al Comité»; `comite` registra la recepción.",
         "Padrón publicado e informe recibido"),
    ],
    "PSA": [
        ("Publicación", "dir_drff", "Monte La Loma y Bosque El Zarco", "PSA-2026-VAL-0002 · PSA-2026-TOL-0001",
         "Menú «Publicación y contrato» → «Publicación» → «Publicar los listados».",
         "Resultados publicados · por notificar"),
        ("Revisión de la solicitud de pago", "finanzas", "Rancho El Pedregal", "PSA-2026-TOL-0003",
         "Menú «Pagos» → «Pagos» → «Aceptar la solicitud» (PSAHEM paga con cheque; no hay comprobante de cuenta).",
         "Ministración solicitada (aceptada)"),
        ("Remisión a la Fiduciaria", "comite", "Rancho El Pedregal", "PSA-2026-TOL-0003",
         "Pestaña «Pagos» → «Solicitar el pago a la Fiduciaria» (requiere el acuerdo «Instrucción de pago a la Fiduciaria»); plazo de 5 días hábiles.",
         "Remitida a la Fiduciaria"),
        ("Emisión del cheque", "fiduciaria", "Bosque Los Cedros", "PSA-2026-TOL-0005",
         "Menú «Pagos» → «Cheques» → «Emitir el cheque» (número único, importe igual al solicitado, fecha).",
         "Cheque emitido"),
        ("Envío del cheque", "fiduciaria", "Paraje Las Ánimas", "PSA-2026-VAL-0006",
         "«Enviar el cheque a la Delegación».",
         "Cheque en la Delegación · por entregar"),
        ("Entrega del cheque", "del_toluca", "Monte Alto", "PSA-2026-TOL-0007",
         "Menú «Pagos» → «Cheques» → «Registrar la entrega» (quién recibe, fecha y hora).",
         "Cheque entregado"),
        ("Cobro del cheque", "del_toluca", "Loma Verde", "PSA-2026-TOL-0009",
         "«Registrar que fue cobrado» con la fecha del cobro (plazo de 3 meses desde la entrega).",
         "Cheque entregado (cobrado)"),
        ("Informe final, revisión satelital y verificación", "del_valle", "Cerro del Venado", "PSA-2026-VAL-0008",
         "Pestaña «Ejecución»: registra en ventanilla el Informe Final con `documentos/informe_final_actividades_PSAHEM.pdf`, ejecuta la revisión satelital y registra la verificación con `documentos/minuta_verificacion_campo_PSAHEM.pdf`.",
         "Verificada"),
    ],
    "PEG": [
        ("Registro (demostración)", "del_valle", "Ejido San Lorenzo", "PEG-2026-VAL-0004",
         "Pestaña «Requisitos»: compara con tu solicitud nueva (PEG no tiene pestaña «Ubicación»).",
         "Solicitud recibida"),
        ("Solicitud de pago", "dir_dpf", "Ejido Santa Ana", "PEG-2026-TOL-0003",
         "Pestaña «Pagos»: en PEG no hay oficio de la Delegación; la Dirección de Protección Forestal envía la solicitud a Administración y Finanzas.",
         "Ministración solicitada"),
        ("Pago por depósito", "finanzas", "Ejido Santa Ana", "PEG-2026-TOL-0003",
         "Acepta la solicitud y registra el pago por depósito.",
         "Ministración pagada"),
        ("Reporte mensual por el portal", "Guardabosque", "Ejido San Juan", "PEG-2026-AME-0001",
         "`/portal/entrar/` con la cuenta del Guardabosque de la demostración (ver «Datos de demostración» del manual): «Mis envíos a la Delegación» → reporte mensual con `documentos/reporte_mensual_junio_PEG.pdf`.",
         "Reporte mensual entregado · por evaluar"),
        ("Revisión del reporte", "del_amecameca", "Ejido San Juan", "PEG-2026-AME-0001",
         "Menú «Ejecución y verificación» → «Evaluación de reportes» → «Registrar la revisión».",
         "Sin cambio (revisado)"),
        ("Evaluación y envío al CASPEG", "dir_dpf", "Ejidos San Juan, San Bartolo y Santa Ana", "—",
         "Tabla por periodo: «Guardar la evaluación» (cumple o no cumple con motivo) y «Enviar la evaluación de <periodo> al CASPEG».",
         "Reportes evaluados · por validar en el CASPEG"),
        ("Validación del CASPEG", "comite", "Periodo evaluado", "—",
         "Sesión de seguimiento → «Registrar acuerdo» de tipo «Validación de la evaluación de reportes mensuales (por periodo)».",
         "Actividades en ejecución (la siguiente ministración ya se puede solicitar)"),
        ("Cierre del ejercicio", "dir_dpf → comite", "PEG 2026", "—",
         "Menú «Seguimiento y cierre» → «Cierre del ejercicio»: resultados finales, padrón (muestra el núcleo agrario, no el nombre del Guardabosque) e informe anual.",
         "Padrón publicado e informe recibido"),
    ],
}

PARTICULARIDADES = {
    "CC": [
        "Formatos FO-PB-501-A (v15) y FO-PB-502 (v14); persona física en este caso.",
        "Usa polígono, visita técnica de campo y revisión satelital. No admite prestadores externos con RFN.",
        "Pago por transferencia: 100 % en una ministración hasta 5 ha; 70 y 30 % arriba de 5 ha.",
        "Sin Vale de Planta. Comprobación: aviso de término e Informe Final (FO-PB-509-A); verificación con minuta.",
    ],
    "MFS": [
        "Formatos FO-PB-501-B (v6, con 8 grupos prioritarios) y FO-PB-502; núcleo agrario con Comisariado completo.",
        "El polígono del estudio es el Shapefile `.zip` de `MFS-REQ-17`; la visita puede hacerla personal de la Delegación o un prestador con RFN vigente.",
        "En la firma (solo ETF) se piden el contrato de servicios técnicos y la carta compromiso del prestador.",
        "No hay verificación en campo ni revisión satelital en la ejecución: el área revisa la Bitácora (ETF) o la solicitud o plan de auditoría (FSC).",
        "Único programa con prórroga por causa externa (adendum).",
    ],
    "PS": [
        "Formatos FO-PB-501-A y FO-PB-502; no hay requisito de croquis: el terreno declarado se sube en la tarjeta de «Ubicación».",
        "Persona física: hasta 2 polígonos si es de hasta 1 ha; 5 en los demás casos. No admite prestadores externos con RFN.",
        "Vale de Planta con vigencia de 30 días naturales; sin reposición. La notificación incluye la cita a firma.",
        "Verificación con sobrevivencia; segunda ministración proporcional a lo verificado.",
    ],
    "RHF": [
        "Formatos FO-PB-501-A y FO-PB-502; núcleo agrario con Comisariado completo.",
        "Cada polígono debe tener al menos 0.25 ha; la visita puede hacerla personal de la Delegación o un prestador con RFN vigente.",
        "Vale de Planta con vigencia de 15 días hábiles y reposición; en Modalidad uno no hay planta.",
        "Verificación con sobrevivencia; segunda ministración proporcional a lo verificado.",
    ],
    "PSA": [
        "Formatos FO-PB-501-A y FO-PB-502; Delegación Valle de Bravo (`del_valle`).",
        "Puntos de priorización en el dictamen técnico; el Comité ordena por puntaje.",
        "Pago con cheque de la Fiduciaria, cada ministración con la instrucción de pago del Comité; sin comprobante de cuenta.",
        "Verificación con minuta; la visita puede hacerla personal de la Delegación o un prestador con RFN vigente.",
    ],
    "PEG": [
        "Formato propio SOLICITUD-PEG (sin FO-PB-502); el correo de contacto es obligatorio para el aviso de faltantes.",
        "Lo lleva la Dirección de Protección Forestal (`dir_dpf`) y lo aprueba el CASPEG.",
        "Sin polígono, sin visita técnica, sin revisión satelital y sin verificación en campo.",
        "Fotografía del Guardabosque en `.jpg` de 160 × 200 px; cuatro ministraciones del 25 % (supuesto) por depósito.",
        "La ejecución son reportes mensuales: revisión de la Delegación, evaluación de `dir_dpf` y validación del CASPEG.",
    ],
}


def _usuario_por_folio(folio):
    if "-AME-" in folio:
        return "del_amecameca"
    if "-TOL-" in folio:
        return "del_toluca"
    if "-VAL-" in folio:
        return "del_valle"
    return ""


def guia_flujo(clave, info, mun_slug):
    """Arma ``FLUJO_PRUEBA.md``: solicitud nueva con los archivos de la carpeta (recepción y dictamen) y, del Comité al
    cierre, los expedientes de la demostración (G-10)."""
    deleg = info["usuario_ventanilla"]
    direc = info["usuario_direccion"]
    peg = clave == "PEG"
    poligono = info["usa_poligono"]
    comite_txt = "CASPEG" if peg else ("Comité Técnico (FIPASAHEM)" if clave == "PSA" else "Comité del programa")
    anticipacion = "5 días hábiles (1 día si es extraordinaria)" if peg else "3 días hábiles (24 horas si es extraordinaria)"
    g = [
        f"# Flujo de prueba completo — {clave} ({info['nombre']})",
        "",
        "Guía para recorrer el trámite de punta a punta en la interfaz, paso a paso, con el usuario de cada paso y el estado",
        "que debe quedar. Complementa a [`GUIA_PRUEBA.md`](GUIA_PRUEBA.md), que trae los datos de captura, los documentos",
        "del registro y las pruebas negativas del formulario.",
        "",
        "## Antes de empezar",
        "",
        "1. Levanta el sistema desde `sistema/` (en Windows, con `wsl` delante): `docker compose down -v` y luego",
        "   `docker compose up --build`. Así la demostración se carga con la fecha de hoy y los expedientes de la parte 2",
        "   quedan en el estado que dice esta guía.",
        "2. Entra en **http://localhost:8080/entrar/**. Todos los usuarios usan la contraseña de demostración",
        "   **`Probosque2026`** (solo para pruebas locales). Cambia de usuario con **Salir**.",
        "3. Después de cada paso revisa el estado en la cabecera del expediente y compáralo con la columna «Estado esperado».",
        "   Si no coincide, anota el paso, el usuario, el folio y el mensaje de la pantalla (sección «Qué anotar si algo falla»).",
        "",
        "| Usuario | Para qué se usa en este programa |",
        "| --- | --- |",
        f"| `{deleg}` | Ventanilla de la Delegación: registro, requisitos{', ubicación y visita de campo' if poligono else ''}, notificaciones, firma{', vale' if clave in ('PS', 'RHF') else ''} y entregas |",
        f"| `{direc}` | Instancia Ejecutora: validación, dictamen técnico, publicación, contrato, solicitudes de pago{' y verificación' if not peg else ' y evaluación de reportes'} |",
        "| `juridica` | Dictamen jurídico, modelos de contrato, cancelaciones y requerimientos |",
        f"| `comite` | Secretaría Técnica: sesiones del {comite_txt} y acuerdos |",
        "| `finanzas` | Revisión y pago de ministraciones |",
    ]
    if clave in ("PS", "RHF"):
        g.append("| `vivero` | Validación del Vale de Planta y salidas de planta |")
    if clave == "PSA":
        g.append("| `fiduciaria` | Emisión y envío de cheques |")
    g += [
        "",
        "## Archivos de esta carpeta que se usan en el flujo",
        "",
        "| Paso | Archivo |",
        "| --- | --- |",
        "| Registro | `documentos/<clave del requisito>_" + clave + ".pdf` (lista completa en `GUIA_PRUEBA.md`) |",
    ]
    if poligono:
        g += [
            f"| Terreno declarado | `poligonos/terreno_declarado_{mun_slug}.geojson` |",
            f"| Resultado de la visita: coincide | `poligonos/poligono_tecnico_coincide_{mun_slug}.geojson` (4 % menos de superficie, dentro del umbral de 10 %) |",
            f"| Resultado de la visita: con diferencias | `poligonos/poligono_tecnico_con_diferencias_{mun_slug}.geojson` (25 % menos, supera el umbral) |",
            f"| Minuta de la visita técnica | `documentos/minuta_visita_tecnica_{clave}.pdf` |",
            "| Pruebas negativas del polígono | `poligonos/poligono_fuera_municipio_toluca.geojson`, `poligonos/poligono_invalido_autocruce.geojson` |",
        ]
    for fname, desc in info["docs_etapas_posteriores"]:
        g.append(f"| {desc} | `documentos/{fname}` |")
    g += [
        "| e.firma de prueba | `../firma_electronica/` (ver `GUIA_PRUEBA.md`, sección 4) |",
        "",
        "## Parte 1 · Solicitud nueva con los archivos de esta carpeta (recepción y dictamen)",
        "",
        "| # | Quién | Dónde | Qué hacer | Estado esperado |",
        "| --- | --- | --- | --- | --- |",
        f"| 1 | `{deleg}` | Bandeja → **Registrar solicitud** | Captura los datos de `GUIA_PRUEBA.md` (sección 1) y adjunta todos los documentos obligatorios. Pulsa **Registrar solicitud y generar acuse** y anota el folio | Solicitud recibida, con acuse de recepción |",
        f"| 1-A | `{deleg}` | Registro (variante R-1) | Repite el registro con otro predio marcando un documento obligatorio como **Faltante** con motivo | Solicitud recibida **sin acuse**; Aviso de documentación faltante en PDF enviado al correo (5 días hábiles) |",
        f"| 1-B | `{deleg}` | Pestaña **Requisitos** de la solicitud 1-A | **Revisar** → **Entregado** con su archivo | El sistema emite el acuse de recepción |",
    ]
    n = 2
    if poligono:
        tecnico = info["tecnico_sugerido"]
        g += [
            f"| {n} | `{deleg}` | Pestaña **Ubicación** → tarjeta «Archivo del terreno declarado» | Sube `poligonos/terreno_declarado_{mun_slug}.geojson` (si el croquis del registro es PDF, este archivo hace que el mapa dibuje la capa «Terreno declarado») | Solicitud recibida (terreno declarado cargado) |",
            f"| {n + 1} | `{deleg}` | Pestaña **Ubicación** → «Asignar técnico» | Elige del catálogo: {tecnico}. Fecha programada y lugar de reunión. La visita aparece en el panel «Visitas técnicas de campo por realizar» de la bandeja | Solicitud recibida (visita asignada) |",
            f"| {n + 2} | `{deleg}` | Pestaña **Ubicación** → resultado de la visita | Fecha real, minuta `documentos/minuta_visita_tecnica_{clave}.pdf`, resultado **Verificado: coincide** y polígono `poligonos/poligono_tecnico_coincide_{mun_slug}.geojson` | Solicitud recibida; la tarjeta muestra traslape y diferencia de superficie (unos 4 %, umbral 10 %) |",
        ]
        n += 3
    g += [
        f"| {n} | `{deleg}` | Pestaña **Requisitos** | **Enviar expediente digital a la Dirección** | En revisión de la Dirección |",
        f"| {n + 1} | `{direc}` | Pestaña **Validación** → **Abrir pantalla de validación** | Variante con faltantes: marca un requisito como **Faltante** con su observación y **Emitir aviso de faltantes** | Aviso de faltantes |",
        f"| {n + 2} | `{deleg}` | Pestaña **Validación** | **Registrar notificación a la persona solicitante**; en **Requisitos** marca lo faltante como entregado y **Reenviar a la Dirección con los faltantes** | En revisión de la Dirección |",
        f"| {n + 3} | `{direc}` | Pantalla de validación | Sin faltantes: **Validar expediente** | Validado · en dictamen |",
        f"| {n + 4} | `{direc}` | Pestaña **Dictámenes** → **Elaborar dictamen técnico** | Lista de verificación{' y puntos de priorización' if clave == 'PSA' else (' y puntaje 8.1.2' if peg else '')}; resultado **Factible** con su superficie{' (no mayor que la del polígono levantado)' if poligono else ''}. Abre el PDF `DT-…` | Validado · en dictamen (falta el jurídico) |",
        f"| {n + 5} | `juridica` | Pestaña **Dictámenes** → **Elaborar dictamen jurídico** | Documentación legal válida, propiedad o legal posesión y cotejo con el Listado de Incumplidas; resultado **Procedente**. Abre el PDF `DJ-…` | Dictaminada |",
        f"| {n + 6} | `comite` | Menú **Dictamen y Comité** → **Sesiones del Comité** | **Nueva sesión de aprobación** (con {anticipacion} de anticipación como mínimo), **Agregar documento**, **Enviar convocatoria** y **Generar propuesta** de listados | Dictaminada (en la propuesta de listados) |",
        f"| {n + 7} | `comite` | La misma sesión, **después de su fecha y hora** | **Registrar acta con los listados aprobados** (quórum, asistentes y votación). Desde aquí sigue la parte 2 con tu folio o con los de la demostración | Aprobada (persona beneficiaria) |",
        "",
        f"> **Por qué la parte 2 usa la demostración.** El acta solo se registra después de la sesión, y la convocatoria exige"
        f" {anticipacion} de anticipación; los plazos de firma y de pago también corren con la fecha real. Para no esperar,"
        " la parte 2 sigue el trámite con expedientes que la demostración deja en cada etapa. Si esperas a la fecha de la"
        " sesión, puedes seguir con tu propio folio en el mismo orden.",
        "",
        "### Pruebas negativas del flujo",
        "",
    ]
    neg = []
    if poligono:
        neg += [
            f"Intenta el dictamen técnico antes de registrar la visita verificada → el sistema lo impide («No se puede emitir el dictamen técnico sin una visita de campo verificada»).",
            f"Registra la visita como **Verificado con diferencias** con `poligonos/poligono_tecnico_con_diferencias_{mun_slug}.geojson` → la diferencia de superficie (unos 25 %) supera el umbral de 10 % y el dictamen técnico lo señala en el análisis cartográfico.",
            "Registra una visita como **No verificado** sin motivo → el sistema pide el motivo; con motivo, el dictamen técnico no puede ser factible.",
            "Como resultado de la visita sube `poligonos/poligono_fuera_municipio_toluca.geojson` o `poligonos/poligono_invalido_autocruce.geojson` → se rechaza.",
        ]
        if info["usa_rfn"]:
            neg.append("En «Asignar técnico» revisa que también aparezcan los prestadores con RFN vigente del programa (en CC, PS y PEG no aparecen).")
        else:
            neg.append("En «Asignar técnico» revisa que solo aparezca personal de la propia Delegación (este programa no admite prestadores con RFN).")
    neg += [
        "Envía a la Dirección con un requisito sin revisar o faltante → el botón no se habilita.",
        "En la validación, marca un faltante sin observación → el sistema pide la observación.",
        "Dictamen jurídico procedente con un documento legal «No válido» → el sistema lo impide.",
        "Registrar el acta sin marcar el quórum → el sistema lo impide.",
    ]
    if peg:
        neg.append("Registra sin correo de contacto con un faltante → en PEG el correo es obligatorio para el aviso.")
    g += [f"{i}. {t}" for i, t in enumerate(neg, 1)]
    g += [
        "",
        "## Parte 2 · Del Comité al cierre con expedientes de la demostración",
        "",
        "Busca cada expediente por su predio en la bandeja del usuario indicado (los folios son los de una carga nueva).",
        "Los pasos siguen el orden del trámite; cada uno usa el expediente que la demostración deja en esa etapa.",
        "",
        "| # | Etapa | Quién | Expediente | Qué hacer | Estado esperado |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for i, (etapa, usuario, predio, folio, que, estado) in enumerate(FLUJO_DEMO[clave], 1):
        g.append(f"| {i} | {etapa} | `{usuario}` | {predio} (`{folio}`) | {que} | {estado} |".replace("(`—`)", ""))
    g += [
        "",
        "## Parte 3 · Lo particular de este programa",
        "",
    ]
    g += [f"- {t}" for t in PARTICULARIDADES[clave]]
    g += [
        "",
        "## Qué anotar si algo falla",
        "",
        "- Programa, número de paso de esta guía, usuario y folio.",
        "- El estado antes y después, y el mensaje exacto de la pantalla.",
        "- Una captura de pantalla y, si aplica, el archivo de esta carpeta que usaste.",
        "- Si el problema es de un plazo (vencido o por vencer), la fecha de carga de la demostración.",
        "",
        "Con esos datos se puede repetir el paso y saber si el problema es del sistema, de los datos o de la guía.",
        "",
    ]
    return "\n".join(g)


def _emitir_cert_x509(nombre, rfc, curp, serie_ascii, ac_cert=None, ac_key=None, autofirmado=False):
    """Genera un par X.509 RSA-2048 (.cer DER + .key PKCS#8 DER cifrada con Probosque2026) con KeyUsage firma."""
    import datetime as dt
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    llave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ahora = dt.datetime.now(dt.timezone.utc)
    sujeto = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "MX"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Estado de Mexico"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "PROBOSQUE Pruebas Locales"),
        x509.NameAttribute(NameOID.COMMON_NAME, nombre),
        x509.NameAttribute(NameOID.X500_UNIQUE_IDENTIFIER, rfc.upper()),
        x509.NameAttribute(NameOID.SERIAL_NUMBER, curp.upper()),
    ])
    emisor = sujeto if (autofirmado or ac_cert is None) else ac_cert.subject
    firmante_key = llave if (autofirmado or ac_key is None) else ac_key
    cert = (
        x509.CertificateBuilder()
        .subject_name(sujeto)
        .issuer_name(emisor)
        .public_key(llave.public_key())
        .serial_number(int.from_bytes(serie_ascii.encode("ascii"), "big"))
        .not_valid_before(ahora - dt.timedelta(days=1))
        .not_valid_after(ahora + dt.timedelta(days=365))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True, content_commitment=True, key_encipherment=False,
                data_encipherment=False, key_agreement=False, key_cert_sign=False, crl_sign=False,
                encipher_only=False, decipher_only=False,
            ),
            critical=True,
        )
        .sign(firmante_key, hashes.SHA256())
    )
    cer_bytes = cert.public_bytes(serialization.Encoding.DER)
    key_bytes = llave.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(b"Probosque2026"),
    )
    return cer_bytes, key_bytes


def generar_efirma_x509_prueba(efirma_dir: Path):
    """Genera una AC de prueba (V-01, solo certificado público instalado en sistema/datos/ac_confianza/) y los
    pares X.509 RSA-2048 emitidos por esa AC (servidor público del_amecameca y beneficiario de CC), más un
    certificado autofirmado para pruebas negativas."""
    import datetime as dt
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    ac_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    ahora = dt.datetime.now(dt.timezone.utc)
    ac_sujeto = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "MX"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Estado de Mexico"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "PROBOSQUE Pruebas Locales"),
        x509.NameAttribute(NameOID.COMMON_NAME, "AC DE PRUEBA PROBOSQUE EDOMEX"),
    ])
    ac_cert = (
        x509.CertificateBuilder()
        .subject_name(ac_sujeto)
        .issuer_name(ac_sujeto)
        .public_key(ac_key.public_key())
        .serial_number(int.from_bytes(b"00001000000700000001", "big"))
        .not_valid_before(ahora - dt.timedelta(days=1))
        .not_valid_after(ahora + dt.timedelta(days=1825))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True, content_commitment=False, key_encipherment=False,
                data_encipherment=False, key_agreement=False, key_cert_sign=True, crl_sign=True,
                encipher_only=False, decipher_only=False,
            ),
            critical=True,
        )
        .sign(ac_key, hashes.SHA256())
    )
    ac_cer_bytes = ac_cert.public_bytes(serialization.Encoding.DER)
    # W-03 / X-03: una sola copia de la AC de prueba en datos_prueba_programas/firma_electronica/ac_prueba/
    ac_prueba_dir = efirma_dir / "ac_prueba"
    ac_prueba_dir.mkdir(parents=True, exist_ok=True)
    (ac_prueba_dir / "ac_prueba_probosque.cer").write_bytes(ac_cer_bytes)
    copia_raiz = efirma_dir / "ac_prueba_probosque.cer"
    if copia_raiz.exists():
        copia_raiz.unlink()

    # Par 1: servidor público de ventanilla (del_amecameca: Laura Mendoza Ruiz)
    cer_srv, key_srv = _emitir_cert_x509(
        "LAURA MENDOZA RUIZ", "MERL820418AB1", "MERL820418MMCNDR03",
        "00001000000700002026", ac_cert=ac_cert, ac_key=ac_key,
    )
    (efirma_dir / "certificado_prueba_probosque.cer").write_bytes(cer_srv)
    (efirma_dir / "llave_privada_prueba_probosque.key").write_bytes(key_srv)

    # Par 2: persona beneficiaria de prueba de CC (Carlos Alberto Mendoza Soto) para probar firma de contrato
    cer_ben, key_ben = _emitir_cert_x509(
        "CARLOS ALBERTO MENDOZA SOTO", "MESC8406204A1", curp_con_dv("MESC840620HMCNDR0"),
        "00001000000700002027", ac_cert=ac_cert, ac_key=ac_key,
    )
    (efirma_dir / "certificado_beneficiario_CC.cer").write_bytes(cer_ben)
    (efirma_dir / "llave_privada_beneficiario_CC.key").write_bytes(key_ben)

    # Par 3: certificado autofirmado (prueba negativa V-01: debe rechazarse)
    cer_auto, key_auto = _emitir_cert_x509(
        "CERTIFICADO AUTOFIRMADO INVALIDO", "MERL820418AB1", "MERL820418MMCNDR03",
        "00001000000700009999", autofirmado=True,
    )
    (efirma_dir / "certificado_autofirmado_invalido.cer").write_bytes(cer_auto)
    (efirma_dir / "llave_privada_autofirmado_invalido.key").write_bytes(key_auto)
    del ac_key


def generar():
    SALIDA.mkdir(parents=True, exist_ok=True)
    # 1. Par e.firma X.509 real de prueba (.cer + .key cifrada con Probosque2026)
    efirma_dir = SALIDA / "firma_electronica"
    efirma_dir.mkdir(exist_ok=True)
    generar_efirma_x509_prueba(efirma_dir)

    centro_toluca = centro_municipio("Toluca")
    resumen_readme = [
        "# Datos de prueba completos por programa (PROBOSQUE 2026)",
        "",
        "Esta carpeta contiene todos los archivos, polígonos, certificados de firma electrónica de prueba y guías",
        "de captura necesarios para probar de principio a fin cada uno de los **seis programas** del sistema.",
        "",
        "## Cómo levantar el sistema en WSL / Docker",
        "",
        "```bash",
        "cd sistema",
        "docker compose up --build",
        "```",
        "",
        "Abrir **http://localhost:8080/entrar/**. Contraseña de todos los usuarios de prueba: **`Probosque2026`**.",
        "",
        "## Usuarios por etapa del flujo (Miro 2026)",
        "",
        "| Usuario | Unidad | Rol en el flujo |",
        "| --- | --- | --- |",
        "| `del_amecameca` / `del_toluca` / `del_valle` | Delegaciones Regionales Forestales | Ventanilla única (registro fusionado con documentos, acuse firmado e impreso, polígono, notificaciones, firma de contrato, vale de planta, cheques, verificación) |",
        "| `dir_drff` | Dirección de Restauración y Fomento Forestal | Instancia Ejecutora de CC, MFS, PS, RHF y PSAHEM |",
        "| `dir_dpf` | Dirección de Protección Forestal | Instancia Ejecutora de PEG (Guardabosques) |",
        "| `juridica` | Unidad Jurídica | Dictamen jurídico, validación de modelos de contrato, incumplimientos |",
        "| `comite` | Secretaría Técnica del Comité | Sesiones de aprobación y seguimiento (CAS, Comité MFS, FIPASAHEM, CASPEG) |",
        "| `finanzas` | Administración y Finanzas | Revisión y pago de ministraciones y reintegros |",
        "| `vivero` | Vivero PROBOSQUE | Validación del Vale de Planta y salidas de planta (PS y RHF) |",
        "| `fiduciaria` | Fiduciaria FIPASAHEM | Emisión y envío de cheques a Delegaciones (PSAHEM) |",
        "",
        "## Carpetas por programa",
        "",
        "Cada carpeta trae dos guías: `GUIA_PRUEBA.md` (datos de captura, documentos del registro y pruebas negativas",
        "del formulario) y `FLUJO_PRUEBA.md` (el trámite completo, de la solicitud al cierre, con el usuario de cada paso",
        "y el estado esperado).",
        "",
        "| Programa | Carpeta | Guías | Formato | ¿Usa RFN? | ¿Usa polígono? |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    for clave, info in CASOS.items():
        pdir = SALIDA / clave
        docs_dir = pdir / "documentos"
        inv_dir = pdir / "archivos_invalidos"
        docs_dir.mkdir(parents=True, exist_ok=True)
        inv_dir.mkdir(parents=True, exist_ok=True)

        # Leer reglas del programa para generar TODOS sus documentos obligatorios
        reglas = json.loads((SISTEMA / "reglas" / f"{clave}.json").read_text(encoding="utf-8"))
        tp_clave = info["tipo_persona"]
        mod_clave = info["modalidad"]

        reqs_generados = []
        for r in reglas.get("requisitos", []):
            tps = r.get("tipos_persona") or []
            mods = r.get("modalidades") or []
            aplica_tp = (not tps) or (tp_clave in tps) or (clave == "PEG" and "guardabosque" in tps)
            aplica_mod = (not mods) or (mod_clave in mods)
            if not (aplica_tp and aplica_mod):
                continue
            if r.get("requiere_documento") is False:
                continue
            rc = r["clave"]
            if rc == "PEG-REQ-17":
                fname = "PEG-REQ-17_foto_guardabosque_160x200.jpg"
                (docs_dir / fname).write_bytes(jpg_160x200())
            elif rc == "MFS-REQ-17":
                fname = "MFS-REQ-17_poligono_estudio_shapefile.zip"
                cx, cy = centro_municipio(info["municipio"])
                escribir_shapefile_zip(docs_dir / fname, cuadro_lonlat(cx, cy, info["superficie_ha"]))
            else:
                fname = f"{rc}_{clave}.pdf"
                (docs_dir / fname).write_bytes(pdf_simple(
                    f"{clave} — {rc}",
                    [
                        f"Programa: {info['nombre']}",
                        f"Predio / Nucleo: {info['predio']} ({info['municipio']})",
                        f"Requisito: {r['texto'][:95]}",
                        f"Fundamento: {r.get('numeral', 'ROP 2026')}",
                        "Documento digitalizado de prueba para validacion en ventanilla.",
                    ],
                ))
            reqs_generados.append((rc, fname, not (r.get("opcional") or r.get("condicion"))))

        # Documentos de etapas posteriores (M3, M4, M5)
        for fname, desc in info["docs_etapas_posteriores"]:
            (docs_dir / fname).write_bytes(pdf_simple(
                desc,
                [
                    f"Programa: {clave} — {info['nombre']}",
                    f"Predio / Nucleo: {info['predio']} ({info['municipio']})",
                    "Archivo de prueba para recorrido completo del tramite.",
                ],
            ))

        # Archivo inválido para probar restricción de extensiones
        (inv_dir / "archivo_extension_no_permitida.txt").write_text(
            f"Este archivo .txt debe ser rechazado por el sistema al intentar subirlo en {clave}.\n",
            encoding="utf-8",
        )

        # Polígonos reales (si usa_poligono)
        if info["usa_poligono"]:
            pol_dir = pdir / "poligonos"
            pol_dir.mkdir(exist_ok=True)
            cx, cy = centro_municipio(info["municipio"])
            anillo_ok = cuadro_lonlat(cx, cy, info["superficie_ha"])
            anillo_cambio = cuadro_lonlat(cx, cy, info["superficie_ha"], dx_m=700, dy_m=300)
            anillo_fuera = cuadro_lonlat(centro_toluca[0], centro_toluca[1], info["superficie_ha"])
            # Autocruce (moño) para probar rechazo de geometría inválida
            anillo_invalido = [anillo_ok[0], anillo_ok[2], anillo_ok[1], anillo_ok[3], anillo_ok[0]]
            mun_slug = info["municipio"].lower().replace(" ", "_")
            escribir_geojson(pol_dir / f"poligono_valido_{mun_slug}.geojson", anillo_ok, info["predio"])
            escribir_kml(pol_dir / f"poligono_valido_{mun_slug}.kml", anillo_ok, info["predio"])
            escribir_shapefile_zip(pol_dir / f"poligono_valido_{mun_slug}.zip", anillo_ok)
            escribir_geojson(pol_dir / f"poligono_cambio_lugar_{mun_slug}.geojson", anillo_cambio, f"{info['predio']} (cambio)")
            escribir_geojson(pol_dir / "poligono_fuera_municipio_toluca.geojson", anillo_fuera, "Poligono fuera de municipio")
            escribir_geojson(pol_dir / "poligono_invalido_autocruce.geojson", anillo_invalido, "Poligono invalido")
            # G-10: terreno declarado y polígonos levantados por el técnico en la visita de campo (HU-1.3)
            escribir_geojson(pol_dir / f"terreno_declarado_{mun_slug}.geojson", anillo_ok,
                             f"{info['predio']} (terreno declarado)")
            escribir_geojson(pol_dir / f"poligono_tecnico_coincide_{mun_slug}.geojson",
                             cuadro_lonlat(cx, cy, info["superficie_ha"] * 0.96, dx_m=2, dy_m=1),
                             f"{info['predio']} (levantado en campo, coincide)")
            escribir_geojson(pol_dir / f"poligono_tecnico_con_diferencias_{mun_slug}.geojson",
                             cuadro_lonlat(cx, cy, info["superficie_ha"] * 0.75, dx_m=40, dy_m=-30),
                             f"{info['predio']} (levantado en campo, con diferencias)")
            (docs_dir / f"minuta_visita_tecnica_{clave}.pdf").write_bytes(pdf_simple(
                f"Minuta de la visita tecnica de campo — {clave}",
                [
                    f"Programa: {clave} — {info['nombre']}",
                    f"Predio / Nucleo: {info['predio']} ({info['municipio']})",
                    f"Tecnico: {info['tecnico_sugerido'][:90]}",
                    "Resultado: poligono levantado en campo con GPS; ver archivo GeoJSON adjunto.",
                    "Archivo de prueba para la visita tecnica de campo (HU-1.3).",
                ],
            ))

        # JSON de captura
        (pdir / "datos_captura.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")

        # Guía de prueba por programa
        guia = [
            f"# Guía de prueba completa — {clave} ({info['nombre']})",
            "",
            f"- **Formato oficial:** {info['formato']}",
            f"- **Ventanilla (Delegación):** usuario `{info['usuario_ventanilla']}` / contraseña `Probosque2026`",
            f"- **Instancia Ejecutora (Dirección):** usuario `{info['usuario_direccion']}`",
            f"- **Municipio del predio:** {info['municipio']}",
            f"- **¿Aplica RFN / Prestador externo?:** {'Sí' if info['usa_rfn'] else 'No'}",
            f"- **¿Usa polígono?:** {'Sí' if info['usa_poligono'] else 'No'}",
            f"- **Técnico sugerido:** {info['tecnico_sugerido']}",
            "",
            "## 1. Datos de captura (Ventanilla: `/recepcion/registrar/`)",
            "",
            "```json",
            json.dumps({
                "tipo_persona": info["tipo_persona"],
                "modalidad": info["modalidad"],
                "municipio": info["municipio"],
                "predio": info["predio"],
                "localidad": info["localidad"],
                "superficie_solicitada_ha": info["superficie_ha"],
                "solicitante": info["solicitante"],
                "campos_programa": info["campos_programa"],
            }, indent=2, ensure_ascii=False),
            "```",
            "",
            "## 2. Documentos de registro (`documentos/`)",
            "",
            "| Clave | Archivo generado | En registro |",
            "| --- | --- | --- |",
        ]
        for rc, fname, oblig in reqs_generados:
            guia.append(f"| `{rc}` | `documentos/{fname}` | {'**Obligatorio**' if oblig else 'Condicional / Opcional'} |")
        guia += [
            "",
            "## 3. Pruebas negativas recomendadas",
            "",
            "1. Marcar algún documento obligatorio como **«Faltante»** al registrar → el sistema registra la solicitud con folio y estado «Solicitud recibida» **sin emitir acuse de recepción**, genera el **Aviso de documentación faltante** (plazo de 5 días hábiles, topado al cierre de Convocatoria) y lo envía por correo electrónico; al completar el requisito dentro del plazo en la pestaña «Requisitos», emite automáticamente el acuse de recepción (decisión R-1 del 5-dic-2026).",
            "2. Intentar subir `archivos_invalidos/archivo_extension_no_permitida.txt` → debe rechazar la extensión.",
            "3. Cambiar la fecha de nacimiento, sexo o último dígito verificador de la CURP → debe marcar inconsistencia.",
        ]
        if info["usa_poligono"]:
            guia += [
                "4. En **Ubicación**, cargar `poligonos/poligono_fuera_municipio_toluca.geojson` → el mapa marca el municipio y rechaza el polígono por estar fuera.",
                "5. Cargar `poligonos/poligono_invalido_autocruce.geojson` → rechaza geometría inválida.",
                f"6. Cargar `poligonos/poligono_valido_{info['municipio'].lower().replace(' ', '_')}.geojson` (o `.kml` / `.zip`) y elegir técnico del selector → registra correctamente.",
            ]
        if clave == "PEG":
            guia += [
                "4. Intentar omitir el **Tesorero(a)** del Comisariado o su CURP → el sistema debe bloquear el registro.",
                "5. Intentar subir un PDF o un JPG distinto a **160×200 px** en `PEG-REQ-17` (fotografía) → solo admite `.jpg` válido de 160×200 px.",
            ]
        guia += [
            "",
            "## 4. Firma electrónica (e.firma X.509) e impresión de acuse",
            "",
            "- En la sección **7. Firma electrónica (e.firma)** del registro (como `del_amecameca`) puede adjuntar `../firma_electronica/certificado_prueba_probosque.cer`, `../firma_electronica/llave_privada_prueba_probosque.key` y contraseña **`Probosque2026`** (emitido por la AC de prueba montada en desarrollo desde `datos_prueba_programas/firma_electronica/ac_prueba/`, con el RFC/CURP de `del_amecameca`). La llave privada y la contraseña solo se usan en memoria y nunca se almacenan.",
            "- Pruebas negativas de e.firma (`V-01` y `V-02`):",
            "  1. Introducir una contraseña errónea → el sistema rechaza la firma.",
            "  2. Adjuntar `../firma_electronica/certificado_autofirmado_invalido.cer` + `llave_privada_autofirmado_invalido.key` → el sistema rechaza el certificado por ser autofirmado (no emitido por una AC de confianza).",
            "  3. Adjuntar el par del beneficiario (`certificado_beneficiario_CC.cer`) al registrar el acuse como servidor público → el sistema rechaza por no coincidir el RFC/CURP con el servidor público emisor.",
            "- Si no adjunta e.firma al registrar, el acuse se respalda con el **Sello de integridad del sistema PROBOSQUE (HMAC-SHA256)** (indicando explícitamente que no constituye e.firma).",
            "- Al terminar el registro, pulse **«Mandar a imprimir acuse»** y **«Verificar firma electrónica»** (muestra la AC emisora y el uso de llave).",
            "- En **Firma del contrato** (HU-3.3), la persona titular escribe su propia contraseña en ventanilla (`V-03`); para el caso CC puede usar `../firma_electronica/certificado_beneficiario_CC.cer` + `llave_privada_beneficiario_CC.key` (contraseña **`Probosque2026`**).",
            "",
        ]
        (pdir / "GUIA_PRUEBA.md").write_text("\n".join(guia), encoding="utf-8")
        (pdir / "FLUJO_PRUEBA.md").write_text(
            guia_flujo(clave, info, info["municipio"].lower().replace(" ", "_")), encoding="utf-8")

        resumen_readme.append(
            f"| **{clave}** ({info['nombre']}) | [`{clave}/`]({clave}/) | [Registro]({clave}/GUIA_PRUEBA.md) · "
            f"[Flujo completo]({clave}/FLUJO_PRUEBA.md) | {info['formato']} | "
            f"{'Sí' if info['usa_rfn'] else 'No'} | {'Sí' if info['usa_poligono'] else 'No'} |"
        )

    resumen_readme += [
        "",
        "## Autoridad Certificadora (AC) y pares e.firma X.509 de prueba (RSA-2048 local)",
        "",
        "- **AC de confianza de prueba (solo certificado público, montada únicamente en desarrollo/pruebas en `ac_prueba/`, W-03):** [`firma_electronica/ac_prueba/ac_prueba_probosque.cer`](firma_electronica/ac_prueba/ac_prueba_probosque.cer) (`AC DE PRUEBA PROBOSQUE EDOMEX`)",
        "- **Par servidor público (`del_amecameca`, para acuses de recepción):** [`firma_electronica/certificado_prueba_probosque.cer`](firma_electronica/certificado_prueba_probosque.cer) + [`firma_electronica/llave_privada_prueba_probosque.key`](firma_electronica/llave_privada_prueba_probosque.key) (serie `00001000000700002026`, `LAURA MENDOZA RUIZ`, RFC `MERL820418AB1`)",
        "- **Par beneficiario (caso CC, para firma de contrato HU-3.3):** [`firma_electronica/certificado_beneficiario_CC.cer`](firma_electronica/certificado_beneficiario_CC.cer) + [`firma_electronica/llave_privada_beneficiario_CC.key`](firma_electronica/llave_privada_beneficiario_CC.key) (serie `00001000000700002027`, `CARLOS ALBERTO MENDOZA SOTO`, RFC `MESC8406204A1`)",
        "- **Prueba negativa (autofirmado, rechazado por `V-01`):** `firma_electronica/certificado_autofirmado_invalido.cer` + `llave_privada_autofirmado_invalido.key`",
        "- **Contraseña de prueba de todos los `.key`:** **`Probosque2026`** *(uso exclusivamente local de pruebas; nunca usar en producción)*",
        "",
        "Para regenerar toda esta carpeta y la AC de prueba en cualquier momento (dentro de un entorno con `cryptography`, por ejemplo el contenedor Docker): `python herramientas/generar_datos_prueba_programas.py`.",
        "",
    ]
    (SALIDA / "README.md").write_text("\n".join(resumen_readme), encoding="utf-8")
    print(f"Carpeta generada correctamente en: {SALIDA}")


if __name__ == "__main__":
    generar()
