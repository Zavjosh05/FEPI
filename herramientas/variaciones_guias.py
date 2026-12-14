"""Catálogo de archivos y descripciones paso a paso para las variaciones de cada programa (datos_prueba_programas/).

Complementa ``herramientas/generar_datos_prueba_programas.py`` sin cambiar las rutas ni los campos del caso base que
usan ``herramientas/revisar_formulario_registro.py`` y los recorridos ``sistema/pruebas/e2e/test_guia_*.py``.

Para cada programa (CC, MFS, PS, RHF, PSA, PEG y CC_PERSONA_MORAL) aporta:
1. Carpeta ``variaciones/`` con todos los requisitos documentales de las Reglas de Operación que no aparecen en el
   caso base (otros tipos de persona, modalidades/conceptos, representante legal, refrendo/ratificación, FSC,
   fondos concurrentes, OSC, dependencia pública, PTRFI, vale de planta), más polígonos y documentos de apoyo.
2. Sección «Cómo llenar los datos en las diferentes variaciones de <CLAVE>» en cada ``GUIA_DE_LLENADO_<CLAVE>.pdf``
   con tablas campo por campo (CURP válidas, RFC, domicilios, superficies en rango, archivos y efectos en etapas
   posteriores).
"""
import html as _html
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SISTEMA = RAIZ / "sistema"

_ALFABETO_CURP = "0123456789ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"


def curp_con_dv(base17: str) -> str:
    """Completa una CURP de 17 caracteres con su dígito verificador RENAPO oficial (módulo 10)."""
    base = base17.strip().upper()[:17]
    suma = sum(_ALFABETO_CURP.index(c) * (18 - i) for i, c in enumerate(base))
    dv = (10 - (suma % 10)) % 10
    return f"{base}{dv}"


# Sufijos legibles para los archivos PDF de requisitos adicionales en variaciones/
NOMBRES_REQ_VARIACION = {
    # CC
    "CC-REQ-09": "carpeta_basica_nucleo_agrario",
    "CC-REQ-15": "acta_eleccion_comisariado",
    "CC-REQ-16": "acta_asamblea_consentimiento",
    "CC-REQ-17": "poder_representante_legal",
    "CC-REQ-18": "acta_constitutiva_persona_moral",
    "CC-REQ-19": "registro_plantacion_comercial",
    "CC-REQ-22": "convenio_administracion_osc",
    "CC-REQ-27": "nombramiento_dependencia_publica",
    # MFS
    "MFS-REQ-09": "carta_poder_alterna",
    "MFS-REQ-18": "escritura_propiedad_fisica_juridica",
    "MFS-REQ-19": "poder_representante_legal",
    "MFS-REQ-20": "oficio_autorizacion_pmf_fisica_juridica",
    "MFS-REQ-21": "oficio_autorizacion_pmf_nucleo_agrario",
    "MFS-REQ-22": "autorizacion_centro_almacenamiento_semarnat",
    "MFS-REQ-23": "carta_abastecimiento_materia_prima",
    "MFS-REQ-24": "croquis_utm_industria",
    "MFS-REQ-25": "certificado_manejo_forestal_fsc",
    "MFS-REQ-26": "certificado_cadena_custodia_fsc",
    "MFS-REQ-27": "certificado_internacional_fsc_ecosistemicos",
    "MFS-REQ-28": "escritura_propiedad_fsc",
    "MFS-REQ-29": "carta_compromiso_prestador_rfn",
    "MFS-REQ-30": "contrato_servicios_tecnicos_rfn",
    # PS
    "PS-REQ-09": "carpeta_basica_nucleo_agrario",
    "PS-REQ-14": "documentacion_mantenimiento_navidenas",
    "PS-REQ-15": "acta_eleccion_comisariado",
    "PS-REQ-16": "acta_asamblea_consentimiento",
    "PS-REQ-17": "poder_representante_legal",
    "PS-REQ-18": "acta_constitutiva_persona_moral",
    # RHF
    "RHF-REQ-04": "carta_poder_alterna",
    "RHF-REQ-10": "escritura_propiedad_fisica_juridica",
    "RHF-REQ-11": "contrato_usufructo_arrendamiento",
    "RHF-REQ-12": "constancia_posesion",
    "RHF-REQ-13": "constancia_superficie_predio",
    "RHF-REQ-19": "poder_representante_legal",
    "RHF-REQ-20": "representacion_conjunto_predial",
    "RHF-REQ-21": "acta_constitutiva_persona_moral",
    "RHF-REQ-22": "ptrfi_modalidad_uno",
    "RHF-REQ-31": "constancia_bosques_agua_o_mod1",
    "RHF-REQ-32": "carta_compromiso_vale_planta",
    # PSA
    "PSA-REQ-04": "carta_poder_alterna",
    "PSA-REQ-10": "escritura_propiedad_fisica_juridica",
    "PSA-REQ-11": "contrato_usufructo_arrendamiento",
    "PSA-REQ-15": "poder_representante_legal",
    "PSA-REQ-16": "acta_constitutiva_persona_moral",
    "PSA-REQ-17": "certificado_manejo_forestal_fsc",
    "PSA-REQ-18": "convenio_administracion_osc",
    "PSA-REQ-19": "convenio_fondos_concurrentes_conafor",
    "PSA-REQ-20": "nombramiento_dependencia_publica",
    # PEG
    "PEG-REQ-18": "escrito_ratificacion_guardabosque",
}


def _requisitos_generados_y_sin_archivo(prog):
    fd = json.loads((SISTEMA / "datos" / "formatos_documentos.json").read_text(encoding="utf-8"))
    excl = set((fd.get("requisitos_sin_archivo_registro") or {}).get(prog, []))
    for g in fd.get("documentos_generados_sistema", []):
        excl.update((g.get("requisitos") or {}).get(prog, []))
    return excl


def archivos_variaciones(clave, info, reglas, reqs_en_base, *, pdf_simple, pdf_requisito, jpg_160x200, centro_municipio, cuadro_lonlat):
    """Devuelve ``(contenidos_dict, descripciones_lista)`` para la carpeta ``variaciones/`` del caso ``clave``.

    - ``contenidos_dict``: ``{nombre_archivo: bytes_o_tupla_geo}`` compatible con ``_escribir()``.
    - ``descripciones_lista``: ``[(nombre_archivo, descripcion_humana), ...]`` para el índice del PDF.
    """
    prog = info.get("programa", clave)
    excl = _requisitos_generados_y_sin_archivo(prog)
    contenidos = {}
    descripciones = []

    def agregar(nombre, contenido, desc):
        if nombre in contenidos:
            return
        contenidos[nombre] = contenido
        descripciones.append((nombre, desc))

    # 1. Todos los requisitos documentales de las Reglas que NO están en 01_registro/ del caso base
    for q in reglas.get("requisitos", []):
        rc = q["clave"]
        if not q.get("requiere_documento", True) or rc in reqs_en_base or rc in excl:
            continue
        suf = NOMBRES_REQ_VARIACION.get(rc, "requisito_variacion")
        nombre = f"{rc}_{suf}.pdf"
        resumen = (q.get("texto") or "").strip()
        desc = f"{rc} · {resumen[:105]}{'…' if len(resumen) > 105 else ''}"
        agregar(nombre, pdf_requisito(rc), desc)

    # 2. Polígonos y documentos complementarios específicos para las variaciones del programa
    mun = info["municipio"].lower().replace(" ", "_")
    cx, cy = centro_municipio(info["municipio"]) if info.get("usa_poligono") else (None, None)

    if prog == "CC":
        agregar(
            f"poligono_pago_unico_4ha_{mun}.geojson",
            ("geojson", cuadro_lonlat(cx, cy, 4.0, dx_m=80, dy_m=40), f"{info['predio']} (variante pago único 4 ha)"),
            "Polígono de 4.0 ha en Amecameca para probar el régimen de pago único (<= 5 ha, 1 exhibición).",
        )
        agregar(
            f"poligono_dos_ministraciones_12ha_{mun}.geojson",
            ("geojson", cuadro_lonlat(cx, cy, 12.0, dx_m=-90, dy_m=50), f"{info['predio']} (variante 12 ha)"),
            "Polígono de 12.0 ha en Amecameca para probar el régimen de dos ministraciones (> 5 ha).",
        )
        agregar(
            "aclaracion_observacion_CC.pdf",
            pdf_simple("Escrito de aclaracion de observacion - CC", [
                "Programa: Capturando Carbono (CC 2026)",
                "Uso: Subsanacion con aclaracion o documento corregido ante observacion de la Direccion (U11).",
                "Se aclara la congruencia entre la superficie escriturada y el plano presentado.",
            ]),
            "Escrito de aclaración o soporte corregido para responder observaciones de la Dirección (U11).",
        )

    elif prog == "MFS":
        agregar(
            f"poligono_etf_rango_7_95_30ha_{mun}.zip",
            ("shp", cuadro_lonlat(cx, cy, 30.0, dx_m=120, dy_m=-60), None),
            "Shapefile (.zip) de 30.0 ha en Amecameca para ETF 5 y ETF 6 (rango > 7 a 95 ha).",
        )
        agregar(
            f"poligono_etf_mayor_250_280ha_{mun}.zip",
            ("shp", cuadro_lonlat(cx, cy, 280.0, dx_m=-150, dy_m=100), None),
            "Shapefile (.zip) de 280.0 ha en Amecameca para ETF 1 y ETF 2 (predios > 250 ha).",
        )
        agregar(
            f"poligono_etf_no_maderable_15ha_{mun}.zip",
            ("shp", cuadro_lonlat(cx, cy, 15.0, dx_m=60, dy_m=90), None),
            "Shapefile (.zip) de 15.0 ha en Amecameca para ETF 7 (No maderables), ETF 8 (DTU), ETF 9 (UMA) o ETF 10 (IP).",
        )
        agregar(
            "aclaracion_observacion_MFS.pdf",
            pdf_simple("Escrito de aclaracion de observacion - MFS", [
                "Programa: Manejo Forestal Sustentable (MFS 2026)",
                "Uso: Subsanacion ante observacion de la Direccion en validacion (U11).",
            ]),
            "Escrito de aclaración o documento corregido para observaciones de la Dirección (U11).",
        )

    elif prog == "PS":
        agregar(
            f"poligono_mantenimiento_0_8ha_{mun}.geojson",
            ("geojson", cuadro_lonlat(cx, cy, 0.8, dx_m=70, dy_m=40), "Predio Mantenimiento 0.8 ha"),
            "Polígono de 0.8 ha en Tlalmanalco (válido en Concepto II y Concepto III: mínimo 0.5 ha; rechazado en Concepto I).",
        )
        agregar(
            f"poligono_plantacion_25ha_{mun}.geojson",
            ("geojson", cuadro_lonlat(cx, cy, 25.0, dx_m=-110, dy_m=-70), "Predio Plantación Comercial 25 ha"),
            "Polígono de 25.0 ha en Tlalmanalco para variación de núcleo agrario o persona moral.",
        )
        agregar(
            "aclaracion_acta_verificacion_PS.pdf",
            pdf_simple("Aclaracion de acta de verificacion en campo - PS", [
                "Programa: Plantaciones Sustentables (PS 2026)",
                "Uso: Aclaracion documentada de observacion en acta antes de solicitar la ministracion 2 (U04 / U43).",
            ]),
            "Documento de aclaración de observación en acta de verificación antes de la 2ª ministración (U04 / U43).",
        )
        agregar(
            "aclaracion_observacion_PS.pdf",
            pdf_simple("Escrito de aclaracion de observacion - PS", [
                "Programa: Plantaciones Sustentables (PS 2026)",
                "Uso: Subsanacion ante observacion de la Direccion en validacion (U11).",
            ]),
            "Escrito de aclaración para observaciones de la Dirección en validación (U11).",
        )

    elif prog == "RHF":
        # RHF-REQ-31 y RHF-REQ-32 pueden ser útiles en Bosques de agua / Vale de planta aunque el caso base los excluya
        for rc_extra in ("RHF-REQ-31", "RHF-REQ-32"):
            suf = NOMBRES_REQ_VARIACION[rc_extra]
            agregar(
                f"{rc_extra}_{suf}.pdf",
                pdf_requisito(rc_extra),
                f"{rc_extra} · Documento opcional para variante Bosques de agua / Modalidad uno / Vale de Planta.",
            )
        agregar(
            f"poligono_bosques_agua_15ha_{mun}.geojson",
            ("geojson", cuadro_lonlat(cx, cy, 15.0, dx_m=95, dy_m=-50), "Predio Bosques de Agua 15 ha"),
            "Polígono de 15.0 ha en Amecameca para la modalidad Bosques de agua.",
        )
        agregar(
            f"poligono_preservacion_3ha_{mun}.geojson",
            ("geojson", cuadro_lonlat(cx, cy, 3.0, dx_m=-80, dy_m=70), "Predio Preservación Reforestación 3 ha"),
            "Polígono de 3.0 ha en Amecameca para la modalidad Preservación de reforestaciones establecidas.",
        )
        agregar(
            "aclaracion_observacion_RHF.pdf",
            pdf_simple("Escrito de aclaracion de observacion - RHF", [
                "Programa: Restauracion Hidrologico-Forestal (RHF 2026)",
                "Uso: Subsanacion ante observacion de la Direccion en validacion (U11).",
            ]),
            "Escrito de aclaración para observaciones de la Dirección en validación (U11).",
        )

    elif prog == "PSA":
        agregar(
            f"poligono_cuenca_alta_fsc_420ha_{mun}.geojson",
            ("geojson", cuadro_lonlat(cx, cy, 420.0, dx_m=150, dy_m=120), "Bosque Certificado FSC 420 ha"),
            "Polígono de 420.0 ha en Valle de Bravo: válido SOLO en Cuenca Alta con Certificado FSC (máx. 450 ha; sin FSC el tope es 400 ha).",
        )
        agregar(
            f"poligono_cuenca_media_baja_120ha_{mun}.geojson",
            ("geojson", cuadro_lonlat(cx, cy, 120.0, dx_m=-130, dy_m=-90), "Predio Cuenca Media 120 ha"),
            "Polígono de 120.0 ha en Valle de Bravo para modalidad Cuenca Media y Baja (máximo 300 ha).",
        )
        agregar(
            "comprobante_cuenta_bancaria_PSA.pdf",
            pdf_simple("Identificacion y acuse para cobro de cheque - PSAHEM", [
                "Programa: PSAHEM 2026",
                "Nota: PSAHEM paga mediante cheque de la Fiduciaria (FIPASAHEM), sin comprobante bancario CLABE.",
                "Documento de soporte para pruebas de entrega de cheques en Delegacion Valle de Bravo.",
            ]),
            "Soporte de entrega/identificación para pruebas del tramo de cheques en FIPASAHEM (U45).",
        )
        agregar(
            "aclaracion_observacion_PSA.pdf",
            pdf_simple("Escrito de aclaracion de observacion - PSAHEM", [
                "Programa: PSAHEM 2026",
                "Uso: Subsanacion ante observacion de la Direccion en validacion (U11).",
            ]),
            "Escrito de aclaración para observaciones de la Dirección en validación (U11).",
        )

    elif prog == "PEG":
        agregar(
            "identificacion_cobeneficiaria_PEG.pdf",
            pdf_simple("Identificacion de persona cobeneficiaria - PEG (8.1.6 h)", [
                "Programa: Programa Estatal de Guardabosques (PEG 2026)",
                "Cobeneficiaria de prueba: Juana Morales Tapia",
                "Uso: Variante de registro con persona cobeneficiaria activada (casilla 8.1.6 h).",
            ]),
            "Identificación de soporte para la variante con persona cobeneficiaria (8.1.6 h).",
        )
        agregar(
            "acuerdo_caspeg_reingreso_PEG.pdf",
            pdf_simple("Acuerdo del CASPEG para reingreso en el mismo ejercicio - PEG", [
                "Programa: Programa Estatal de Guardabosques (PEG 2026)",
                "Numero de acuerdo: CASPEG/EXT/2026/04",
                "Uso: Variante de reingreso o sustitucion de Guardabosque del nucleo agrario (A10).",
            ]),
            "Acuerdo del CASPEG de prueba para registrar reingreso o sustitución en el mismo ejercicio (A10).",
        )
        agregar(
            "foto_guardabosque_variante_160x200.jpg",
            jpg_160x200(),
            "Fotografía JPG válida de 160 × 200 px para registrar un segundo Guardabosque distinto sin duplicar CURP (P-113).",
        )
        agregar(
            "reporte_mensual_julio_PEG.pdf",
            pdf_simple("Reporte mensual de actividades - Julio 2026 (PEG)", [
                "Programa: Programa Estatal de Guardabosques (PEG 2026)",
                "Periodo: Julio 2026 · Recorridos de vigilancia, prevencion de incendios y limpieza de brechas.",
                "Uso: Entrega mensual adicional en modo piloto o calendario anual (U05 / U12 / U46).",
            ]),
            "Reporte mensual de julio 2026 para probar entregas de varios meses en el portal o ventanilla.",
        )
        agregar(
            "reporte_mensual_agosto_PEG.pdf",
            pdf_simple("Reporte mensual de actividades - Agosto 2026 (PEG)", [
                "Programa: Programa Estatal de Guardabosques (PEG 2026)",
                "Periodo: Agosto 2026 · Vigilancia de afluentes y monitoreo de sanidad forestal.",
                "Uso: Entrega mensual adicional para evaluar varios periodos y segunda ministracion.",
            ]),
            "Reporte mensual de agosto 2026 para pruebas de calendario anual y evaluación en `dir_dpf`.",
        )
        agregar(
            "aclaracion_observacion_PEG.pdf",
            pdf_simple("Escrito de aclaracion de observacion - PEG", [
                "Programa: Programa Estatal de Guardabosques (PEG 2026)",
                "Uso: Subsanacion ante observacion de la Direccion de Proteccion Forestal (U11).",
            ]),
            "Escrito de aclaración para observaciones de `dir_dpf` en validación (U11).",
        )

    return contenidos, descripciones


def _variaciones_cc():
    return [
        {
            "id": "V1",
            "titulo": "Persona jurídico colectiva (moral) con representante legal",
            "cuando": "Empresa, sociedad civil o cooperativa dueña del predio que tramita por medio de representante legal (también tiene carpeta dedicada en `datos_prueba_programas/CC_PERSONA_MORAL/`).",
            "campos": [
                ("Tipo de persona", "Persona jurídico colectiva", "Oculta la CURP de la sociedad y exige RFC de 12 caracteres."),
                ("Se solicita por medio de representante legal", "Marcar", "Abre el bloque de representante legal y los requisitos CC-REQ-17 y CC-REQ-18."),
                ("Razón social / RFC", "Reforestadora Sierra Nevada, S.A. de C.V. · `RSN150310AB1`", "En nombre de solicitante va la razón social."),
                ("Representante legal y CURP", "Lucía Ramírez Gómez · `" + curp_con_dv("RAGL780915MMCMMC0") + "`", "Botón «Llenar con la CURP» precarga fecha, sexo y entidad en el FO-PB-502."),
                ("Domicilio (C.P. / colonia)", "C.P. `56900` · Amecameca Centro", "Se captura con los datos de la representante legal."),
            ],
            "archivos": [
                "Conserva los obligatorios de `01_registro/` (`CC-REQ-06`, `CC-REQ-08`, `CC-REQ-10`, `CC-REQ-13`, `CC-REQ-21`) usando INE y CURP de la representante.",
                "Agrega `variaciones/CC-REQ-18_acta_constitutiva_persona_moral.pdf` (casilla 7) y `variaciones/CC-REQ-17_poder_representante_legal.pdf` (casilla 8).",
            ],
            "etapas": "En firma de contrato firma la representante legal. Como la sociedad no tiene CURP propia, el sistema no crea cuenta de portal: el aviso de término y el Informe Final FO-PB-509-A se capturan como entregas recibidas en ventanilla (`del_amecameca`).",
        },
        {
            "id": "V2",
            "titulo": "Núcleo agrario (ejido o comunidad)",
            "cuando": "Ejido o comunidad representado por su Órgano del Comisariado (Presidencia, Secretaría y Tesorería).",
            "campos": [
                ("Tipo de persona", "Núcleo agrario (ejido o comunidad)", "Oculta CURP individual y muestra «Nombre del ejido o comunidad *» y el bloque del Comisariado."),
                ("Nombre del ejido o comunidad / Calidad jurídica", "Ejido San Pedro Nexapa · Ejido", "Predio sugerido: `Paraje Ejidal Nexapa` (Amecameca, 12.0 ha)."),
                ("Comisariado (Pres. / Sec. / Tes.)", f"Pres.: Raúl López Cruz (`{curp_con_dv('LOCR760512HMCPCR0')}`); Sec.: Elena Díaz Flores (`{curp_con_dv('DIFE810903MMCZFL0')}`); Tes.: Mario Ruiz Pérez (`{curp_con_dv('RUPM790218HMCRPR0')}`)", "Las tres personas con CURP válida son obligatorias."),
                ("Segunda persona beneficiaria", "Cargo: Secretaría · Elena Díaz Flores", "En núcleos agrarios es un integrante del Comisariado."),
                ("FO-PB-502", "Datos de quien preside el Comisariado · C.P. `56900` · Amecameca Centro", "Mismos datos generales y Aviso de Privacidad marcado."),
            ],
            "archivos": [
                "Sustituye `CC-REQ-10` por `variaciones/CC-REQ-09_carpeta_basica_nucleo_agrario.pdf` (casilla 4).",
                "Sube `variaciones/CC-REQ-15_acta_eleccion_comisariado.pdf` (casilla 6) y `variaciones/CC-REQ-16_acta_asamblea_consentimiento.pdf` (casilla 5).",
                "Conserva `01_registro/01_casilla_1_CC-REQ-06.pdf`, `03_casilla_2_CC-REQ-08.pdf`, `05_CC-REQ-13.pdf` y `06_CC-REQ-21.pdf`.",
            ],
            "etapas": "En dictamen jurídico se revisa la Carpeta Básica / PHINA y las actas de asamblea. En el oficio bancario se entrega cuenta mancomunada del núcleo agrario.",
        },
        {
            "id": "V3",
            "titulo": "Institución educativa u OSC sin fines de lucro (U08)",
            "cuando": "Universidad, escuela o asociación civil sin fines de lucro que administra el terreno directamente o mediante convenio con los titulares.",
            "campos": [
                ("Tipo de persona", "Institución educativa, sociedad o asociación no gubernamental sin fines de lucro", "Mantiene reglas de persona jurídico colectiva y activa el requisito adicional `CC-REQ-22`."),
                ("Se solicita por medio de representante legal", "Marcar", "Activa datos de representante legal y `CC-REQ-17`."),
                ("Nombre / RFC", "Fundación Bosques del Popocatépetl, A.C. · `FBP180420XY3`", "Predio sugerido: `Reserva Educativa El Cedral` (Amecameca, 8.0 ha)."),
                ("Representante legal y CURP", f"Sofía Hernández Vega · `{curp_con_dv('HEVS830714MMCNVG0')}`", "FO-PB-502 con sus datos y C.P. `56900` · Sector Sacromonte."),
            ],
            "archivos": [
                "Sube los de persona moral (`variaciones/CC-REQ-18_acta_constitutiva_persona_moral.pdf`, `variaciones/CC-REQ-17_poder_representante_legal.pdf`).",
                "Agrega obligatoriamente `variaciones/CC-REQ-22_convenio_administracion_osc.pdf` (convenio de administración del terreno).",
            ],
            "etapas": "Dictamen jurídico verifica acta constitutiva, poder y convenio de administración. Sin CURP institucional, la comprobación se registra en ventanilla.",
        },
        {
            "id": "V4",
            "titulo": "Dependencia de la Administración Pública (U08)",
            "cuando": "Dependencia federal, estatal o municipal propietaria del predio (apoyo condicionado a suficiencia presupuestal; si no alcanza, pasa a lista de espera).",
            "campos": [
                ("Tipo de persona", "Dependencia de la Administración Pública", "Oculta acta constitutiva y exige documento de nombramiento/facultades (`CC-REQ-27`)."),
                ("Nombre / RFC", "Ayuntamiento de Amecameca (Dirección de Ecología) · `MAM850101AB9`", "Predio sugerido: `Parque Forestal Municipal Amecameca` (Amecameca, 10.0 ha)."),
                ("Persona titular / representante", f"Ing. Fernando Cruz Mejía · `{curp_con_dv('CUMF771125HMCRMJ0')}`", "FO-PB-502 con datos de la persona servidora pública facultada, C.P. `56900`."),
            ],
            "archivos": [
                "Sube `variaciones/CC-REQ-27_nombramiento_dependencia_publica.pdf` junto con propiedad (`01_registro/04_casilla_4_CC-REQ-10.pdf`), identificación, CURP, plano y propuesta.",
            ],
            "etapas": "En sesión del Comité, si el presupuesto se agota, las dependencias públicas pasan a lista de espera con prioridad condicionada a suficiencia presupuestal (ROP CC).",
        },
        {
            "id": "V5",
            "titulo": "Modalidad Plantación comercial (maderable o navideña) y Pago único (≤ 5 ha)",
            "cuando": "Predio con plantación forestal comercial ya registrada, o variación de superficie ≤ 5 ha para probar el pago en 1 sola ministración (100 %).",
            "campos": [
                ("Modalidad", "Plantación forestal comercial maderable (o navideña)", "Activa el requisito obligatorio `CC-REQ-19` (registro de plantación)."),
                ("Superficie solicitada (ha)", "`4.0` (pago único ≤ 5 ha) o `12.0` (dos ministraciones > 5 ha)", "Hasta 5 ha se paga 100 % en una sola exhibición; arriba de 5 ha se divide 70 % / 30 %."),
                ("Polígono opcional / visita", "`variaciones/poligono_pago_unico_4ha_amecameca.geojson` (o `12ha`)", "En `/campo/` levanta el polígono de 4 ha para que el dictamen técnico fije ≤ 5 ha."),
            ],
            "archivos": [
                "Agrega `variaciones/CC-REQ-19_registro_plantacion_comercial.pdf` (además de los de `01_registro/`).",
                "Usa `variaciones/poligono_pago_unico_4ha_amecameca.geojson` (≤ 5 ha) o `variaciones/poligono_dos_ministraciones_12ha_amecameca.geojson` (> 5 ha).",
            ],
            "etapas": "Con superficie aprobada ≤ 5 ha, al firmar el contrato el módulo de Pagos genera **1 sola ministración (100 %)** en lugar de dos (70 % y 30 %).",
        },
        {
            "id": "V6",
            "titulo": "Refrendo (folio interno del ejercicio anterior o folio externo «Por verificar»)",
            "cuando": "Persona beneficiaria del ejercicio anterior que solicita continuidad, aprovechando documentación legal vigente (≤ 3 años) que obra en PROBOSQUE.",
            "campos": [
                ("Es refrendo", "Marcar", "Abre el campo «Folio de la solicitud del ejercicio anterior *» (oculto cuando no es refrendo) y habilita «Obra en PROBOSQUE» en documentos legales."),
                ("Folio anterior", "Elegir folio de la búsqueda de antecedentes (U50) o capturar un folio externo (p. ej. `CC-2025-AME-0099`, U51)", "Un folio externo queda marcado «Por verificar» sin beneficios automáticos de refrendo hasta que la Dirección lo coteje."),
                ("Documentos en archivo PROBOSQUE", "Marcar «Obra en PROBOSQUE» en `CC-REQ-06`/`CC-REQ-10` y poner fecha vigente (p. ej. `2025-02-15`)", "Si la fecha tiene más de 3 años, el sistema exige entregar documento actualizado."),
            ],
            "archivos": [
                "Solo necesitas subir los documentos vigentes nuevos (`CC-REQ-08`, `CC-REQ-13`, `CC-REQ-21`) y puedes usar «Obra en PROBOSQUE» en los que las ROP eximen en refrendo.",
            ],
            "etapas": "Si usaste folio externo «Por verificar», la bandeja y el encabezado muestran la alerta y la Dirección (`dir_drff`) debe registrar el cotejo del antecedente antes de validar (U51.b).",
        },
    ]


def _variaciones_mfs():
    return [
        {
            "id": "V1",
            "titulo": "Persona física en ETF 5 (mayor a 7 ha y hasta 95 ha) con prestador RFN",
            "cuando": "Propietario individual que solicita Programa de Manejo Forestal Maderable en el rango de 7 a 95 ha.",
            "campos": [
                ("Tipo de persona", "Persona física", "Oculta bloque de Comisariado y pide CURP personal y escritura de propiedad (`MFS-REQ-18`)."),
                ("Modalidad", "ETF 5. Programa de Manejo Forestal Maderable (mayores a 7 ha y hasta 95 ha)", "Superficie válida: `30.0` ha (predio sugerido: `Bosque El Mirador`, Amecameca)."),
                ("Solicitante / CURP / RFC", f"Arturo Jiménez Salazar · `{curp_con_dv('JISA800410HMCMZL0')}` · `JISA8004107R2`", "FO-PB-502 con sus datos, C.P. `56900` · Amecameca Centro."),
                ("Prestador de servicios forestales (RFN)", "Seleccionar `Ing. Raúl Antonio Ortega Villalobos [RFN-L3-PF-V2-0145-2021]`", "Obligatorio en conceptos ETF 1 a ETF 10; rellena sus datos RFN."),
            ],
            "archivos": [
                "Sustituye los de núcleo agrario por `variaciones/MFS-REQ-18_escritura_propiedad_fisica_juridica.pdf`.",
                "En `MFS-REQ-17` sube `variaciones/poligono_etf_rango_7_95_30ha_amecameca.zip` (30 ha).",
                "Opcionales de ETF: `01_registro/08_MFS-REQ-29_opcional.pdf` y `01_registro/09_MFS-REQ-30_opcional.pdf`.",
            ],
            "etapas": "En firma de contrato se entregan el contrato de servicios técnicos y la carta compromiso del prestador RFN; la ejecución se revisa por entregable (Bitácora PMF), sin verificador de campo.",
        },
        {
            "id": "V2",
            "titulo": "Persona jurídica colectiva con representante legal en ETF 1 (> 250 ha)",
            "cuando": "Sociedad propietaria de terrenos forestales extensos (> 250 ha) que actúa por medio de representante legal.",
            "campos": [
                ("Tipo de persona", "Persona jurídica colectiva", "Marca también «Se solicita por medio de representante legal»."),
                ("Modalidad", "ETF 1. Programa de Manejo Forestal Maderable (mayores a 250 ha)", "Superficie válida: `280.0` ha (predio: `Unidad Forestal Monte Verde`, Amecameca)."),
                ("Razón social / RFC", "Silvicultura Sustentable del Oriente, S. de R.L. · `SSO140822MN4`", "Representante legal: Claudia Vega Ruiz (`" + curp_con_dv("VERC791205MMCVRZ0") + "`)."),
            ],
            "archivos": [
                "Sube `variaciones/MFS-REQ-18_escritura_propiedad_fisica_juridica.pdf`, `variaciones/MFS-REQ-19_poder_representante_legal.pdf` y, si aplica, `variaciones/MFS-REQ-09_carta_poder_alterna.pdf`.",
                "En `MFS-REQ-17` sube `variaciones/poligono_etf_mayor_250_280ha_amecameca.zip` (280 ha).",
            ],
            "etapas": "La sociedad no tiene cuenta del portal: la Bitácora para autorización del PMF se recibe en ventanilla (`del_amecameca`).",
        },
        {
            "id": "V3",
            "titulo": "ETF combinados, No maderables, DTU, UMA e Informe Preventivo (ETF 2, 4, 6 y 7–10)",
            "cuando": "Estudios de aprovechamiento maderable + no maderable o estudios especiales (no maderables, DTU, UMA o Informe Preventivo).",
            "campos": [
                ("Modalidad", "ETF 7 (No maderables), ETF 8 (DTU), ETF 9 (UMA) o ETF 10 (Informe Preventivo)", "Superficie sugerida: `15.0` ha (o el rango correspondiente si eliges ETF 2, 4 o 6)."),
                ("Recursos a aprovechar", "No maderables (o Maderables y no maderables en ETF 2, 4, 6)", "En todos los ETF se mantiene el prestador con RFN vigente."),
            ],
            "archivos": [
                "En `MFS-REQ-17` sube `variaciones/poligono_etf_no_maderable_15ha_amecameca.zip` (15 ha) o el `.zip` del rango de tu ETF.",
                "Resto de documentos según tu tipo de persona (núcleo agrario de `01_registro/` o física/jurídica de `variaciones/`).",
            ],
            "etapas": "La primera visita técnica se asigna o publica en cola **sin pedir motivo de cambio** (U10): el Shapefile de `MFS-REQ-17` entra como terreno declarado base.",
        },
        {
            "id": "V4",
            "titulo": "FSC 11 · Certificación de manejo forestal sustentable grupal",
            "cuando": "Predio con PMF/DTU ya autorizado que solicita certificación FSC de manejo forestal grupal.",
            "campos": [
                ("Modalidad", "FSC 11. Certificación de manejo forestal sustentable FSC de forma grupal", "Oculta los requisitos exclusivos de ETF (`MFS-REQ-17`) y exige oficio de autorización de aprovechamiento."),
                ("Prestador RFN", "No obligatorio en conceptos FSC", "Solo participa asesor externo si el solicitante lo declara."),
                ("Superficie solicitada (ha)", "`120.0` ha (predio: `Ejido Certificación Grupal Volcanes`)", "C.P. `56900` · Amecameca Centro."),
            ],
            "archivos": [
                "Si es núcleo agrario: sube `variaciones/MFS-REQ-21_oficio_autorizacion_pmf_nucleo_agrario.pdf` (y actas de `01_registro/`).",
                "Si es persona física o jurídica: sube `variaciones/MFS-REQ-20_oficio_autorizacion_pmf_fisica_juridica.pdf`.",
            ],
            "etapas": "En firma de contrato **no** se exige contrato de servicios técnicos RFN; la comprobación es la solicitud o plan de auditoría FSC.",
        },
        {
            "id": "V5",
            "titulo": "FSC 12 · Certificación de cadena de custodia (industria / centro de almacenamiento)",
            "cuando": "Aserradero, centro de almacenamiento o transformación que busca certificar su cadena de custodia FSC.",
            "campos": [
                ("Tipo de persona / Modalidad", "Persona física o jurídica colectiva · FSC 12. Certificación de cadena de custodia FSC", "Predio/centro: `Aserradero Sustentable Amecameca` (`10.0` ha o superficie del centro)."),
                ("Solicitante", f"Industrial Forestal Popo, S.A. de C.V. · `IFP160215KL8` · Rep.: Luis Ángel Mora (`{curp_con_dv('MOLA820619HMCRLG0')}`)", "Marcar representante legal."),
            ],
            "archivos": [
                "Sube `variaciones/MFS-REQ-22_autorizacion_centro_almacenamiento_semarnat.pdf`, `variaciones/MFS-REQ-23_carta_abastecimiento_materia_prima.pdf` y `variaciones/MFS-REQ-24_croquis_utm_industria.pdf`.",
                "Para física/jurídica agrega `variaciones/MFS-REQ-28_escritura_propiedad_fsc.pdf` (y `MFS-REQ-19` si hay representante).",
            ],
            "etapas": "El dictamen técnico usa el bloque de criterios FSC (cuadro B) en lugar del de ETF (cuadro A).",
        },
        {
            "id": "V6",
            "titulo": "FSC 13 y FSC 14 · Mantenimiento de certificación FSC (grupal y cadena de custodia)",
            "cuando": "Persona o núcleo que ya cuenta con certificado FSC vigente y solicita mantenimiento (recuerda que MFS **no tiene refrendo**).",
            "campos": [
                ("Modalidad", "FSC 13 (Mantenimiento grupal) o FSC 14 (Mantenimiento de cadena de custodia)", "La casilla «Es refrendo» no existe en MFS: se captura como solicitud nueva del concepto de mantenimiento."),
                ("Predio / Superficie", "`Bosque Certificado Volcanes` · `120.0` ha", "No repetir el mismo concepto ETF ya apoyado (inelegible según 8.1.1.3 c)."),
            ],
            "archivos": [
                "Para FSC 13: sube `variaciones/MFS-REQ-25_certificado_manejo_forestal_fsc.pdf`.",
                "Para FSC 14: sube `variaciones/MFS-REQ-26_certificado_cadena_custodia_fsc.pdf` (y `variaciones/MFS-REQ-28_escritura_propiedad_fsc.pdf` si es física/jurídica).",
            ],
            "etapas": "La segunda ministración se libera al revisar el informe/comprobación de auditoría de mantenimiento FSC.",
        },
        {
            "id": "V7",
            "titulo": "FSC 15 · Declaración de servicios ecosistémicos",
            "cuando": "Predio con certificado internacional FSC vigente que solicita la declaración de impactos en servicios ecosistémicos.",
            "campos": [
                ("Modalidad", "FSC 15. Declaración de servicios ecosistémicos", "Mantiene datos del titular/núcleo agrario y exige copia del certificado internacional FSC."),
                ("Predio / Superficie", "`Predio Ecosistemas FSC Amecameca` · `95.0` ha", "C.P. `56900` · Amecameca Centro."),
            ],
            "archivos": [
                "Sube `variaciones/MFS-REQ-27_certificado_internacional_fsc_ecosistemicos.pdf` (y `variaciones/MFS-REQ-28_escritura_propiedad_fsc.pdf` si es física o jurídica).",
            ],
            "etapas": "Se dictamina con los criterios de certificación FSC; MFS nunca pasa a `/verificacion/` de campo (U16) y es el único programa que admite prórroga por causa externa (adendum).",
        },
    ]


def _variaciones_ps():
    return [
        {
            "id": "V1",
            "titulo": "Núcleo agrario (ejido o comunidad)",
            "cuando": "Ejido o comunidad en Tlalmanalco que solicita Plantación Forestal Comercial (Concepto I) o Mantenimiento (Concepto II).",
            "campos": [
                ("Tipo de persona", "Núcleo agrario (ejido o comunidad)", "Oculta CURP individual y muestra bloque del Comisariado completo."),
                ("Nombre del ejido / Predio / Superficie", "Ejido San Rafael Tlalmanalco · `Paraje Ejidal La Joya` · `25.0` ha", "Municipio: Tlalmanalco · C.P. `56740` · San Rafael."),
                ("Comisariado (Pres. / Sec. / Tes.)", f"Pres.: Héctor Gómez Ríos (`{curp_con_dv('GORH750820HMCGMR0')}`); Sec.: Patricia Lara Cruz (`{curp_con_dv('LACP820311MMCLRC0')}`); Tes.: Óscar Mejía Solís (`{curp_con_dv('MESO781004HMCMJS0')}`)", "Segunda beneficiaria: cargo Secretaría (Patricia Lara Cruz)."),
            ],
            "archivos": [
                "Sustituye `PS-REQ-10` por `variaciones/PS-REQ-09_carpeta_basica_nucleo_agrario.pdf`.",
                "Sube `variaciones/PS-REQ-15_acta_eleccion_comisariado.pdf` y `variaciones/PS-REQ-16_acta_asamblea_consentimiento.pdf`.",
                "En polígono opcional/visita puedes usar `variaciones/poligono_plantacion_25ha_tlalmanalco.geojson`.",
            ],
            "etapas": "En firma y oficio bancario se entrega cuenta mancomunada del núcleo agrario.",
        },
        {
            "id": "V2",
            "titulo": "Persona jurídico colectiva con representante legal",
            "cuando": "Empresa o cooperativa forestal que establece o mantiene plantaciones comerciales en Tlalmanalco.",
            "campos": [
                ("Tipo de persona + Representante", "Persona jurídico colectiva + marcar «Se solicita por medio de representante legal»", "Activa `PS-REQ-17` y `PS-REQ-18`."),
                ("Razón social / RFC", "Plantaciones Comerciales del Izta, S.A. de C.V. · `PCI170512QW7`", "Predio: `Vivero y Plantación El Izta` · `10.0` ha."),
                ("Representante legal y CURP", f"Daniela Ortiz Morales · `{curp_con_dv('OIMD860427MMCRMR0')}`", "FO-PB-502 con sus datos · C.P. `56700` · Tlalmanalco."),
            ],
            "archivos": [
                "Agrega `variaciones/PS-REQ-17_poder_representante_legal.pdf` y `variaciones/PS-REQ-18_acta_constitutiva_persona_moral.pdf` a los obligatorios de `01_registro/`.",
            ],
            "etapas": "Firma la representante legal y, al no haber cuenta del portal para persona moral, las comprobaciones se registran como entregas en ventanilla (`del_amecameca`).",
        },
        {
            "id": "V3",
            "titulo": "Concepto II · Mantenimiento de Plantaciones Comerciales y Sistemas Agroforestales (mínimo 0.5 ha)",
            "cuando": "Mantenimiento de plantaciones ya establecidas (permite desde **0.5 ha**, a diferencia de Concepto I cuyo mínimo es 1 ha).",
            "campos": [
                ("Modalidad", "Concepto II. Mantenimiento de Plantaciones Forestales Comerciales…", "El rango cambia automáticamente a `0.5`–`150` ha."),
                ("Superficie solicitada (ha)", "`0.8` ha (predio: `Parcela Mantenimiento El Cedro`)", "Si eliges Concepto I con `0.8` ha da error; en Concepto II pasa limpio."),
                ("¿Cuenta con otro programa de apoyo?", "Prueba «Sí» → habilita «¿Dónde / qué programa?» (`CONAFOR 2024`)", "Campo dependiente (A-06): al marcar «No» se deshabilita y se limpia."),
            ],
            "archivos": [
                "Usa `variaciones/poligono_mantenimiento_0_8ha_tlalmanalco.geojson` (0.8 ha) para el polígono/visita.",
                "Conserva los documentos obligatorios de `01_registro/` según tu tipo de persona.",
            ],
            "etapas": "En Concepto II no se requiere vale de planta nuevo; la verificación revisa labores de mantenimiento y sobrevivencia.",
        },
        {
            "id": "V4",
            "titulo": "Concepto III · Mantenimiento de Plantaciones Navideñas",
            "cuando": "Productor de árboles de Navidad que solicita apoyo de mantenimiento (mínimo 0.5 ha).",
            "campos": [
                ("Modalidad", "Concepto III. Mantenimiento de Plantaciones Navideñas", "Activa el requisito específico `PS-REQ-14`."),
                ("Superficie solicitada (ha)", "`0.8` ha (predio: `Rancho Navideño San Pedro`, Tlalmanalco)", "C.P. `56700` · San Pedro."),
            ],
            "archivos": [
                "Sube `variaciones/PS-REQ-14_documentacion_mantenimiento_navidenas.pdf` junto con identificación, CURP y comprobante de `01_registro/`.",
                "Polígono: `variaciones/poligono_mantenimiento_0_8ha_tlalmanalco.geojson`.",
            ],
            "etapas": "Sigue el mismo flujo de dictamen, Comité, firma y verificación de mantenimiento.",
        },
        {
            "id": "V5",
            "titulo": "Sin polígono inicial en registro (U07/U43), sin vale de planta y aclaración antes de M2",
            "cuando": "La persona no trae archivo GeoJSON/KML al registrar en ventanilla y/o decide no pedir Vale de Planta anticipado; además, prueba el rechazo/aclaración de un compromiso en verificación (U04/U43).",
            "campos": [
                ("Polígono del predio (sección 6)", "Dejar vacío", "Desde U07, PS permite programar la visita de campo sin terreno declarado previo y levantarlo directo en `/campo/`."),
                ("Vale de planta (tras firmar contrato)", "Omitir «Emitir Vale de Planta» si no pidió planta", "El expediente continúa con apoyo monetario sin pasar por `vivero`."),
                ("Aclaración antes de M2 (U04 / U43)", "Si el verificador marca un compromiso «No cumplido», la persona/Delegación sube aclaración antes de liberar M2", "Archivo listo en `variaciones/aclaracion_acta_verificacion_PS.pdf`."),
            ],
            "archivos": [
                "No subas polígono en ventanilla; en `/campo/` el técnico importa `02_visita_tecnica/puntos_visita_tecnica_tlalmanalco.csv`.",
                "Para la aclaración de acta de verificación usa `variaciones/aclaracion_acta_verificacion_PS.pdf`.",
            ],
            "etapas": "Confirma que mientras haya un compromiso no cumplido sin aclaración documentada, el sistema bloquea la solicitud de la 2ª ministración y el PDF no respalda el pago (U04).",
        },
        {
            "id": "V6",
            "titulo": "Refrendo (folio interno o externo «Por verificar»)",
            "cuando": "Seguimiento de una plantación apoyada en el ejercicio anterior (dentro del máximo de 3 años).",
            "campos": [
                ("Es refrendo", "Marcar", "Muestra el campo «Folio de la solicitud del ejercicio anterior *» y habilita «Obra en PROBOSQUE» en documentos legales."),
                ("Folio anterior", "Seleccionar antecedente de 2025 o escribir folio externo (p. ej. `PS-2025-AME-0041`)", "El folio externo queda «Por verificar» para cotejo en `dir_drff` (U51.b)."),
            ],
            "archivos": [
                "Puedes marcar «Obra en PROBOSQUE» en `PS-REQ-06`/`PS-REQ-10` con fecha vigente (≤ 3 años) o subir copia nueva de `01_registro/`.",
            ],
            "etapas": "En validación, `dir_drff` verifica la vigencia (≤ 3 años) y, si fue folio externo, registra el resultado del cotejo antes de validar.",
        },
    ]


def _variaciones_rhf():
    return [
        {
            "id": "V1",
            "titulo": "Persona física (propietaria, poseedora o usufructuaria, con o sin representante)",
            "cuando": "Persona física que solicita restauración en Amecameca (en lugar del núcleo agrario del caso base).",
            "campos": [
                ("Tipo de persona", "Persona física", "Oculta el Comisariado y pide CURP personal; si marcas «Se solicita por medio de representante legal», activa `RHF-REQ-19` y `RHF-REQ-20`."),
                ("Solicitante / CURP / RFC", f"Javier Mendoza Morales · `{curp_con_dv('MEMJ790614HMCNDR0')}` · `MEMJ7906148K5`", "Predio: `Ladera Los Ocotes` · `6.0` ha · C.P. `56900` · Amecameca Centro."),
                ("Calidad jurídica", "Propietario (o Usufructuario / Poseedor para probar `RHF-REQ-11` / `RHF-REQ-12`)", "Segunda beneficiaria: Rosa Mendoza Morales."),
            ],
            "archivos": [
                "Sustituye los de núcleo agrario por `variaciones/RHF-REQ-10_escritura_propiedad_fisica_juridica.pdf`.",
                "Según calidad o representación agrega `variaciones/RHF-REQ-11_contrato_usufructo_arrendamiento.pdf`, `variaciones/RHF-REQ-12_constancia_posesion.pdf`, `variaciones/RHF-REQ-13_constancia_superficie_predio.pdf`, `variaciones/RHF-REQ-19_poder_representante_legal.pdf` o `variaciones/RHF-REQ-20_representacion_conjunto_predial.pdf` (opcional: `RHF-REQ-04`).",
            ],
            "etapas": "Cuenta bancaria individual en lugar de mancomunada; el titular sí recibe cuenta del portal de beneficiarias.",
        },
        {
            "id": "V2",
            "titulo": "Persona jurídica colectiva con representante legal",
            "cuando": "Asociación o sociedad civil propietaria de terrenos por restaurar.",
            "campos": [
                ("Tipo de persona + Representante", "Persona jurídica colectiva + marcar «Se solicita por medio de representante legal»", "Activa `RHF-REQ-19` y `RHF-REQ-21`."),
                ("Razón social / RFC", "Conservación Hidrológica Iztaccíhuatl, A.C. · `CHI190305RT2`", "Predio: `Barranca San Juan` · `8.0` ha · C.P. `56905` · San Juan."),
                ("Representante legal y CURP", f"Beatriz Salas Peña · `{curp_con_dv('SAPB810819MMCLPN0')}`", "FO-PB-502 con sus datos."),
            ],
            "archivos": [
                "Sube `variaciones/RHF-REQ-10_escritura_propiedad_fisica_juridica.pdf`, `variaciones/RHF-REQ-19_poder_representante_legal.pdf` y `variaciones/RHF-REQ-21_acta_constitutiva_persona_moral.pdf`.",
            ],
            "etapas": "Comprobaciones registradas en ventanilla (`del_amecameca`) al no haber CURP de persona moral para el portal.",
        },
        {
            "id": "V3",
            "titulo": "Restauración Forestal Integral, Modalidad uno (con PTRFI y sin Vale de Planta)",
            "cuando": "Obras de restauración integral bajo Modalidad uno (a diferencia de Modalidad dos del caso base, **no incluye Vale de Planta**).",
            "campos": [
                ("Modalidad", "Restauración Forestal Integral, Modalidad uno", "Activa `RHF-REQ-22` (PTRFI Modalidad uno) en lugar de `RHF-REQ-23`."),
                ("Superficie / Prestador RFN", "`8.0` ha · Prestador RFN opcional (`Ing. Mariana Leticia Peñaloza Guzmán`)", "Cada polígono debe tener al menos `0.25` ha."),
            ],
            "archivos": [
                "Sustituye `RHF-REQ-23` por `variaciones/RHF-REQ-22_ptrfi_modalidad_uno.pdf` (opcional: `variaciones/RHF-REQ-31_constancia_bosques_agua_o_mod1.pdf`).",
            ],
            "etapas": "En contrato y pagos solo corre apoyo monetario (sin vale de vivero). En verificación se revisan obras del PTRFI.",
        },
        {
            "id": "V4",
            "titulo": "Bosques de agua",
            "cuando": "Predio en zona prioritaria de recarga hídrica (Bosques de agua); no exige PTRFI de Modalidad 1/2.",
            "campos": [
                ("Modalidad", "Bosques de agua", "Oculta los requisitos de PTRFI de Modalidad 1 y 2; permite `RHF-REQ-31` y carta de vale de planta `RHF-REQ-32`."),
                ("Superficie solicitada (ha)", "`15.0` ha (predio: `Zona de Recarga Popo Norte`, Amecameca)", "Polígono: `variaciones/poligono_bosques_agua_15ha_amecameca.geojson`."),
            ],
            "archivos": [
                "Opcionales: `variaciones/RHF-REQ-31_constancia_bosques_agua_o_mod1.pdf` y `variaciones/RHF-REQ-32_carta_compromiso_vale_planta.pdf`.",
                "Polígono: `variaciones/poligono_bosques_agua_15ha_amecameca.geojson`.",
            ],
            "etapas": "Puede operar con o sin Vale de Planta (vigencia de 15 días hábiles, con reposición).",
        },
        {
            "id": "V5",
            "titulo": "Preservación de reforestaciones establecidas (nueva y refrendo simplificado)",
            "cuando": "Protección y mantenimiento de reforestaciones ya establecidas, con opción de refrendo simplificado si no cambian superficie ni PTRFI.",
            "campos": [
                ("Modalidad", "Preservación de reforestaciones establecidas", "Superficie de prueba: `3.0` ha (`Paraje Reforestación 2024`, Amecameca)."),
                ("Es refrendo (opcional)", "Marcar si proviene de 2024/2025 sin cambios de superficie ni PTRFI", "Capturar folio anterior interno o externo «Por verificar» y marcar «Obra en PROBOSQUE» en documentos legales vigentes."),
            ],
            "archivos": [
                "Polígono: `variaciones/poligono_preservacion_3ha_amecameca.geojson`.",
                "Opcional si requiere planta de reposición: `variaciones/RHF-REQ-32_carta_compromiso_vale_planta.pdf`.",
            ],
            "etapas": "En refrendo con superficie igual al PTRFI anterior procede sin cambios; si cambia la superficie el sistema advierte que no procede el refrendo simplificado.",
        },
        {
            "id": "V6",
            "titulo": "Con Vale de Planta vs sin Vale de Planta y visita sin terreno previo (U07 / U44)",
            "cuando": "Comprobar los dos saldos de apoyo (monetario + planta con salida en `vivero`) frente a apoyo solo monetario, y programar la visita sin subir polígono en ventanilla.",
            "campos": [
                ("Polígono en registro", "Dejar vacío en ventanilla (U07)", "La Delegación asigna la visita sin terreno previo y el técnico levanta el polígono directo en `/campo/`."),
                ("Con vale de planta", "Subir `variaciones/RHF-REQ-32_carta_compromiso_vale_planta.pdf` y emitir vale tras firmar contrato", "`vivero` registra la salida de planta (vigencia 15 días hábiles) y el expediente muestra ambos saldos (U44)."),
            ],
            "archivos": [
                "Con vale: `variaciones/RHF-REQ-32_carta_compromiso_vale_planta.pdf`.",
                "Sin vale: omite la emisión de vale tras la firma y continúa directo a ministraciones y cierre.",
            ],
            "etapas": "El recorrido `test_guia_rhf.py` valida ambas ramas (con vale y sin vale) con los saldos de ambos apoyos hasta el cierre.",
        },
    ]


def _variaciones_psa():
    return [
        {
            "id": "V1",
            "titulo": "Persona física (propietaria o usufructuaria, con o sin representante)",
            "cuando": "Persona física con predio forestal en Valle de Bravo (`del_valle`) de al menos 20 ha.",
            "campos": [
                ("Tipo de persona", "Persona física", "Oculta Comisariado y exige CURP personal + escritura `PSA-REQ-10`."),
                ("Solicitante / CURP / RFC", f"Alejandro Morales Tapia · `{curp_con_dv('MOTA740318HMCRTP0')}` · `MOTA7403185B2`", "Predio: `Rancho Manantiales de Avándaro` · `45.0` ha · Valle de Bravo."),
                ("Domicilio (FO-PB-502)", "C.P. `51200` · Avándaro (o Valle de Bravo)", "Si marcas representante legal, activa `PSA-REQ-15`."),
            ],
            "archivos": [
                "Sustituye los de núcleo agrario por `variaciones/PSA-REQ-10_escritura_propiedad_fisica_juridica.pdf`.",
                "Según el caso agrega `variaciones/PSA-REQ-11_contrato_usufructo_arrendamiento.pdf`, `variaciones/PSA-REQ-15_poder_representante_legal.pdf` o `variaciones/PSA-REQ-04_carta_poder_alterna.pdf`.",
            ],
            "etapas": "Sigue el flujo de `del_valle`, `tec_valle`, `ver_valle` y cheques emitidos por `fiduciaria` (FIPASAHEM).",
        },
        {
            "id": "V2",
            "titulo": "Persona jurídico colectiva con representante legal",
            "cuando": "Sociedad civil o mercantil dueña del bosque hidrológico en la región de Valle de Bravo.",
            "campos": [
                ("Tipo de persona + Representante", "Persona jurídico colectiva + marcar «Se solicita por medio de representante legal»", "Activa `PSA-REQ-15` y `PSA-REQ-16`."),
                ("Razón social / RFC", "Bosques y Cuencas de Valle de Bravo, S.A. de C.V. · `BCV160901KL3`", "Predio: `Predio Agua Clara` · `60.0` ha · C.P. `51200` · Valle de Bravo."),
                ("Representante legal y CURP", f"Mónica Estrada Luna · `{curp_con_dv('EALM820510MMCTLN0')}`", "FO-PB-502 con sus datos."),
            ],
            "archivos": [
                "Sube `variaciones/PSA-REQ-10_escritura_propiedad_fisica_juridica.pdf`, `variaciones/PSA-REQ-15_poder_representante_legal.pdf` y `variaciones/PSA-REQ-16_acta_constitutiva_persona_moral.pdf`.",
            ],
            "etapas": "Firma la representante legal; comprobación e informe final registrados en ventanilla (`del_valle`).",
        },
        {
            "id": "V3",
            "titulo": "Institución educativa u OSC sin fines de lucro (U08)",
            "cuando": "Organización ambiental o institución educativa con convenio de administración sobre el predio forestal.",
            "campos": [
                ("Tipo de persona + Representante", "Institución educativa, sociedad o asociación no gubernamental sin fines de lucro + representante legal", "Activa el requisito obligatorio `PSA-REQ-18` (convenio de administración)."),
                ("Nombre / RFC", "Asociación Pro Cuenca Amanalco-Valle, A.C. · `APC190711GH5`", "Predio: `Reserva Hídrica Otumba` · `80.0` ha · C.P. `51204` · Otumba."),
                ("Representante legal y CURP", f"Diego Herrera Campos · `{curp_con_dv('HECD801102HMCRCM0')}`", "FO-PB-502 con sus datos."),
            ],
            "archivos": [
                "Sube `variaciones/PSA-REQ-16_acta_constitutiva_persona_moral.pdf`, `variaciones/PSA-REQ-15_poder_representante_legal.pdf` y `variaciones/PSA-REQ-18_convenio_administracion_osc.pdf`.",
            ],
            "etapas": "Dictamen jurídico revisa acta constitutiva, poder y convenio de administración vigente.",
        },
        {
            "id": "V4",
            "titulo": "Dependencia de la Administración Pública (U08)",
            "cuando": "Dependencia federal, estatal o municipal propietaria del área forestal hidrológica.",
            "campos": [
                ("Tipo de persona", "Dependencia de la Administración Pública", "Exige `PSA-REQ-20` (nombramiento o facultades vigentes) en lugar de acta constitutiva."),
                ("Nombre / RFC", "Organismo de Cuenca Valle de Bravo · `OCV950101AB4`", "Predio: `Zona Protectora Presa Valle` · `100.0` ha · C.P. `51200`."),
                ("Servidor público facultado", f"Lic. Adriana Torres Reyes · `{curp_con_dv('TORA770224MMCRRY0')}`", "FO-PB-502 con sus datos."),
            ],
            "archivos": [
                "Sube `variaciones/PSA-REQ-20_nombramiento_dependencia_publica.pdf` junto con propiedad (`PSA-REQ-10`), identificación, CURP y plano.",
            ],
            "etapas": "En el Comité Técnico (FIPASAHEM), el apoyo a dependencias públicas queda condicionado a suficiencia presupuestal.",
        },
        {
            "id": "V5",
            "titulo": "Cuenca Alta con Certificado FSC (ampliación de tope de 400 ha a 450 ha)",
            "cuando": "Predio en Cuenca Alta con certificado vigente de manejo forestal sustentable FSC que rebasa las 400 ha ordinarias.",
            "campos": [
                ("Modalidad", "Cuenca Alta o área de captación hídrica (Prioridad 1)", "Sin FSC el máximo es `400` ha; con FSC sube a `450` ha."),
                ("¿Predio certificado? / Tipo de certificado", "Sí → escribir `FSC` (campo dependiente A-06)", "Al poner `FSC` se habilita el tope de 450 ha."),
                ("Superficie solicitada (ha)", "`420.0` ha (predio: `Bosque Certificado FSC Monte Alto`)", "Comprueba primero que `420` ha sin FSC da error y con `FSC` se acepta."),
            ],
            "archivos": [
                "Sube el certificado en `PSA-REQ-17` (disponible en `01_registro/` como opcional) y usa `variaciones/poligono_cuenca_alta_fsc_420ha_valle_de_bravo.geojson`.",
            ],
            "etapas": "El dictamen técnico suma puntos de priorización por certificación FSC y permite dictaminar hasta 450 ha.",
        },
        {
            "id": "V6",
            "titulo": "Cuenca Media y Baja (máximo 300 ha) y Fondos Concurrentes CONAFOR (MLPSA-FC)",
            "cuando": "Predio en zona de almacenamiento/descarga (Prioridad 2, tope 300 ha) y/o participante en fondos concurrentes CONAFOR-PROBOSQUE.",
            "campos": [
                ("Modalidad", "Cuenca Media y Baja o áreas de almacenamiento y descarga (Prioridad 2)", "Superficie válida: `120.0` ha (rango 20 a 300 ha)."),
                ("¿Participa en fondos concurrentes CONAFOR?", "Marcar «Sí» → habilita «Año de convenio» (`2024`) y «Superficie CONAFOR (ha)» (`120.0`)", "Campos dependientes (A-06)."),
            ],
            "archivos": [
                "Sube `variaciones/PSA-REQ-19_convenio_fondos_concurrentes_conafor.pdf` y usa `variaciones/poligono_cuenca_media_baja_120ha_valle_de_bravo.geojson`.",
            ],
            "etapas": "El puntaje de prioridad refleja Cuenca Media/Baja (Prioridad 2) y la concurrencia CONAFOR.",
        },
        {
            "id": "V7",
            "titulo": "Refrendo, asesor técnico RFN opcional y entrega de dos cheques (U45)",
            "cuando": "Renovación con el mismo polígono del ejercicio anterior y recorrido completo hasta el cobro de ambos cheques en Fiduciaria.",
            "campos": [
                ("Es refrendo", "Marcar y capturar folio anterior de PSA 2025 (interno o externo «Por verificar»)", "En PSAHEM el refrendo exige conservar el mismo polígono apoyado el año anterior."),
                ("Asesor técnico externo (RFN)", "Opcional: seleccionar asesor solo si participa (U25.b)", "Si no participa asesor externo, dejar sin seleccionar."),
                ("Cobro de cheques (U45)", "Comité remite instrucción → `fiduciaria` emite cheque M1 y M2 → `del_valle` registra entrega", "No pide comprobante bancario CLABE porque el pago es por cheque."),
            ],
            "archivos": [
                "Polígono del ejercicio anterior (`02_visita_tecnica/poligono_valido_valle_de_bravo.geojson`) y soporte en `variaciones/comprobante_cuenta_bancaria_PSA.pdf`.",
            ],
            "etapas": "Comprueba la revisión satelital preliminar en ejecución, el informe final con comprobación de gastos y la entrega de los dos cheques hasta el cierre.",
        },
    ]


def _variaciones_peg():
    return [
        {
            "id": "V1",
            "titulo": "Ratificación (refrendo de Guardabosque del ejercicio anterior)",
            "cuando": "El núcleo agrario ratifica al mismo Guardabosque del ejercicio inmediato anterior con órgano de representación vigente (ROP 8.1.2 k).",
            "campos": [
                ("Es refrendo", "Marcar", "Abre «Folio de la solicitud del ejercicio anterior *» y habilita el requisito `PEG-REQ-18` (escrito de ratificación)."),
                ("Folio anterior", "Elegir folio de PEG 2025 en antecedentes (U50) o capturar folio externo (p. ej. `PEG-2025-AME-0014`, U51)", "Si es folio externo queda «Por verificar» hasta cotejo de `dir_dpf`."),
                ("Vigencia del órgano de representación", "Inicio `2024-06-01` · Fin `2027-05-31`", "Debe seguir vigente; si venció, el sistema bloquea la ratificación."),
                ("PEG-REQ-02 (propiedad del núcleo)", "Opcional: marcar «Obra en PROBOSQUE» con fecha vigente (p. ej. `2025-03-10`)", "A-07: `PEG-REQ-02` es obligatoria y admite «Obra en PROBOSQUE» incluso fuera de refrendo."),
            ],
            "archivos": [
                "Sube obligatoriamente `variaciones/PEG-REQ-18_escrito_ratificacion_guardabosque.pdf`.",
                "Para registrar una solicitud nueva sin chocar con el Guardabosque del caso base, usa `variaciones/foto_guardabosque_variante_160x200.jpg` y otra CURP válida (p. ej. `" + curp_con_dv("GOMA870922HMCMRN0") + "`, Armando Gómez Nava).",
            ],
            "etapas": "Si usaste folio externo, `dir_dpf` coteja el antecedente antes de validar. `PEG-REQ-01` (Solicitud Única) siempre lo genera el sistema.",
        },
        {
            "id": "V2",
            "titulo": "Registro con persona cobeneficiaria (8.1.6 h)",
            "cuando": "El Guardabosque designa una persona cobeneficiaria para recibir el apoyo en caso de imposibilidad.",
            "campos": [
                ("Se registra persona cobeneficiaria (8.1.6 h)", "Marcar", "Habilita los campos dependientes de nombre y CURP de la cobeneficiaria (A-06 / D-148); sin marcarla permanecen ocultos/deshabilitados."),
                ("Nombre de la persona cobeneficiaria", "Juana Morales Tapia", "Dato obligatorio al activar la casilla."),
                ("CURP de la persona cobeneficiaria", f"`{curp_con_dv('MOTA880314MMCRTP0')}`", "Valida estructura y dígito verificador RENAPO sin mostrar el botón «Llenar con la CURP» del Guardabosque (A-02)."),
            ],
            "archivos": [
                "Conserva los obligatorios de `01_registro/` (con `variaciones/foto_guardabosque_variante_160x200.jpg` si es una segunda prueba) y ten a la mano `variaciones/identificacion_cobeneficiaria_PEG.pdf` como respaldo.",
            ],
            "etapas": "Los datos de la cobeneficiaria quedan reflejados en la Solicitud Única PDF generada (`PEG-REQ-01`) y en el expediente digital.",
        },
        {
            "id": "V3",
            "titulo": "Reingreso en el mismo ejercicio (acuerdo CASPEG) y límite de una plaza por núcleo (A10 / P-113)",
            "cuando": "Control de duplicados: un Guardabosque solo puede tener una solicitud activa en el ejercicio y cada núcleo agrario solo puede aprobar una plaza en sesión del CASPEG (8.1.2 k).",
            "campos": [
                ("Segunda persona distinta (mismo municipio)", f"Ejido San Pedro Atlautla · Guardabosque: Luis Alberto Pérez Cruz · CURP `{curp_con_dv('PECL890510HMCRZR0')}`", "Municipio: Atlautla · C.P. `56900` · Correo: `guardabosque.atlautla@example.com`."),
                ("Reingreso con acuerdo del CASPEG (A10)", "Capturar motivo de coincidencia, acuerdo `CASPEG/EXT/2026/04` y causa del reingreso", "Solo procede si la solicitud anterior quedó desechada, no factible, baja o recurso liberado."),
            ],
            "archivos": [
                "Usa `variaciones/foto_guardabosque_variante_160x200.jpg` en `PEG-REQ-17` y `variaciones/acuerdo_caspeg_reingreso_PEG.pdf` como soporte del reingreso.",
            ],
            "etapas": "En el listado propuesto y acta del CASPEG, el sistema impide aprobar dos Guardabosques del mismo núcleo agrario en el mismo ejercicio (A10).",
        },
        {
            "id": "V4",
            "titulo": "Reportes mensuales en modo piloto vs calendario anual regulado (D-105 / U05 / U12 / U46)",
            "cuando": "Seguimiento mensual desde el mes de firma del contrato: probar adelanto de meses en modo piloto frente a ventanas hábiles reales del calendario D-105.",
            "campos": [
                ("Entrega por portal (`/portal/entrar/`) o en ventanilla (`del_amecameca`)", "Un solo formulario por obligación mensual en el calendario del portal (U22.b)", "Acepta entregas desde el mes de firma del contrato (U12), nunca meses anteriores."),
                ("Modo piloto (demostración)", "Permite adelantar meses contratados con `02_reporte_mensual_por_el_portal/reporte_mensual_junio_PEG.pdf`, `variaciones/reporte_mensual_julio_PEG.pdf` y `variaciones/reporte_mensual_agosto_PEG.pdf`", "Los reportes devueltos sin corregir o ausentes quedan fuera del envío anticipado (U05)."),
                ("Calendario regulado (D-105)", "Plazo hasta el 5° día hábil del mes siguiente; 1 mes sin reporte → suspensión (8.1.9.1); 3 meses seguidos → propuesta de cancelación (8.1.9.2 f)", "Un reporte corregido conserva el acuse original de primera entrega (U13)."),
            ],
            "archivos": [
                "Mes 1: `02_reporte_mensual_por_el_portal/reporte_mensual_junio_PEG.pdf`.",
                "Meses adicionales: `variaciones/reporte_mensual_julio_PEG.pdf` y `variaciones/reporte_mensual_agosto_PEG.pdf`.",
            ],
            "etapas": "Tras la revisión de `del_amecameca`, `dir_dpf` evalúa el periodo y lo envía al CASPEG; `comite` registra el acuerdo de validación para habilitar la siguiente ministración.",
        },
    ]


def _resolver_rutas_variacion(texto, ruta):
    """Si una variación cita ``variaciones/<REQ>_*.pdf`` pero ese requisito ya está en ``01_registro/`` (p. ej.
    ``CC-REQ-17``/``CC-REQ-18`` en ``CC_PERSONA_MORAL``), apunta al archivo real en ``01_registro/``."""
    import re

    if not ruta:
        return texto
    por_req = {}
    for nombre, dest in ruta.items():
        m = re.search(r"([A-Z]+-REQ-\d+)", nombre)
        if m and dest.startswith("01_registro/") and "/faltante/" not in dest:
            por_req[m.group(1)] = dest

    def _reemplazar(m):
        rc = m.group(1)
        if m.group(0).split("/", 1)[1] in ruta:
            return m.group(0)
        return por_req.get(rc, m.group(0))

    return re.sub(r"variaciones/([A-Z]+-REQ-\d+)_[\w\-]+\.pdf", _reemplazar, texto)


def variaciones_de(clave, info, ruta=None):
    """Lista de variaciones documentadas para el programa ``clave`` con rutas resueltas."""
    prog = info.get("programa", clave)
    mapa = {
        "CC": _variaciones_cc,
        "MFS": _variaciones_mfs,
        "PS": _variaciones_ps,
        "RHF": _variaciones_rhf,
        "PSA": _variaciones_psa,
        "PEG": _variaciones_peg,
    }
    lista = mapa[prog]()
    if not ruta:
        return lista
    res = []
    for v in lista:
        res.append({
            **v,
            "cuando": _resolver_rutas_variacion(v["cuando"], ruta),
            "campos": [
                (c, _resolver_rutas_variacion(val, ruta), _resolver_rutas_variacion(nota, ruta))
                for c, val, nota in v["campos"]
            ],
            "archivos": [_resolver_rutas_variacion(a, ruta) for a in v["archivos"]],
            "etapas": _resolver_rutas_variacion(v["etapas"], ruta),
        })
    return res


def resumen_json(clave, info, ruta=None):
    """Resumen estructurado para guardar en ``datos_captura.json`` (solo informativo, no altera claves existentes)."""
    return [
        {
            "id": v["id"],
            "titulo": v["titulo"],
            "cuando": v["cuando"],
            "campos": [{"campo": c, "valor": val, "nota": nota} for c, val, nota in v["campos"]],
            "archivos": v["archivos"],
            "etapas": v["etapas"],
        }
        for v in variaciones_de(clave, info, ruta=ruta)
    ]


def html_variaciones(clave, info, ruta, *, en_linea, tabla):
    """Bloque HTML listo para insertar en ``GUIA_DE_LLENADO_<CLAVE>.pdf``."""
    e = _html.escape
    prog = info.get("programa", clave)
    lista = variaciones_de(clave, info, ruta=ruta)
    h = [
        f"<h2>Cómo llenar los datos en las diferentes variaciones de {e(prog)}</h2>",
        "<p>El Paso 1 de esta guía cubre el caso base del programa. Para probar otros tipos de persona, modalidades, "
        "refrendos, representante legal o condiciones especiales, sigue la variación que necesites abajo: todos los "
        "archivos adicionales están listos en la carpeta <code>variaciones/</code> y todas las CURP de ejemplo tienen "
        "dígito verificador válido.</p>",
    ]

    # Tabla resumen rápida
    indice = [[v["id"], f"<strong>{e(v['titulo'])}</strong>", en_linea(v["cuando"])] for v in lista]
    h.append(tabla(["Var.", "Variación", "Cuándo usarla"], indice, {0: "n"}, ["7%", "38%", "55%"]))

    # Detalle por variación
    for v in lista:
        h.append(f"<h3>{e(v['id'])} · {e(v['titulo'])}</h3>")
        h.append(f"<p><strong>Cuándo aplica:</strong> {en_linea(v['cuando'])}</p>")
        renglones = [[e(c), en_linea(val), en_linea(nota)] for c, val, nota in v["campos"]]
        h.append(tabla(["Campo o ajuste", "Qué capturar o elegir", "Qué revisar"], renglones, anchos=["26%", "38%", "36%"]))
        h.append("<p><strong>Archivos a subir:</strong></p><ul>"
                 + "".join(f"<li>{en_linea(a)}</li>" for a in v["archivos"]) + "</ul>")
        h.append(f"<p><strong>Qué cambia en las etapas posteriores:</strong> {en_linea(v['etapas'])}</p>")

    # Recuadro transversal con mejoras recientes del sistema (U11, U33, U50/U51, D-154/D-155)
    aclaracion_arch = f"variaciones/aclaracion_observacion_{prog}.pdf"
    h.append(
        "<div class='caja'><strong>Variantes transversales disponibles en todas las pruebas:</strong><ul>"
        "<li><strong>Registro en 5 pasos vs vista completa (U33):</strong> por omisión el registro abre por pasos; "
        "puedes alternar con «Ver todo en una página» sin perder lo capturado ni los archivos elegidos.</li>"
        f"<li><strong>Observaciones y aclaraciones de la Dirección (U11):</strong> si la Dirección marca un requisito "
        f"como faltante/observado, la Delegación puede subsanar subiendo un documento nuevo o una aclaración "
        f"(<code>{e(aclaracion_arch)}</code>) y la Dirección resuelve cada observación antes de validar.</li>"
        "<li><strong>Documentos y nombres explícitos (D-154 / D-155):</strong> el acuse de recepción está separado del "
        "PDF completo de la solicitud del programa; tras el acta del Comité se genera un acuse individual por expediente "
        "y los archivos se muestran y descargan con formato <code>NOMBREDOC-NUMSOLICITUD</code>.</li>"
        "</ul></div>"
    )
    return "\n".join(h)
