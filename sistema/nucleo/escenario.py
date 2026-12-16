"""Escenario corto para probar el Comité y lo que sigue (W-63): pocas solicitudes, una por perfil de solicitante y programa.

Sustituye a la demostración completa cuando la base se prepara con ``DEMO_ESCENARIO=por_programa`` (0 solicitudes al arrancar,
listas para cargar solo el programa elegido) o ``DEMO_ESCENARIO=corto`` (los seis programas de golpe) y se maneja con
``manage.py escenario_prueba``:

- ``preparar``: deja listos usuarios, convocatorias, antecedentes, catálogo de planta y modelos de contrato sin solicitudes
  de 2026.
- ``cargar [--programa CLAVE ...]``: registra las solicitudes de ``SOLICITUDES`` (de un programa o de varios) y las lleva
  hasta donde dice su destino. Las factibles y las rechazadas en dictamen quedan «Dictaminada», listas para el Comité.
- ``cargar_inicio [--programa CLAVE ...]`` (G-32): registra los diez casos de ``nucleo/casos_inicio/`` de cada programa,
  recién recibidos en la ventanilla, para subirlos juntos desde el principio.
- ``avanzar``: lleva las solicitudes del escenario hasta una etapa posterior (``ETAPAS``) para que acompañen a la que una
  persona tramita a mano. Las tres primeras etapas (visita, validación y dictamen) solo mueven los casos que empezaron en el
  registro. Cada paso usa el servicio del sistema con el usuario que le toca, en la fecha y hora reales: una
  solicitud no factible, desechada o en lista de espera se queda donde está.

Todas las personas, predios y documentos son ficticios.
"""
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from typing import NamedTuple

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import DatabaseError, transaction
from django.utils import timezone

from . import reloj
from .demo_calendario import carga, cuando, fecha_corte, habil, habil_antes
from .models import Ejercicio, Expediente, Municipio, Plazo, TipoUnidad, Unidad, Usuario

MARCA = "Escenario de prueba"
ANIO = 2026
LIMITE_DE_PRUEBA = date(ANIO, 12, 31)
CLAVES_PLAZO_EJERCICIO = (
    "recepcion_solicitudes",
    "evaluacion_y_dictaminacion",
    "dictaminacion_tecnica_juridica",
    "aprobacion_solicitudes",
    "fecha_limite_firma",
    "fecha_limite_reasignados",
    "representantes_vigentes_1_diciembre",
)
PROGRAMAS = ("CC", "MFS", "PS", "RHF", "PSA", "PEG")
ETAPAS_INICIALES = ("visita", "validada", "dictaminada")
ETAPAS = (*ETAPAS_INICIALES, "comite", "publicada", "notificada", "contrato", "firmada", "planta", "pagada", "cerrada")
HITOS_GRANULARES = (
    "vale_emitido",
    "m1_reportes",
    "m1_pagada_sin_acuse",
    "m1_remitida",
    "m2_reportes",
    "m2_pagada",
    "m3_reportes",
    "m3_pagada",
    "m4_reportes",
    "m4_pagada",
    "comprobacion",
    "verificada",
    "cierre_ejercicio",
    "cierre_variado",
)
ETAPAS_ACEPTADAS = (*ETAPAS, *HITOS_GRANULARES)

# Destinos de una solicitud al cargar el escenario.
FACTIBLE, TECNICO_NO, JURIDICO_NO = "factible", "tecnico_no", "juridico_no"
VALIDADA, FALTANTES, DESECHADA = "validada", "faltantes", "desechada"
DICTAMINADAS = (FACTIBLE, TECNICO_NO, JURIDICO_NO)


@dataclass
class Solicitud:
    """Una solicitud del escenario. ``perfil`` es como se conoce a quien solicita (propietaria, ejidatario…)."""

    delegacion: str                 # usuario de la ventanilla
    municipio: str
    predio: str
    perfil: str
    persona: tuple                  # (nombre, primer apellido, segundo apellido, nacimiento, sexo) de la persona física o
    modalidad: str                  # de quien representa o preside
    destino: str
    ha: object = None
    tipo: str = "fisica"
    organizacion: str = ""          # razón social o núcleo agrario
    propiedad: str = "escritura"    # documento con el que acredita la propiedad
    grupos: tuple = ("ninguno",)
    guardabosque: tuple = ()        # PEG
    levantado_por: str = "delegacion"
    motivo: str = ""
    extra: dict = field(default_factory=dict)
    # Casos que empiezan en el registro (G-32, ``nucleo/casos_inicio``): ver la descripción de cada clave allá.
    caso: int = 0
    desglose: dict = field(default_factory=dict)
    predio_extra: dict = field(default_factory=dict)
    comisariado: dict = field(default_factory=dict)
    segunda: tuple = ()
    representante_legal: object = None
    opcionales: tuple = ()
    archivo_probosque: tuple = ()
    faltante: tuple = ()
    calle: str = ""
    estado_civil: str = "casado"
    grado_estudios: str = "bachillerato"
    localidad: str = ""
    prueba: tuple = ()
    estados: dict = field(default_factory=dict)
    captura_extra: tuple = ()
    lista_espera: bool = False      # G-44: factible que el Comité deja en lista de espera (el recurso no alcanza)


S = Solicitud
SOLICITUDES = {
    "CC": [
        S("del_amecameca", "Amecameca", "Rancho Los Fresnos", "Propietaria",
          ("María Fernanda", "Rosales", "Peña", "1979-03-14", "M"), "reforestacion", FACTIBLE, 6,
          grupos=("mujeres_cuidadoras",)),
        S("del_amecameca", "Juchitepec", "Parcela Las Cruces", "Ejidatario",
          ("Tomás", "Aguilar", "Conde", "1968-11-02", "H"), "reforestacion", FACTIBLE, 4,
          propiedad="certificado_parcelario"),
        S("del_toluca", "Zinacantepec", "Paraje El Ocotal", "Núcleo agrario (ejido)",
          ("Evaristo", "Carmona", "Reyes", "1964-07-21", "H"), "plantacion_maderable", FACTIBLE, 20,
          tipo="nucleo_agrario", organizacion="Ejido San Cristóbal Tecolit", propiedad="carpeta_basica"),
        S("del_valle", "Villa de Allende", "Paraje La Barranca", "Poseedor",
          ("Román", "Garduño", "Vilchis", "1971-01-30", "H"), "reforestacion", JURIDICO_NO, 5,
          propiedad="constancia_posesion",
          motivo="La constancia de posesión está vencida: no se acredita la legal posesión del predio."),
        S("del_valle", "Amanalco", "Finca La Escondida", "Sociedad",
          ("Laura Inés", "Maya", "Osorio", "1975-06-18", "M"), "plantacion_navidena", TECNICO_NO, 8,
          tipo="juridica_colectiva", organizacion="Forestal La Escondida, S.P.R. de R.L.",
          motivo="La plantación no alcanza la densidad mínima que piden las Reglas de Operación."),
        S("del_toluca", "Ocoyoacac", "Jardín Forestal Universitario", "Institución educativa",
          ("Gerardo", "Montes", "Acosta", "1970-09-09", "H"), "reforestacion", VALIDADA, 10,
          tipo="institucion_educativa_o_osc", organizacion="Instituto de Estudios Forestales del Centro, A.C."),
        S("del_toluca", "Temoaya", "Parque Municipal Los Encinos", "Dependencia pública",
          ("Silvia", "Nolasco", "Mejía", "1981-04-25", "M"), "reforestacion", FALTANTES, 12,
          tipo="dependencia_publica", organizacion="Ayuntamiento de Temoaya"),
        S("del_amecameca", "Ozumba", "Predio Agua Escondida", "Usufructuario",
          ("Noé", "Villanueva", "Ríos", "1985-12-12", "H"), "reforestacion", DESECHADA, 3, propiedad="usufructo",
          motivo="No completó la documentación en los 5 días hábiles."),
    ],
    "MFS": [
        S("del_amecameca", "Amecameca", "Bosque El Salto", "Núcleo agrario (ejido)",
          ("Porfirio", "Ramos", "Galicia", "1962-02-08", "H"), "etf_pmf_maderable_7_95", FACTIBLE, 40,
          tipo="nucleo_agrario", organizacion="Ejido San Antonio Zoyatzingo", propiedad="carpeta_basica",
          levantado_por="prestador"),
        S("del_toluca", "Zinacantepec", "Aserradero Río Frío", "Sociedad",
          ("Mauricio", "Estrada", "León", "1973-08-27", "H"), "fsc_certificacion_cadena_custodia", FACTIBLE, 12,
          tipo="juridica_colectiva", organizacion="Maderas Río Frío, S.A. de C.V.", levantado_por="prestador"),
        S("del_valle", "Amanalco", "Predio Las Tinajas", "Propietario",
          ("Ignacio", "Tapia", "Colín", "1966-05-16", "H"), "etf_no_maderables", FACTIBLE, 20),
        S("del_valle", "Villa Victoria", "Monte San Marcos", "Núcleo agrario (comunidad)",
          ("Aurelia", "Segundo", "Marín", "1969-10-03", "M"), "etf_pmf_maderable_95_250", TECNICO_NO, 120,
          tipo="nucleo_agrario", organizacion="Comunidad San Marcos de la Loma", propiedad="carpeta_basica",
          levantado_por="prestador", motivo="El predio tiene un aprovechamiento vigente por el mismo concepto."),
        S("del_toluca", "Ocoyoacac", "Paraje El Llorón", "Poseedora",
          ("Catalina", "Rendón", "Arce", "1977-07-07", "M"), "etf_no_maderables", JURIDICO_NO, 15,
          propiedad="constancia_posesion",
          motivo="La constancia de posesión está vencida: no se acredita la legal posesión del predio."),
        S("del_amecameca", "Tlalmanalco", "Centro de acopio La Trinidad", "Sociedad",
          ("Daniel", "Cortés", "Ibarra", "1983-03-05", "H"), "fsc_mantenimiento_cadena_custodia", FALTANTES, 10,
          tipo="juridica_colectiva", organizacion="Acopio Forestal La Trinidad, S.C.", levantado_por="prestador"),
    ],
    "PS": [
        S("del_amecameca", "Tlalmanalco", "Rancho Monte Claro", "Propietaria",
          ("Beatriz", "Olvera", "Santos", "1980-01-19", "M"), "plantacion_forestal_comercial", FACTIBLE, 4),
        S("del_toluca", "Zinacantepec", "Paraje Llano Grande", "Núcleo agrario (ejido)",
          ("Melquiades", "Archundia", "Pliego", "1961-12-10", "H"), "mantenimiento_plantaciones", FACTIBLE, 10,
          tipo="nucleo_agrario", organizacion="Ejido San Pedro Tejalpa", propiedad="carpeta_basica"),
        S("del_valle", "Amanalco", "Vivero Los Abetos", "Sociedad",
          ("Verónica", "Jaimes", "Cruz", "1978-09-23", "M"), "mantenimiento_navidenas", FACTIBLE, 3,
          tipo="juridica_colectiva", organizacion="Árboles Navideños Los Abetos, S.P.R. de R.L."),
        S("del_valle", "Villa de Allende", "Parcela El Puerto", "Poseedora",
          ("Olivia", "Bernal", "Mondragón", "1974-04-04", "M"), "plantacion_forestal_comercial", JURIDICO_NO, 2,
          propiedad="constancia_posesion",
          motivo="La constancia de posesión está vencida: no se acredita la legal posesión del predio."),
        S("del_toluca", "Ocoyoacac", "Predio El Pedernal", "Usufructuario",
          ("Saúl", "Quintana", "Robles", "1982-06-30", "H"), "plantacion_forestal_comercial", TECNICO_NO, 5,
          propiedad="usufructo", motivo="El terreno no es apto para la plantación por su pendiente y suelo."),
        S("del_amecameca", "Atlautla", "Parcela La Joyita", "Ejidataria",
          ("Guadalupe", "Páez", "Amaro", "1987-11-28", "M"), "mantenimiento_plantaciones", FALTANTES, 1.5,
          propiedad="certificado_parcelario"),
    ],
    "RHF": [
        S("del_amecameca", "Ozumba", "Barranca de Nexapa", "Núcleo agrario (ejido)",
          ("Crescencio", "Toledano", "Rivera", "1965-03-26", "H"), "rfi_modalidad_dos", FACTIBLE, 8,
          tipo="nucleo_agrario", organizacion="Ejido San Mateo Tecalco", propiedad="carpeta_basica"),
        S("del_valle", "Amanalco", "Ojo de Agua del Fresno", "Propietario",
          ("Álvaro", "Mercado", "Solís", "1972-10-15", "H"), "bosques_de_agua", FACTIBLE, 2),
        S("del_toluca", "Zinacantepec", "Granja La Cascada", "Sociedad",
          ("Rebeca", "Lugo", "Fonseca", "1984-02-17", "M"), "preservacion_reforestaciones", FACTIBLE, 5,
          tipo="juridica_colectiva", organizacion="Agroservicios La Cascada, S.C. de R.L."),
        S("del_amecameca", "Atlautla", "Ladera El Capulín", "Poseedor",
          ("Hermilo", "Bautista", "Lima", "1976-08-08", "H"), "rfi_modalidad_dos", JURIDICO_NO, 3,
          propiedad="constancia_posesion",
          motivo="La constancia de posesión está vencida: no se acredita la legal posesión del predio."),
        S("del_valle", "Villa Victoria", "Parcela Los Pozos", "Ejidatario",
          ("Delfino", "Salgado", "Nava", "1963-05-05", "H"), "rfi_modalidad_uno", TECNICO_NO, 2,
          propiedad="certificado_parcelario",
          motivo="La cobertura arbórea del predio rebasa el máximo que permite la restauración."),
        S("del_toluca", "Temoaya", "Predio Las Palomas", "Usufructuaria",
          ("Elvira", "Dávila", "Ponce", "1986-01-11", "M"), "bosques_de_agua", VALIDADA, 2, propiedad="usufructo"),
    ],
    "PSA": [
        S("del_toluca", "Ocoyoacac", "Monte La Marquesita", "Núcleo agrario (ejido)",
          ("Leopoldo", "Zamora", "Peralta", "1960-06-12", "H"), "cuenca_alta", FACTIBLE, 60,
          tipo="nucleo_agrario", organizacion="Ejido San Jerónimo Acazulco", propiedad="carpeta_basica"),
        S("del_valle", "Villa Victoria", "Bosque Las Golondrinas", "Propietario",
          ("Rodrigo", "Becerril", "Ayala", "1967-09-29", "H"), "cuenca_media_baja", FACTIBLE, 25),
        S("del_valle", "Amanalco", "Reserva El Manantial", "Organización sin fines de lucro",
          ("Claudia", "Navarrete", "Luna", "1979-12-01", "M"), "cuenca_alta", FACTIBLE, 22,
          tipo="institucion_educativa_o_osc", organizacion="Bosques y Agua para Todos, A.C."),
        S("del_toluca", "Zinacantepec", "Bosque La Cumbre", "Sociedad",
          ("Enrique", "Sandoval", "Mota", "1970-04-13", "H"), "cuenca_alta", TECNICO_NO, 30,
          tipo="juridica_colectiva", organizacion="Inmobiliaria Rural La Cumbre, S.A. de C.V.",
          motivo="La cobertura arbolada del predio es menor al mínimo que piden las Reglas de Operación."),
        S("del_amecameca", "Amecameca", "Monte El Venado", "Usufructuario",
          ("Adrián", "Flores", "Contreras", "1981-07-31", "H"), "cuenca_alta", JURIDICO_NO, 24, propiedad="usufructo",
          motivo="El contrato de usufructo venció: no se acredita la legal posesión del predio."),
        S("del_toluca", "Temoaya", "Bosque Municipal de Temoaya", "Dependencia pública",
          ("Norma", "Arzate", "Villar", "1982-08-20", "M"), "cuenca_media_baja", VALIDADA, 28,
          tipo="dependencia_publica", organizacion="Dirección de Medio Ambiente de Temoaya"),
        S("del_amecameca", "Tlalmanalco", "Parcela Agua Fría", "Ejidataria",
          ("Teresa", "Amador", "Cadena", "1973-03-03", "M"), "cuenca_alta", FALTANTES, 21,
          propiedad="certificado_parcelario"),
    ],
    # Guardabosques: solicita el núcleo agrario y la persona beneficiaria es quien designa su Asamblea. La tercera es del
    # mismo núcleo que la primera: solo una de las dos puede recibir el apoyo (ROP PEG 8.1.1 y 8.1.2 k).
    "PEG": [
        S("del_amecameca", "Amecameca", "Ejido Santiago Cuauhtenco", "Guardabosque mujer indígena",
          ("Fidel", "Páez", "Rosas", "1963-02-14", "H"), "apoyo_monetario_guardabosque", FACTIBLE,
          tipo="nucleo_agrario", organizacion="Ejido Santiago Cuauhtenco", propiedad="carpeta_basica",
          guardabosque=("Josefina", "Valencia", "Soto", "1990-09-12", "M"), extra={"peg_criterio_indigena": True}),
        S("del_valle", "Amanalco", "Ejido San Miguel Tenextepec", "Guardabosque joven",
          ("Susana", "Guadarrama", "Marín", "1971-05-22", "M"), "apoyo_monetario_guardabosque", FACTIBLE,
          tipo="nucleo_agrario", organizacion="Ejido San Miguel Tenextepec", propiedad="carpeta_basica",
          guardabosque=("Iván", "Colín", "Vera", "2001-04-18", "H")),
        S("del_amecameca", "Amecameca", "Ejido Santiago Cuauhtenco", "Segunda persona del mismo núcleo",
          ("Fidel", "Páez", "Rosas", "1963-02-14", "H"), "apoyo_monetario_guardabosque", FACTIBLE,
          tipo="nucleo_agrario", organizacion="Ejido Santiago Cuauhtenco", propiedad="carpeta_basica",
          guardabosque=("Rubén", "Aguilar", "Medina", "1979-11-04", "H")),
        S("del_toluca", "Temoaya", "Comunidad San Pedro Arriba", "Guardabosque comunero",
          ("Genaro", "Hermenegildo", "Cruz", "1966-10-10", "H"), "apoyo_monetario_guardabosque", JURIDICO_NO,
          tipo="nucleo_agrario", organizacion="Comunidad San Pedro Arriba", propiedad="carpeta_basica",
          guardabosque=("Lucio", "Bermúdez", "Arriaga", "1975-12-07", "H"),
          motivo="El nombramiento del Comisariado venció y el núcleo tiene un conflicto de representación."),
        S("del_toluca", "Zinacantepec", "Ejido San Juan de las Huertas", "Guardabosque ejidatario",
          ("Alma", "Vilchis", "Torres", "1974-01-08", "M"), "apoyo_monetario_guardabosque", VALIDADA,
          tipo="nucleo_agrario", organizacion="Ejido San Juan de las Huertas", propiedad="carpeta_basica",
          guardabosque=("Mario", "Estévez", "Gómora", "1988-06-25", "H")),
    ],
}
del S


# ----------------------------------------------------------------------------- consultas
def _normalizar_programas(programas):
    if programas is None:
        return list(PROGRAMAS)
    if isinstance(programas, str):
        programas = [programas]
    elegidos = []
    for clave in programas:
        c = str(clave).strip().upper()
        if c not in PROGRAMAS:
            raise ValidationError(f"Programa no reconocido: {clave}. Son {', '.join(PROGRAMAS)}.")
        if c not in elegidos:
            elegidos.append(c)
    if not elegidos:
        raise ValidationError(f"Indique al menos un programa ({', '.join(PROGRAMAS)}).")
    return elegidos


def expedientes(programa=None):
    qs = Expediente.objects.filter(observaciones__startswith=MARCA, ejercicio__anio=ANIO)
    if isinstance(programa, str):
        qs = qs.filter(ejercicio__programa__clave=programa)
    elif programa is not None:
        qs = qs.filter(ejercicio__programa__clave__in=list(programa))
    return qs.select_related("ejercicio__programa", "estado", "solicitante", "predio", "delegacion", "modalidad",
                             "tipo_persona").order_by("ejercicio__programa__clave", "folio")


def cargado(programa=None):
    return expedientes(programa).exists()


def perfil(expediente):
    return expediente.observaciones.removeprefix(f"{MARCA}. Perfil: ").rstrip(".")


def resumen(programa=None):
    """[(folio, programa, persona, perfil, estado)] de las solicitudes del escenario."""
    return [(e.folio, e.programa.clave, e.beneficiaria.nombre, perfil(e), e.estado.nombre) for e in expedientes(programa)]


def _usuarios():
    return {u.username: u for u in Usuario.objects.select_related("unidad")}


def _direccion(u, clave):
    return u["dir_dpf"] if clave == "PEG" else u["dir_drff"]


def _ejercicio(clave):
    return Ejercicio.objects.filter(programa__clave=clave, anio=ANIO, reglas_cargadas__isnull=False).first()


# ----------------------------------------------------------------------------- datos de la solicitud
def curp_ficticia(nombre, ap1, ap2, nacimiento, sexo):
    """CURP con las iniciales, la fecha y el dígito verificador que corresponden (persona inventada)."""
    from .casos_inicio import curp_ficticia as calcular

    return calcular(nombre, ap1, ap2, nacimiento, sexo)


def _correo(nombre, apellido):
    limpio = f"{nombre.split()[0]}.{apellido}".lower().translate(str.maketrans("áéíóúüñ", "aeiouun"))
    return f"{limpio}@example.com"


def _comisariado(s, n):
    """Presidencia (la persona de la solicitud), secretaría y tesorería del Comisariado."""
    otras = {"secretario": ("Amalia", "Nieto", "Franco", f"19{60 + n % 30}-05-11", "M"),
             "tesorero": ("Rogelio", "Campos", "Duarte", f"19{61 + n % 30}-08-19", "H")}
    datos = {}
    for cargo, p in {"presidente": s.persona, **otras, **s.comisariado}.items():
        datos.update({f"{cargo}_nombre": p[0], f"{cargo}_primer_apellido": p[1], f"{cargo}_segundo_apellido": p[2],
                      f"{cargo}_curp": curp_ficticia(*p)})
    return datos


# Campo del desglose de superficie que corresponde a cada modalidad en la Solicitud Única.
DESGLOSE = {"reforestacion": "sup_reforestacion_ha", "plantacion_maderable": "sup_pfc_maderable_ha",
            "plantacion_navidena": "sup_pfc_navidena_ha", "plantacion_forestal_comercial": "ps_maderable_ha",
            "mantenimiento_plantaciones": "ps_mant_2024_ha", "rfi_modalidad_uno": "rhf_mod_uno_ha",
            "rfi_modalidad_dos": "rhf_mod_dos_ha", "bosques_de_agua": "rhf_bosques_agua_ha",
            "preservacion_reforestaciones": "rhf_preservacion_2024_ha"}


def _codigo_postal(municipio):
    """(código postal, colonia) del municipio según el catálogo del formulario."""
    from recepcion.formularios_dinamicos import _asentamientos_edomex

    for cp, dato in _asentamientos_edomex().items():
        if dato["municipio"] == municipio and dato["colonias"]:
            return cp, dato["colonias"][0]
    return "50000", "Centro"


def _datos_del_programa(clave, s):
    """(datos del predio, datos propios del programa) que pide la Solicitud Única."""
    from .models import Tecnico, TipoTecnico

    predio = {"pmf_vigente": "no", "predio_certificado": "no"}
    extra = dict(s.extra)
    if s.desglose:
        extra.update({campo: str(ha) for campo, ha in s.desglose.items()})
    elif s.modalidad in DESGLOSE:
        extra[DESGLOSE[s.modalidad]] = str(s.ha)
    if clave == "CC":
        extra["anio_establecimiento"] = "2019"
    elif clave == "PS":
        predio["otro_programa_apoyo"] = "no"
        if s.modalidad == "mantenimiento_navidenas":
            extra["ps_navidenas_anio"] = "2021"
    elif clave == "PSA":
        extra = {"psa_fondos_concurrentes": "no", "asesoria_tecnica": "probosque", **extra}   # un caso puede cambiarlos
    elif clave == "PEG":
        predio = {"vigencia_representacion_inicio": f"{ANIO - 2}-06-01", "vigencia_representacion_fin": f"{ANIO + 1}-05-31"}
        extra["peg_criterio_sin_otro_apoyo"] = True
    elif clave == "MFS":
        predio = {}
        if s.modalidad.startswith("etf_"):
            tecnico = Tecnico.objects.filter(activo=True, vigente=True, tipo=TipoTecnico.PRESTADOR,
                                             programas__clave="MFS").first()
            extra.update(psf_nombre=tecnico.nombre, psf_rfn=tecnico.rfn, psf_rfn_libro=tecnico.rfn_libro,
                         psf_rfn_tipo=tecnico.rfn_tipo, psf_rfn_volumen=tecnico.rfn_volumen, psf_rfn_numero=tecnico.rfn_numero,
                         psf_rfn_anio=str(tecnico.rfn_anio or ""), psf_domicilio="Toluca, Estado de México",
                         psf_telefono="7225550114", psf_correo="prestador@example.com")
            if s.modalidad == "etf_no_maderables":
                extra["recursos_aprovechar"] = "No maderables"
    predio.update(s.predio_extra)
    return predio, extra


def _datos_solicitud(clave, s, n):
    """Lo que la ventanilla captura en la Solicitud Única y en el FO-PB-502."""
    from recepcion import formularios_dinamicos as fd

    cfg = fd.config_programa(clave)
    quien = s.guardabosque or s.persona
    nombre, ap1, ap2, nacimiento, sexo = quien
    curp = curp_ficticia(*quien)
    cp, colonia = _codigo_postal(s.municipio)
    domicilio = {"dom_calle": s.calle or "Calle Morelos", "dom_num_ext": str(10 + n), "dom_entre_calle": "Hidalgo",
                 "dom_y_calle": "Juárez", "dom_referencia": "Frente a la plaza principal", "dom_colonia": colonia, "dom_cp": cp,
                 "dom_localidad": s.municipio, "dom_municipio": s.municipio, "dom_entidad": "Estado de México"}
    f502 = {"fecha_nacimiento": nacimiento, "sexo": sexo, "entidad_nacimiento": "MC", "correo": _correo(nombre, ap1),
            **domicilio}
    if clave != "PEG":
        f502.update({"nombres": nombre, "primer_apellido": ap1, "segundo_apellido": ap2, "estado_civil": s.estado_civil,
                     "grado_estudios": s.grado_estudios, "nacionalidad": "Mexicana", "tipo_identificacion": "INE",
                     "folio_identificacion": f"IDMEX{curp[4:10]}{n:02d}", "telefono_celular": f"55{curp[4:10]}{n:02d}",
                     "aviso_privacidad_aceptado": True})
    nucleo = s.tipo == "nucleo_agrario"
    calidad = {"nucleo_agrario": "nucleo_agrario", "fisica": "propietario"}.get(s.tipo, "sociedad")
    otro = ""
    if s.tipo == "fisica" and s.propiedad == "constancia_posesion":
        calidad = "poseedor"
    elif s.tipo == "fisica" and s.propiedad in ("usufructo", "certificado_parcelario"):
        calidad, otro = "otro", "Usufructuario(a)" if s.propiedad == "usufructo" else "Ejidatario(a)"
    predio, programa = _datos_del_programa(clave, s)
    datos = {"formato": cfg.get("formato", ""), "predio_extra": predio, "programa_extra": programa, "fo_pb_502": f502, "grupos_prioritarios": list(s.grupos),
             "grupo_prioritario": s.grupos[0], "calidad_juridica": "" if clave == "PEG" else calidad,
             "calidad_juridica_otro": otro, "declaratoria_aceptada": True,
             "comisariado": _comisariado(s, n) if nucleo else {}}
    if cfg.get("requiere_segunda_beneficiaria"):
        segunda = s.segunda or (("Amalia", "Nieto", "Franco") if nucleo else ("Julio", ap1, ap2))
        cargo = (segunda[3] if len(segunda) > 3 else "secretario") if nucleo else ""
        datos["segunda_beneficiaria"] = {"nombre": segunda[0], "primer_apellido": segunda[1],
                                         "segundo_apellido": segunda[2], "curp": "", "cargo_comisariado": cargo}
    if s.tipo != "fisica" and clave != "PEG":
        datos["representante_curp"] = curp
    return datos


def _registrar(u, ejercicio, s, n):
    from recepcion import servicios

    clave = ejercicio.programa.clave
    nombre, ap1, ap2, *_ = s.persona
    fisica, completo = s.tipo == "fisica", f"{nombre} {ap1} {ap2}"
    curp = curp_ficticia(*s.persona)
    datos = servicios.DatosSolicitud(
        ejercicio=ejercicio, municipio=Municipio.objects.get(nombre=s.municipio), nombre_predio=s.predio,
        localidad=s.localidad or s.municipio, tipo_persona=ejercicio.tipos_persona.get(clave=s.tipo),
        modalidad=ejercicio.modalidades.get(clave=s.modalidad),
        solicitante_nombre=completo if fisica else s.organizacion,
        solicitante_tipo=s.tipo if s.tipo in ("fisica", "juridica_colectiva", "nucleo_agrario") else "juridica_colectiva",
        superficie_solicitada_ha=Decimal(str(s.ha)) if s.ha is not None else None,
        curp=curp if fisica else "", rfc=f"{curp[:10]}A{n % 10}1" if fisica else "",
        telefono=f"72255{n:05d}", correo=_correo(nombre, ap1),
        representante="" if fisica else completo,
        con_representante_legal=(not fisica and clave != "PEG") if s.representante_legal is None else s.representante_legal,
        datos_solicitud=_datos_solicitud(clave, s, n), validar_formato_estricto=True,   # completa, como en la ventanilla
        observaciones=f"{MARCA}. Perfil: {_perfil_de(s)}.",
        coincidencia_motivo="Otra persona designada por la misma Asamblea." if s.guardabosque else "",
        **({"beneficiaria_nombre": " ".join(s.guardabosque[:3]), "beneficiaria_curp": curp_ficticia(*s.guardabosque),
            "beneficiaria_telefono": f"55130{n:05d}"} if s.guardabosque else {}),
    )
    return servicios.registrar_solicitud(u[s.delegacion], datos)


def _documentos_de_propiedad(usuario, exp, s):
    """Adjunta el documento con el que esta persona acredita el predio (su requisito es condicional)."""
    from dictamen.comun import datos_dictamen
    from recepcion import servicios
    from recepcion.models import EstadoRevision

    from .demo import archivo_requisito

    cfg = datos_dictamen()["propiedad"]["programas"].get(exp.programa.clave) or {}
    claves = [c for c, tipo in (cfg.get("tipo_por_requisito") or {}).items() if tipo == s.propiedad]
    for r in exp.revisiones.filter(requisito__clave__in=claves).exclude(estado=EstadoRevision.ENTREGADO):
        servicios.revisar_requisito(usuario, r, EstadoRevision.ENTREGADO, archivo=archivo_requisito(r))


def _propiedad(exp, s):
    from dictamen.demo import propiedad_en_regla

    hoy = timezone.localdate()
    cambios = {"tipo_documento": s.propiedad}
    if s.propiedad in ("constancia_posesion", "usufructo"):
        cambios.update(fecha_documento=hoy - timedelta(days=700), vigente_hasta=hoy + timedelta(days=900),
                       numero_documento=f"Documento {200 + exp.pk}/2024")
    if s.destino == JURIDICO_NO:
        if s.propiedad == "carpeta_basica":
            cambios["sin_conflicto"] = False
        else:
            cambios["vigente_hasta"] = hoy - timedelta(days=45)
    return propiedad_en_regla(exp, **cambios)


# ----------------------------------------------------------------------------- cargar
def _paso(fecha, hora=10, minuto=0):
    return reloj.en(cuando(fecha, hora, minuto), tic=2)


def _hasta_direccion(u, exp, s, registro, i):
    from recepcion import servicios

    from .demo import completar_requisitos, cuadro_en_municipio, visita_y_poligono

    deleg = u[s.delegacion]
    with _paso(registro, 11):
        completar_requisitos(deleg, exp, con_visita=False)
        _documentos_de_propiedad(deleg, exp, s)
    if exp.programa.usa_poligono:
        with _paso(habil(registro, 1), 12):
            ultimo = None
            for d in ((0, 0), (1500, 900), (-1500, -900), (1500, -1500), (-1800, 1500), (2600, 0), (0, 2600),
                      (-2600, 0), (0, -2600), (3200, 2400), (-3200, -2400), (3200, -2400), (-3200, 2400)):
                try:
                    with transaction.atomic():
                        visita_y_poligono(deleg, exp, cuadro_en_municipio(exp.predio.municipio, float(s.ha), d),
                                          levantado_por=s.levantado_por, quien="Brigada de la Delegación")
                    break
                except ValidationError as e:
                    ultimo = e
            else:
                raise ValidationError(f"{exp.folio}: ningún polígono de prueba cupo en {s.municipio} ({ultimo}).")
    with _paso(habil(registro, 2), 10):
        servicios.enviar_a_direccion(deleg, exp)


def _cargar_una(u, ejercicio, s, i, n):
    from dictamen import juridico, tecnico
    from dictamen.demo import verificacion_revisada
    from recepcion import servicios

    clave = ejercicio.programa.clave
    direccion = _direccion(u, clave)
    if s.destino in DICTAMINADAS:       # en el calendario de la Convocatoria: recepción en febrero y marzo
        registro = habil("2026-03-24" if clave == "PEG" else "2026-02-16", i)
    else:                               # en trámite: registradas hace pocos días para que sus plazos corran
        registro = habil_antes(fecha_corte(), 12 if s.destino == DESECHADA else 7)
    with _paso(registro, 9, 5 * (i + 1)):
        exp = _registrar(u, ejercicio, s, n)
    if s.destino == DESECHADA:
        with _paso(habil(registro, 6), 13):
            exp.cambiar_estado("desechada", u[s.delegacion], motivo=s.motivo)
        return exp
    _hasta_direccion(u, exp, s, registro, i)
    if s.destino == FALTANTES:
        revision = next(r for r in exp.revisiones.select_related("requisito")
                        if r.requisito.requiere_documento and r.estado == "entregado" and r.documento_id)
        with _paso(habil(registro, 4), 11):
            servicios.validar_expediente(
                direccion, exp, [revision.pk], "Falta un documento legible.",
                observaciones_requisitos={revision.pk: "El archivo no se lee completo: entregar otra copia."})
        with _paso(habil(registro, 5), 12):
            servicios.registrar_notificacion(u[s.delegacion], servicios.aviso_vigente(exp))
        return exp
    with _paso(habil(registro, 5), 11):
        servicios.validar_expediente(direccion, exp)
    exp.refresh_from_db()
    if s.destino == VALIDADA:
        return exp
    with _paso(habil("2026-04-13", i), 10):
        no = s.destino == TECNICO_NO
        tecnico.dictaminar(direccion, exp, "no_factible" if no else "factible",
                           s.motivo if no else "Cumple los criterios técnicos de elegibilidad de las reglas.",
                           verificacion_revisada(exp, priorizacion=True))
    exp.refresh_from_db()
    with _paso(habil("2026-04-20", i), 12):
        no = s.destino == JURIDICO_NO
        juridico.dictaminar(u["juridica"], exp, "no_procedente" if no else "procedente",
                            s.motivo if no else "Documentación legal completa y vigente.", propiedad=_propiedad(exp, s))
    exp.refresh_from_db()
    return exp


def _modelos_de_contrato(u):
    from contrato import contratos
    from contrato.models import ModeloContrato, TipoModelo

    for clave in PROGRAMAS:
        ejercicio = _ejercicio(clave)
        if ModeloContrato.objects.filter(ejercicio=ejercicio).exists():
            continue
        texto = contratos.PLANTILLAS_BASE[TipoModelo.CONTRATO_ADHESION].replace(contratos.MARCA_BORRADOR, "").strip()
        with _paso("2026-06-01", 10):
            m = contratos.registrar_modelo(_direccion(u, clave), ejercicio, TipoModelo.CONTRATO_ADHESION,
                                           f"Contrato de Adhesión {clave} {ANIO} (modelo de demostración)", texto)
        with _paso("2026-06-02", 11):
            contratos.validar_version(u["juridica"], m.vigente, "Cláusulas revisadas (demostración).")


def limite_de_prueba():
    """Fecha límite de prueba siempre vigente: al menos el 31-dic del ejercicio y 90 días adelante de hoy."""
    return max(LIMITE_DE_PRUEBA, timezone.localdate() + timedelta(days=90))


@transaction.atomic
def abrir_plazos():
    """Mantiene vigentes en la base de prueba todas las fechas límite del ejercicio (``Ejercicio.fecha_fin``,
    ``Convocatoria.cierre_recepcion`` de demostración y los ``Plazo`` con fecha límite del ejercicio), para que ninguna
    etapa nazca vencida al probar en diciembre o en el año siguiente. Solo cambia la base de prueba: ``reglas/*.json``
    conserva las fechas oficiales, que se vuelven a cargar en cada arranque y aquí se ajustan de nuevo. Devuelve los
    elementos movidos."""
    from django.db.models import Q
    from convocatorias.models import Convocatoria, EstadoConvocatoria

    limite = limite_de_prueba()
    movidos = []
    for ej in Ejercicio.objects.filter(anio=ANIO, fecha_fin__lt=limite).select_related("programa"):
        movidos.append(f"{ej.programa.clave}: vigencia del ejercicio, del {ej.fecha_fin:%d/%m/%Y} al {limite:%d/%m/%Y}")
        ej.fecha_fin = limite
        ej.save(update_fields=["fecha_fin"])
    for conv in (Convocatoria.objects
                 .filter(ejercicio__anio=ANIO, fechas_demostracion=True,
                         cierre_recepcion__isnull=False, cierre_recepcion__lt=limite)
                 .exclude(estado=EstadoConvocatoria.ARCHIVADA)
                 .select_related("programa", "ejercicio")):
        if conv.recepcion_permanente:
            continue
        movidos.append(
            f"{conv.programa.clave}: cierre de recepción de la convocatoria, del "
            f"{conv.cierre_recepcion:%d/%m/%Y} al {limite:%d/%m/%Y}"
        )
        conv.cierre_recepcion = limite
        conv.save(update_fields=["cierre_recepcion"])
    filtro_plazos = Q(clave__startswith="fecha_limite_conclusion_actividades") | Q(clave__in=CLAVES_PLAZO_EJERCICIO)
    for p in (Plazo.objects.filter(ejercicio__anio=ANIO, fecha_fin__lt=limite)
              .filter(filtro_plazos)
              .select_related("ejercicio__programa")):
        etiqueta = "conclusión de actividades" if p.clave.startswith("fecha_limite_conclusion_actividades") else p.clave
        movidos.append(f"{p.ejercicio.programa.clave}: {etiqueta}, del {p.fecha_fin:%d/%m/%Y} al {limite:%d/%m/%Y}")
        datos = dict(p.datos or {})
        datos.setdefault("fecha_oficial", p.fecha_fin.isoformat())
        p.datos = datos
        p.fecha_fin = limite
        p.save(update_fields=["fecha_fin", "datos"])
    return movidos


def preparar():
    """Deja listos usuarios, convocatorias, antecedentes, catálogo de planta y modelos de contrato sin solicitudes de 2026."""
    from contrato import planta
    from convocatorias.demo import cargar_convocatorias_demo
    from recepcion.demo_antecedentes import cargar_antecedentes_demo

    from .demo import crear_usuarios

    crear_usuarios()
    with carga():
        cargar_convocatorias_demo()
        cargar_antecedentes_demo()
        with _paso("2026-06-01", 9):
            planta.cargar_catalogo()
        u = _usuarios()
        _modelos_de_contrato(u)
    abrir_plazos()


@transaction.atomic
def cargar(programas=None):
    """Registra las solicitudes del escenario para ``programas`` (por omisión, los seis). Devuelve cuántas se crearon."""
    elegidos = _normalizar_programas(programas)
    por_cargar = [c for c in elegidos if not cargado(c)]
    if not por_cargar:
        abrir_plazos()   # al arrancar, cargar_reglas acaba de poner las fechas oficiales
        return 0
    ajenas = Expediente.objects.filter(
        ejercicio__anio=ANIO, ejercicio__programa__clave__in=por_cargar,
    ).exclude(observaciones__startswith=MARCA)
    if ajenas.exists() or (not cargado() and Expediente.objects.filter(ejercicio__anio=ANIO).exists()):
        raise ValidationError(
            f"La base ya tiene solicitudes de {ANIO} que no son del escenario. Empiece con una base limpia.")
    preparar()
    u = _usuarios()
    indices = {
        (c, j): idx
        for idx, (c, j) in enumerate(((c, j) for c in PROGRAMAS for j in range(len(SOLICITUDES[c]))), start=1)
    }
    creadas = 0
    with carga():
        for clave in por_cargar:
            for i, s in enumerate(SOLICITUDES[clave]):
                try:
                    _cargar_una(u, _ejercicio(clave), s, i, indices[clave, i])
                except ValidationError as e:
                    raise ValidationError(f"{clave} · {s.predio} ({s.perfil}): {'; '.join(e.messages)}") from e
                creadas += 1
    return creadas


# ----------------------------------------------------------------------------- diez casos desde el registro (G-32 y G-44)
def _perfil_de(s):
    if s.caso:
        from .casos_inicio import perfil_de

        return perfil_de({"caso": s.caso, "perfil": s.perfil})
    return s.perfil


def casos_inicio(clave):
    """Los casos de ``nucleo/casos_inicio`` del programa como ``Solicitud``."""
    from .casos_inicio import casos

    return [Solicitud(**{"destino": FACTIBLE, **c}) for c in casos(clave)]


def es_inicio(exp):
    from .casos_inicio import PREFIJO_PERFIL

    return perfil(exp).startswith(PREFIJO_PERFIL)


def caso_de(exp):
    """La ``Solicitud`` del caso que empezó en el registro (``None`` si el expediente no es uno de ellos)."""
    if not es_inicio(exp):
        return None
    numero = perfil(exp).split("·")[0].removeprefix("Caso").strip()
    return next((s for s in casos_inicio(exp.programa.clave) if str(s.caso) == numero), None)


def _expediente_del_caso(clave, s):
    return expedientes(clave).filter(observaciones=f"{MARCA}. Perfil: {_perfil_de(s)}.").first()


def _registrar_caso(u, ejercicio, s, i, n):
    """Registro en la ventanilla con todo lo que el caso entrega: requisitos, documento de propiedad, los opcionales que
    marca y los que «ya obran en PROBOSQUE». Queda «Solicitud recibida» con su acuse."""
    from recepcion import servicios
    from recepcion.models import EstadoRevision

    from .demo import archivo_requisito, completar_requisitos

    deleg = u[s.delegacion]
    exp = _registrar(u, ejercicio, s, n)
    completar_requisitos(deleg, exp, con_visita=False)
    _documentos_de_propiedad(deleg, exp, s)
    for r in exp.revisiones.select_related("requisito").filter(requisito__clave__in=s.opcionales):
        if r.estado != EstadoRevision.ENTREGADO:
            servicios.revisar_requisito(deleg, r, EstadoRevision.ENTREGADO, archivo=archivo_requisito(r))
    for r in exp.revisiones.select_related("requisito").filter(requisito__clave__in=s.archivo_probosque):
        if servicios.puede_usar_archivo_probosque(r):
            servicios.revisar_requisito(deleg, r, EstadoRevision.ENTREGADO, en_archivo_probosque=True,
                                        fecha_documento=timezone.localdate() - timedelta(days=30))
    return _recargar(exp)


def _numero_caso(clave, caso):
    """Número del caso para su teléfono y su RFC: distinto en cada programa (los casos 6 a 10 de G-44 van aparte para
    no cambiar los datos de los cinco primeros, que ya traen las guías)."""
    i = PROGRAMAS.index(clave)
    return 60 + 6 * i + caso if caso <= 5 else 10 + 6 * i + caso      # dos cifras: el celular las lleva al final


@transaction.atomic
def cargar_inicio(programas=None):
    """Registra los diez casos de cada programa (``nucleo/casos_inicio``) recién recibidos en la ventanilla, unos días
    hábiles antes de hoy para que la convocatoria siga abierta. Los que ya estén registrados no se repiten. Puede convivir
    con las solicitudes del escenario de siempre. Devuelve los folios nuevos."""
    elegidos = _normalizar_programas(programas)
    sin_casos = [c for c in elegidos if not casos_inicio(c)]
    if programas is not None and sin_casos:
        raise ValidationError(f"{', '.join(sin_casos)} todavía no tiene casos desde el registro.")
    elegidos = [c for c in elegidos if c not in sin_casos]
    ajenas = Expediente.objects.filter(ejercicio__anio=ANIO, ejercicio__programa__clave__in=elegidos) \
        .exclude(observaciones__startswith=MARCA)
    if ajenas.exists():
        raise ValidationError(
            f"La base ya tiene solicitudes de {ANIO} que no son del escenario. Empiece con una base limpia.")
    preparar()
    u, folios = _usuarios(), []
    with carga():
        registro = habil_antes(fecha_corte(), 3)
        for clave in elegidos:
            ejercicio = _ejercicio(clave)
            for i, s in enumerate(casos_inicio(clave)):
                if _expediente_del_caso(clave, s) is not None:
                    continue
                try:
                    with _paso(registro, *divmod(9 * 60 + 10 * (i + 1), 60)):
                        exp = _registrar_caso(u, ejercicio, s, i, _numero_caso(clave, s.caso))
                except ValidationError as e:
                    raise ValidationError(f"{clave} · caso {s.caso} ({s.perfil}): {'; '.join(e.messages)}") from e
                folios.append(f"{exp.folio} · {_perfil_de(s)} · {exp.estado.nombre}")
    return folios


def _visita(u, exp):
    """Visita de campo con su polígono (programas con polígono): la asigna la ventanilla y la cierra el técnico."""
    from recepcion import servicios

    from .demo import cuadro_en_municipio, visita_y_poligono

    s = caso_de(exp)
    if s is None or not exp.programa.usa_poligono or servicios.visita_verificada_vigente(exp) is not None or \
            exp.estado.clave not in ("recibida", "visita_programada"):
        return []
    ultimo = None
    for d in ((0, 0), (1500, 900), (-1500, -900), (1500, -1500), (-1800, 1500), (2600, 0), (0, 2600),
              (-2600, 0), (0, -2600), (3200, 2400), (-3200, -2400), (3200, -2400), (-3200, 2400)):
        try:
            with transaction.atomic():
                visita_y_poligono(u[s.delegacion], exp, cuadro_en_municipio(exp.predio.municipio, float(s.ha), d),
                                  levantado_por=s.levantado_por, quien="Brigada de la Delegación")
            break
        except ValidationError as e:
            ultimo = e
    else:
        raise ValidationError(f"Ningún polígono de prueba de {s.ha} ha cupo en {s.municipio} ({ultimo}).")
    return [f"{exp.folio}: visita de campo verificada con polígono de {s.ha} ha"]


def _validar(u, exp):
    """Envío a la Dirección y validación. El caso con ``faltante`` recibe primero el aviso de faltantes y su notificación;
    al volver a correr (o en la etapa siguiente) entrega otra copia, se reenvía y se valida."""
    from recepcion import servicios
    from recepcion.models import EstadoRevision

    from .demo import archivo_requisito

    s = caso_de(exp)
    if s is None:
        return []
    deleg, direccion, hechas = u[s.delegacion], _direccion(u, exp.programa.clave), []
    if exp.estado.clave == "faltantes":
        aviso = servicios.aviso_vigente(exp)
        if aviso is not None and not aviso.notificado_en and aviso.notificacion_id:
            servicios.registrar_notificacion(deleg, aviso)
        for r in exp.revisiones.select_related("requisito").filter(estado=EstadoRevision.FALTANTE):
            otra = archivo_requisito(r).read() + b"\n"   # otra copia: la Dirección no acepta la misma que devolvió (U11)
            servicios.revisar_requisito(deleg, r, EstadoRevision.ENTREGADO,
                                        archivo=ContentFile(otra, name=f"otra_copia_{r.requisito.clave}.pdf"))
        hechas.append(f"{exp.folio}: entregó otra copia de lo faltante")
        exp = _recargar(exp)
    if exp.estado.clave in ("recibida", "visita_programada", "visita_realizada", "faltantes"):
        servicios.enviar_a_direccion(deleg, exp)
        hechas.append(f"{exp.folio}: expediente enviado a la Dirección")
        exp = _recargar(exp)
    if exp.estado.clave != "enviada_direccion":
        return hechas
    if s.faltante and not exp.validaciones.exists():
        clave_req, observacion = s.faltante
        revision = exp.revisiones.select_related("requisito").get(requisito__clave=clave_req)
        servicios.validar_expediente(direccion, exp, [revision.pk], "Falta un documento legible.",
                                     observaciones_requisitos={revision.pk: observacion})
        aviso = servicios.aviso_vigente(_recargar(exp))
        servicios.registrar_notificacion(deleg, aviso)
        return [*hechas, f"{exp.folio}: aviso de faltantes ({clave_req}) emitido y notificado"]
    servicios.validar_expediente(direccion, exp)
    return [*hechas, f"{exp.folio}: expediente validado"]


def _dictaminar(u, exp):
    """Dictamen técnico de la Dirección y jurídico de la Unidad Jurídica, con el destino del caso."""
    from dictamen import juridico, tecnico
    from dictamen.demo import verificacion_revisada

    s = caso_de(exp)
    if s is None or exp.estado.clave != "validada":
        return []
    direccion = _direccion(u, exp.programa.clave)
    from dictamen.models import DictamenTecnico

    if not DictamenTecnico.objects.filter(expediente=exp).exists():
        no = s.destino == TECNICO_NO
        tecnico.dictaminar(direccion, exp, "no_factible" if no else "factible",
                           s.motivo if no else "Cumple los criterios técnicos de elegibilidad de las reglas.",
                           verificacion_revisada(exp, priorizacion=True))
        exp = _recargar(exp)
    # G-44: el no apto en el técnico también recibe su jurídico, para quedar «Dictaminada» y llegar al Comité con los demás
    no = s.destino == JURIDICO_NO
    juridico.dictaminar(u["juridica"], exp, "no_procedente" if no else "procedente",
                        s.motivo if no else "Documentación legal completa y vigente.", propiedad=_propiedad(exp, s))
    texto = {TECNICO_NO: "(técnico no factible)", JURIDICO_NO: "(jurídico no procedente)"}.get(s.destino, "favorables")
    return [f"{exp.folio}: dictámenes técnico y jurídico {texto}"]


# ----------------------------------------------------------------------------- avanzar
def _recargar(exp):
    """El expediente leído de nuevo: un paso anterior pudo dejar relaciones en memoria."""
    return Expediente.objects.select_related("ejercicio__programa", "estado", "solicitante", "predio", "modalidad",
                                             "delegacion", "tipo_persona").get(pk=exp.pk)


def _ventanilla(u, exp):
    return next(x for x in u.values() if x.unidad_id == exp.delegacion_id and x.tipo_unidad == TipoUnidad.DELEGACION
                and x.username.startswith("del_"))


def _comite(u, clave, en_espera=True):
    """Sesión de aprobación con todas las dictaminadas del programa (también las tramitadas a mano). Si ya hay una sesión de
    aprobación abierta, por ejemplo una que se empezó en pantalla, la continúa en vez de crear otra; si no hay factibles, el
    acta solo registra las no factibles. La última factible del escenario queda en lista de espera, como cuando el recurso
    no alcanza, salvo que el listado ya traiga ajustes hechos a mano o el ejercicio ya tenga una en espera. Con un número en
    ``en_espera`` (W-82, ``cierre_variado``) deja en espera las últimas factibles hasta que el ejercicio tenga esas."""
    from dictamen import aprobacion, sesiones
    from dictamen.models import EstadoSesion, ResultadoListado, SesionComite, TipoSesion

    ejercicio, st = _ejercicio(clave), u["comite"]
    sesion = (SesionComite.objects.filter(ejercicio=ejercicio, tipo=TipoSesion.APROBACION)
              .exclude(estado=EstadoSesion.CELEBRADA).order_by("-id").first())
    if sesion is None:
        if not Expediente.objects.filter(ejercicio=ejercicio, estado__clave="dictaminada").exists():
            return []
        sesion = sesiones.crear_sesion(
            st, ejercicio, TipoSesion.APROBACION, None, "Sala de juntas de PROBOSQUE, Metepec",
            "Lista de asistencia y declaración de quórum\nPresentación del listado preliminar\nAprobación de los listados\n"
            "Autorización de la publicación de resultados", inmediata=True)
    if not sesion.convocatoria_enviada:
        if sesion.demostrativa:
            sesiones.preparar_inmediata(st, sesion)
        else:                                   # la que se empezó en pantalla: se termina con los mismos pasos
            if not sesion.resoluciones.exists():
                aprobacion.proponer_listados(st, sesion)
            sesiones.generar_documentos(st, sesion)
            sesiones.enviar_convocatoria(st, sesion)
        sesion.refresh_from_db()
    if not sesion.resoluciones.exists():
        aprobacion.proponer_listados(st, sesion)
    if not sesion.demostrativa and timezone.now() < sesion.fecha_hora:
        raise ValidationError(f"La sesión {sesion.numero} está convocada para el "
                              f"{timezone.localtime(sesion.fecha_hora):%d/%m/%Y a las %H:%M} h: el acta se registra después.")
    beneficiarias = list(sesion.resoluciones.filter(resultado=ResultadoListado.BENEFICIARIA).order_by("orden"))
    propias = [r for r in beneficiarias if r.expediente.observaciones.startswith(MARCA) and not es_inicio(r.expediente)]
    faltan_espera = int(en_espera) - Expediente.objects.filter(ejercicio=ejercicio, estado__clave="lista_espera").count()
    ajustada = sesion.resoluciones.filter(resultado=ResultadoListado.LISTA_ESPERA).exists() or \
        sesion.resoluciones.exclude(motivo_ajuste="").exists() or faltan_espera <= 0   # ya las hay de una sesión anterior
    if not ajustada and len(propias) > faltan_espera:
        for orden, res in enumerate(propias[-faltan_espera:], 1):
            aprobacion.ajustar(st, res, ResultadoListado.LISTA_ESPERA, orden,
                               "El recurso del ejercicio no alcanza para esta solicitud.")
    for res in beneficiarias:            # G-44: casos desde el registro que el Comité deja en lista de espera
        s = caso_de(res.expediente) if es_inicio(res.expediente) else None
        if s is not None and s.lista_espera and not res.motivo_ajuste:
            orden = sesion.resoluciones.filter(resultado=ResultadoListado.LISTA_ESPERA).count() + 1
            aprobacion.ajustar(st, res, ResultadoListado.LISTA_ESPERA, orden,
                               "El recurso del ejercicio no alcanza para esta solicitud.")
    integrantes = [x["clave"] for x in sesiones.integrantes_sesion(sesion)]
    con_voto = any(x["voto"] for x in sesiones.integrantes_sesion(sesion))
    aprobacion.registrar_acta(
        st, sesion, True, "Acta del escenario de prueba.",
        asistentes=integrantes if con_voto else "Integrantes del Comité Técnico", quorum_verificado=True,
        votacion={"sentido": "unanimidad"})
    cuenta = {r: sesion.resoluciones.filter(resultado=r).count() for r in ResultadoListado.values}
    return [f"{clave}: sesión {sesion.numero} con acta ({cuenta[ResultadoListado.BENEFICIARIA]} beneficiarias, "
            f"{cuenta[ResultadoListado.LISTA_ESPERA]} en lista de espera, {cuenta[ResultadoListado.NO_FACTIBLE]} no factibles)"]


def _publicar(u, clave):
    from contrato import publicacion

    direccion = _direccion(u, clave)
    hechas = []
    for sesion in publicacion.sesiones_por_publicar(direccion).filter(ejercicio=_ejercicio(clave)):
        pub = publicacion.publicar(direccion, sesion)
        hechas.append(f"{clave}: resultados de la sesión {sesion.numero} publicados ({pub.renglones.count()} solicitudes)")
    return hechas


def _notificar(u, exp):
    from contrato import publicacion

    hechas = []
    for n in exp.notificaciones.filter(notificada_en__isnull=True, tipo__in=("resultados", "cita_firma")):
        publicacion.registrar_entrega(_ventanilla(u, exp), n, "personal", observaciones="Entregado (escenario de prueba).")
        hechas.append(f"{exp.folio}: se notificó «{n.tipo_texto}»")
    return hechas


def _contrato(u, exp):
    from contrato import contratos

    direccion = _direccion(u, exp.programa.clave)
    if exp.estado.clave == "notificada":
        modelos = contratos.modelos_elegibles(exp)
        if not modelos:
            raise ValidationError("No hay un modelo de contrato validado para esta modalidad: regístrelo en Contratos.")
        contratos.elaborar_contrato(direccion, exp, modelos[0])
        exp = _recargar(exp)
    if exp.estado.clave != "contrato_elaborado":
        return []
    contratos.enviar_a_delegacion(direccion, exp.contrato)
    return [f"{exp.folio}: contrato elaborado y enviado a la Delegación"]


def _firma(u, exp):
    from contrato import contratos, firma

    from .demo import archivo_demo

    if exp.estado.clave != "contrato_en_delegacion":
        return []
    rfn = firma.rfn_de_solicitud(exp) or "RFN-DEMO"
    elementos = {e["clave"]: {"archivo": archivo_demo(f"{e['clave']}.pdf", e.get("nombre") or e["clave"], exp),
                              "dato": rfn if e.get("dato") else ""} for e in firma.formalizacion_propia(exp)["elementos"]}
    generar_firmado = getattr(contratos, "generar_contrato_firmado_pdf", None)
    contrato = getattr(exp, "contrato", None)
    if callable(generar_firmado) and contrato is not None:
        archivo_firmado = generar_firmado(contrato)
    else:
        archivo_firmado = archivo_demo(f"contrato_firmado_{exp.folio}.pdf", exp=exp)
    firma.registrar_firma(
        _ventanilla(u, exp), exp, None, "persona", exp.solicitante.nombre,
        archivo_firmado, [p["clave"] for p in firma.puntos_de_verificacion(exp)],
        elementos, "Firmó en la Delegación (escenario de prueba).")
    return [f"{exp.folio}: contrato firmado"]


def _vale_emitido(u, exp):
    """Emite el Vale de Planta sin surtirlo todavía (PS y RHF donde aplica), listo para probar el vivero en pantalla."""
    from contrato import planta
    from contrato.models import Especie

    if not planta.aplica(exp)[0] or exp.estado.clave not in ("contratada", "vale_entregado"):
        return []
    if any(v.vigente() or v.surtido for v in exp.vales.all()):
        return []
    situacion = planta.situacion_para_emitir(exp)
    if not situacion["puede"]:
        raise ValidationError(situacion["motivo"])
    vivero = Unidad.objects.filter(tipo=TipoUnidad.VIVERO, usuarios__isnull=False).first()
    total = planta.propuesta(exp)["total"] or 900
    vale = planta.emitir_vale(_ventanilla(u, exp), exp, vivero, [(Especie.objects.get(nombre="Pino patula"), total)])
    return [f"{exp.folio}: Vale de Planta {vale.folio} entregado"]


def _planta(u, exp):
    """Vale de Planta y su salida del vivero. Si el vale ya se entregó en pantalla, solo registra lo que falta surtir."""
    from contrato import planta

    if not planta.aplica(exp)[0] or exp.estado.clave not in ("contratada", "vale_entregado"):
        return []
    hechas = _vale_emitido(u, exp)
    exp = _recargar(exp)
    vale = next((v for v in exp.vales.order_by("-id") if v.vigente()), None)
    if vale is None:
        return hechas
    del_vivero = Usuario.objects.filter(unidad=vale.vivero, is_active=True).order_by("id").first() or u["vivero"]
    surtidas = 0
    for r in vale.renglones.select_related("especie"):
        if r.pendiente > 0:
            planta.registrar_salida(del_vivero, vale, r.especie, r.pendiente)
            surtidas += r.pendiente
    if surtidas:
        hechas.append(f"{exp.folio}: Vale de Planta {vale.folio} surtido ({surtidas} piezas)")
    return hechas


def _validar_reportes(u, exp, n=1):
    """PEG: reportes de los periodos de la ministración ``n``, su revisión, su evaluación y la validación del CASPEG, que
    condicionan el depósito. Sigue desde donde vaya cada periodo (por ejemplo, un reporte que la Delegación ya revisó en
    pantalla o una evaluación enviada que falta validar)."""
    from dictamen import seguimiento
    from ejecucion import comprobaciones, obligaciones, reportes

    from .demo import archivo_demo

    direccion, deleg = u["dir_dpf"], _ventanilla(u, exp)
    for p in reportes.periodos_de_ministracion(exp, n):
        s = reportes.situacion(exp, p)
        if _vencido_sin_reporte(s):
            # C3.2: en la demostración el escenario recorre el año completo; el reporte de un mes que ya venció se
            # entrega en su último día en plazo con el reloj simulado. Nunca pisa uno capturado a mano.
            with reloj.en(cuando(obligaciones.fecha_limite_periodo(p).isoformat(), 10)):
                comprobaciones.registrar_envio(
                    deleg, exp, "reporte_mensual",
                    archivo=archivo_demo(f"reporte_{exp.folio}_{p['clave']}.pdf", f"Reporte {p['nombre']}", exp),
                    descripcion="Recorridos de vigilancia y brechas cortafuego.", periodo=p["clave"])
            s = reportes.situacion(exp, p)
        if s["estado"] in (reportes.ResultadoEvaluacion.NO_CUMPLE, reportes.ResultadoEvaluacion.NO_ENTREGO):
            raise ValidationError(f"{p['nombre']}: {s['etiqueta'].lower()}; lo atiende el seguimiento de incumplimientos.")
        if s["reporte"] is None or s["estado"] == reportes.DEVUELTO:
            comprobaciones.registrar_envio(
                deleg, exp, "reporte_mensual",
                archivo=archivo_demo(f"reporte_{exp.folio}_{p['clave']}.pdf", f"Reporte {p['nombre']}", exp),
                descripcion="Recorridos de vigilancia y brechas cortafuego.", periodo=p["clave"])
            s = reportes.situacion(exp, p)
        if s["estado"] == reportes.POR_REVISAR:
            reportes.revisar(deleg, s["reporte"], "revisado", "")
            s = reportes.situacion(exp, p)
        if s["evaluacion"] is None:
            reportes.evaluar_periodo(direccion, _recargar(exp), p["clave"], "cumple")
            s = reportes.situacion(exp, p)
        if s["envio"] is None:
            reportes.enviar_evaluacion(direccion, exp.ejercicio, p["clave"], expedientes=[exp])
            s = reportes.situacion(exp, p)
        if s["validacion"] is None:
            seguimiento.registrar_acuerdo(
                u["comite"], _sesion_de_seguimiento(u, exp.ejercicio, "Validación de la evaluación de reportes"),
                "validacion_reportes", f"Se valida la evaluación de {p['nombre']}.", [exp], periodo=p["clave"])


def _vencido_sin_reporte(s):
    """El mes venció sin reporte ni evaluación guardada fuera del modo atemporal (respaldo de pruebas históricas)."""
    from .plazos import modo_atemporal_activo

    return (not modo_atemporal_activo() and s["reporte"] is None and s["evaluacion"] is None and s["automatico"])


def _sesion_de_seguimiento(u, ejercicio, punto):
    from dictamen import sesiones
    from dictamen.models import TipoSesion

    sesion = sesiones.crear_sesion(u["comite"], ejercicio, TipoSesion.SEGUIMIENTO, None,
                                   "Sala de juntas de PROBOSQUE, Metepec",
                                   f"Lista de asistencia y declaración de quórum\n{punto}", inmediata=True)
    return sesiones.preparar_inmediata(u["comite"], sesion)


def _sin_recurso(exp):
    """Apoyo solo en planta, sin ministraciones (PS, mantenimiento de plantaciones navideñas: ROP 7.2, concepto III)."""
    from . import montos

    monto = montos.monto_si_aprobado(exp)
    return monto is not None and not monto.ministraciones


CUAL = {1: "primera", 2: "segunda", 3: "tercera", 4: "cuarta"}


def _instruccion(u, exp, n):
    from dictamen import seguimiento

    seguimiento.registrar_acuerdo(
        u["comite"], _sesion_de_seguimiento(u, exp.ejercicio, "Instrucción de pago a la Fiduciaria"),
        "instruccion_pago", f"Instruir a la Fiduciaria el pago de la {CUAL.get(n, f'{n}.ª')} ministración.", [exp],
        Unidad.objects.get(clave="FIDUCIARIA"), ministracion=n)


def _completar_soportes(u, exp, n):
    """Lo que las reglas del programa piden para la ministración ``n`` (``datos/pagos.json``) y todavía falta: oficio,
    comprobante de la cuenta, instrucción del Comité o validación de reportes. Lo que ya se hizo en pantalla se respeta;
    lo que sale de otra etapa (firma, verificación, entregable) se deja para su etapa."""
    from pagos import solicitudes

    from .demo import archivo_demo

    deleg, hechas = _ventanilla(u, exp), []
    for s in solicitudes.faltantes(solicitudes.soportes(exp, n)):
        fuente = solicitudes.fuente_de(s["clave"])
        if fuente == "oficio_delegacion":
            solicitudes.emitir_oficio(deleg, exp)
            hechas.append(f"{exp.folio}: oficio de solicitud de pago emitido")
        elif fuente == "comprobante_cuenta":
            solicitudes.adjuntar_comprobante(deleg, exp, archivo_demo(f"cuenta_{exp.folio}.pdf", "Estado de cuenta", exp),
                                             "Estado de cuenta bancario (escenario de prueba)")
        elif fuente == "instruccion_comite":
            _instruccion(u, exp, n)
        elif fuente == "evaluacion_reportes":
            _validar_reportes(u, exp, n)
        exp = _recargar(exp)
    if exp.programa.clave == "PSA" and not solicitudes.FUENTES["instruccion_comite"](exp, n)[0]:
        _instruccion(u, exp, n)
    return hechas


def _pago(u, exp):
    """Primera ministración: oficio, comprobante de la cuenta, solicitud, revisión y pago (en PSAHEM, cheque entregado)."""
    from pagos import solicitudes

    if _sin_recurso(exp) or not getattr(getattr(exp, "contrato", None), "firmado", False):
        return []
    sol = exp.solicitudes_pago.filter(ministracion=1).first()
    if sol is None and exp.estado.clave not in solicitudes.ESTADOS_PARA_SOLICITAR:
        return []
    return _ministrar(u, exp, 1)


def _confirmar_y_verificar_recepcion_peg(u, exp, pago, n):
    """PEG: registra la recepción del depósito con su acuse y verifica el acuse de recibo (envío + recepción).
    Usa el contrato compartido de ``pagos.pagos`` cuando está presente, con respaldo vía ``comprobaciones``."""
    from ejecucion import comprobaciones, reportes
    from pagos import pagos as srv_pagos

    from .demo import archivo_demo

    deleg = _ventanilla(u, exp)
    cual = CUAL.get(n, f"{n}.ª")
    archivo = archivo_demo(f"acuse_deposito_{exp.folio}_m{n:02d}.pdf", f"Acuse de depósito ministración {n}", exp)
    confirmar = getattr(srv_pagos, "confirmar_recepcion_pago", None)
    verificar = getattr(srv_pagos, "verificar_recepcion_pago", None)
    if confirmar is not None:
        hizo = False
        if not getattr(pago, "recepcion_confirmada_en", None):
            confirmar(deleg, pago, archivo=archivo, fecha_recepcion=pago.fecha_pago or timezone.localdate(),
                      observaciones=f"Recepción confirmada de la {cual} ministración (escenario de prueba).",
                      medio="ventanilla")
            pago.refresh_from_db()
            hizo = True
        if verificar is not None and not getattr(pago, "recepcion_verificada_en", None):
            verificar(deleg, pago, resultado="revisado",
                      observaciones=f"Acuse de depósito de la {cual} ministración verificado (escenario de prueba).")
            pago.refresh_from_db()
            hizo = True
        return hizo
    fecha_dep = pago.fecha_pago or timezone.localdate()
    comp = comprobaciones.registrar_envio(
        deleg, exp, "acuse_deposito", archivo=archivo,
        descripcion=f"Acuse de recibo del depósito de la {cual} ministración (escenario de prueba).",
        fecha_hecho=fecha_dep)
    if reportes.es_revisable(comp):
        reportes.revisar(deleg, comp, "revisado", "Acuse de depósito verificado (escenario de prueba).")
    return True


def _ministrar(u, exp, n):
    """Solicitud, revisión y pago de la ministración ``n``; en PSAHEM, con su instrucción y su cheque entregado; en PEG,
    con la confirmación y verificación de recepción del depósito. Sigue desde donde se haya quedado (por enviar, devuelta,
    enviada, aceptada, remitida, cheque emitido o enviado)."""
    from pagos import cheques, pagos, solicitudes
    from pagos.models import EstadoSolicitud as E
    from pagos.models import Pago

    clave, deleg = exp.programa.clave, _ventanilla(u, exp)
    direccion, finanzas, cual = _direccion(u, clave), u["finanzas"], CUAL.get(n, f"{n}.ª")
    sol, hechas = exp.solicitudes_pago.filter(ministracion=n).first(), []
    if sol is not None and sol.estado == E.PAGADA:
        if clave == "PEG" and getattr(pagos, "confirmar_recepcion_pago", None) is not None:
            pago = Pago.objects.filter(solicitud=sol).first()
            if pago is not None and _confirmar_y_verificar_recepcion_peg(u, _recargar(exp), pago, n):
                return [f"{exp.folio}: recepción de la {cual} ministración verificada"]
        return []
    if sol is None or sol.estado in (E.BORRADOR, E.DEVUELTA):
        hechas += _completar_soportes(u, exp, n)
        sol = solicitudes.enviar_solicitud(direccion, _recargar(exp), n, "Solicitud del escenario de prueba.")
    sol.refresh_from_db()
    if sol.estado == E.ENVIADA:
        pagos.revisar_solicitud(finanzas, sol, "aceptada", "Soportes completos.")
        sol.refresh_from_db()
    if sol.estado == E.ACEPTADA:
        if clave != "PSA":
            pago = pagos.registrar_pago(finanzas, sol, f"DEP-{sol.pk:06d}", timezone.localdate())
            if clave == "PEG":
                _confirmar_y_verificar_recepcion_peg(u, _recargar(exp), pago, n)
                return [*hechas, f"{exp.folio}: {cual} ministración pagada y recepción verificada"]
            return [*hechas, f"{exp.folio}: {cual} ministración pagada"]
        pagos.remitir_a_fiduciaria(u["comite"], sol, f"ST-FIPASAHEM/{sol.pk:03d}/{ANIO}", "Con la instrucción del Comité.")
        sol.refresh_from_db()
    if sol.estado == E.REMITIDA:
        cheque = Pago.objects.filter(solicitud=sol).first()
        if cheque is None or not cheque.numero_cheque:
            cheque = cheques.emitir_cheque(u["fiduciaria"], sol, f"FIPASAHEM-{sol.pk:06d}")
        if not cheque.enviado:
            cheques.enviar_a_delegacion(u["fiduciaria"], cheque)
            cheque.refresh_from_db()
        if not cheque.entregado:
            cheques.registrar_entrega(deleg, cheque, exp.solicitante.nombre)
        return [*hechas, f"{exp.folio}: cheque de la {cual} ministración entregado"]
    return hechas


ENTREGAS = ("bitacora_etf", "solicitud_auditoria_fsc", "aviso_termino", "informe_final")
SIN_CIERRE = ("ejercicio_cerrado", "baja", "cancelada", "suspendida", "en_devolucion", "reintegrada", "caso_fortuito",
              "omisiones_por_subsanar", "sustitucion", "prorroga_solicitada")


def _cerrar_peg(u, exp):
    """PEG: asegura la primera ministración pagada y verificada, recorre los cuatro grupos con sus reportes, acuses de
    depósito confirmados y verificados, evidencia de informe al núcleo y conciliación (``pagos.conciliar_pagos_peg``),
    y cierra el expediente cuando ``cierre.puede_cerrar`` lo permite. Nunca regresa vacío en silencio si el contrato está
    firmado y el expediente no ha cerrado: si un grupo no tiene meses por la fecha de firma o falta algo para cerrar, lo
    explica cada vez que se corre."""
    from ejecucion import comprobaciones, reportes
    from nucleo import montos
    from pagos import pagos as srv_pagos
    from seguimiento import cierre

    from .demo import archivo_demo

    if exp.estado.clave in SIN_CIERRE or not getattr(getattr(exp, "contrato", None), "firmado", False):
        return []
    hechas = []
    if not exp.solicitudes_pago.filter(ministracion=1, estado="pagada").exists():
        if not reportes.periodos_de_ministracion(exp, 1):
            grupo = next((g for g in reportes.grupos_ministracion(exp) if g["numero"] == 1), None)
            motivo = (grupo or {}).get("motivo_detencion") or "la primera ministración no tiene meses"
            return [f"{exp.folio}: sigue en «{exp.estado}»: {motivo}"]
        hechas += _pago(u, exp)
        exp = _recargar(exp)
        if not exp.solicitudes_pago.filter(ministracion=1, estado="pagada").exists():
            return [*hechas, f"{exp.folio}: sigue en «{exp.estado}»: la primera ministración no está pagada"]
    else:
        hechas += _ministrar(u, exp, 1)
        exp = _recargar(exp)
    monto = montos.monto_si_aprobado(exp)
    total_min = len(monto.ministraciones) if monto else 0
    motivo_detencion = ""
    for n in range(2, total_min + 1):
        exp = _recargar(exp)
        if exp.solicitudes_pago.filter(ministracion=n, estado="pagada").exists():
            hechas += _ministrar(u, exp, n)
            continue
        if not reportes.periodos_de_ministracion(exp, n):
            grupo = next((g for g in reportes.grupos_ministracion(exp) if g["numero"] == n), None)
            motivo_detencion = (grupo or {}).get("motivo_detencion") or f"la {CUAL.get(n, f'{n}.ª')} ministración no tiene meses"
            break
        _validar_reportes(u, exp, n)
        hechas += _ministrar(u, _recargar(exp), n)
    exp = _recargar(exp)
    if not exp.comprobaciones.filter(tipo="evidencia_informe_nucleo").exists():
        comprobaciones.registrar_envio(
            _ventanilla(u, exp), exp, "evidencia_informe_nucleo",
            archivo=archivo_demo(f"evidencia_informe_nucleo_{exp.folio}.pdf", "Evidencia de informe al núcleo", exp),
            descripcion="Evidencia de informe anual de actividades al núcleo agrario (escenario de prueba).")
        hechas.append(f"{exp.folio}: evidencia de informe al núcleo agrario registrada")
        exp = _recargar(exp)
    conciliacion = srv_pagos.conciliar_pagos_peg(exp)
    if motivo_detencion:
        hechas.append(f"{exp.folio}: sigue en «{exp.estado}»: {motivo_detencion}")
        return hechas
    if conciliacion["requiere_conciliacion"]:
        detalle = "; ".join(e["detalle"] for e in conciliacion["excepciones"]) or "requiere conciliación de pagos"
        hechas.append(f"{exp.folio}: sigue en «{exp.estado}»: {detalle}")
        return hechas
    puede, motivo = cierre.puede_cerrar(exp)
    if puede and exp.estado.clave != "ejercicio_cerrado":
        cierre.cerrar_expediente(_direccion(u, "PEG"), exp)
        hechas.append(f"{exp.folio}: expediente cerrado")
    elif not puede and exp.estado.clave != "ejercicio_cerrado":
        hechas.append(f"{exp.folio}: sigue en «{exp.estado}»: {motivo}")
    return hechas


def _peg_reportes_ministracion(u, exp, n):
    """PEG: valida ante CASPEG los reportes de la ministración ``n`` (y asegura el comprobante de cuenta en M1) sin pagar todavía."""
    from ejecucion import reportes
    from pagos import solicitudes

    from .demo import archivo_demo

    if exp.programa.clave != "PEG" or exp.estado.clave in SIN_CIERRE:
        return []
    if not getattr(getattr(exp, "contrato", None), "firmado", False):
        return []
    cubiertos = reportes.periodos_de_ministracion(exp, n)
    if not cubiertos:
        grupo = next((g for g in reportes.grupos_ministracion(exp) if g["numero"] == n), None)
        motivo = (grupo or {}).get("motivo_detencion") or f"la ministración {n} no tiene periodos asignados"
        return [f"{exp.folio}: {motivo}"]
    ya_validados = all(reportes.situacion(exp, p)["validacion"] is not None for p in cubiertos)
    _validar_reportes(u, exp, n)
    if n == 1:
        faltan_cta = any(
            solicitudes.fuente_de(s["clave"]) == "comprobante_cuenta"
            for s in solicitudes.faltantes(solicitudes.soportes(_recargar(exp), 1))
        )
        if faltan_cta:
            solicitudes.adjuntar_comprobante(
                _ventanilla(u, exp), _recargar(exp),
                archivo_demo(f"cuenta_{exp.folio}.pdf", "Estado de cuenta", exp),
                "Estado de cuenta bancario (escenario de prueba)",
            )
    if ya_validados:
        return []
    return [f"{exp.folio}: {len(cubiertos)} reportes de la {CUAL.get(n, f'{n}.ª')} ministración validados por CASPEG"]


def _peg_pagada_sin_acuse(u, exp):
    """PEG: paga la 1.ª ministración dejando el acuse de depósito pendiente de confirmar en el portal."""
    from pagos import pagos, solicitudes
    from pagos.models import EstadoSolicitud as E

    if exp.programa.clave != "PEG" or exp.estado.clave in SIN_CIERRE:
        return []
    if not getattr(getattr(exp, "contrato", None), "firmado", False):
        return []
    sol = exp.solicitudes_pago.filter(ministracion=1).first()
    if sol is not None and sol.estado == E.PAGADA:
        return []
    hechas = []
    if sol is None or sol.estado in (E.BORRADOR, E.DEVUELTA):
        hechas += _completar_soportes(u, exp, 1)
        sol = solicitudes.enviar_solicitud(_direccion(u, "PEG"), _recargar(exp), 1, "Solicitud del escenario de prueba.")
    sol.refresh_from_db()
    if sol.estado == E.ENVIADA:
        pagos.revisar_solicitud(u["finanzas"], sol, "aceptada", "Soportes completos.")
        sol.refresh_from_db()
    if sol.estado == E.ACEPTADA:
        pagos.registrar_pago(u["finanzas"], sol, f"DEP-{sol.pk:06d}", timezone.localdate())
        return [*hechas, f"{exp.folio}: primera ministración pagada (acuse pendiente en el portal)"]
    return hechas


def _peg_ministrar_n(u, exp, n):
    """PEG: paga la ministración ``n`` con confirmación y verificación del acuse de depósito."""
    if exp.programa.clave != "PEG" or exp.estado.clave in SIN_CIERRE:
        return []
    if not getattr(getattr(exp, "contrato", None), "firmado", False):
        return []
    return _ministrar(u, exp, n)


def _psa_m1_remitida(u, exp):
    """PSAHEM: lleva la 1.ª ministración hasta ``remitida_fiduciaria`` sin emitir cheque todavía."""
    from pagos import pagos, solicitudes
    from pagos.models import EstadoSolicitud as E

    if exp.programa.clave != "PSA" or exp.estado.clave in SIN_CIERRE:
        return []
    if not getattr(getattr(exp, "contrato", None), "firmado", False):
        return []
    sol = exp.solicitudes_pago.filter(ministracion=1).first()
    if sol is not None and sol.estado in (E.REMITIDA, E.PAGADA):
        return []
    hechas = []
    if sol is None or sol.estado in (E.BORRADOR, E.DEVUELTA):
        hechas += _completar_soportes(u, exp, 1)
        sol = solicitudes.enviar_solicitud(_direccion(u, "PSA"), _recargar(exp), 1, "Solicitud del escenario de prueba.")
    sol.refresh_from_db()
    if sol.estado == E.ENVIADA:
        pagos.revisar_solicitud(u["finanzas"], sol, "aceptada", "Soportes completos.")
        sol.refresh_from_db()
    if sol.estado == E.ACEPTADA:
        pagos.remitir_a_fiduciaria(u["comite"], sol, f"ST-FIPASAHEM/{sol.pk:03d}/{ANIO}", "Con la instrucción del Comité.")
        return [*hechas, f"{exp.folio}: primera ministración remitida a la Fiduciaria (lista para emitir cheque)"]
    return hechas


def _comprobacion(u, exp):
    """Registra únicamente el entregable final del programa (en CC: aviso de término e informe final FO-PB-509-A) sin
    verificar ni cerrar todavía."""
    from ejecucion import comprobaciones

    from .demo import archivo_demo

    clave, deleg, hoy = exp.programa.clave, _ventanilla(u, exp), timezone.localdate()
    if exp.estado.clave in SIN_CIERRE or not getattr(getattr(exp, "contrato", None), "firmado", False):
        return []
    if clave == "PEG":
        if exp.comprobaciones.filter(tipo="evidencia_informe_nucleo").exists():
            return []
        comprobaciones.registrar_envio(
            deleg, exp, "evidencia_informe_nucleo",
            archivo=archivo_demo(f"evidencia_informe_nucleo_{exp.folio}.pdf", "Evidencia de informe al núcleo", exp),
            descripcion="Evidencia de informe anual de actividades al núcleo agrario (escenario de prueba).")
        return [f"{exp.folio}: evidencia de informe al núcleo agrario registrada"]
    sin_rec = _sin_recurso(exp) and exp.estado.clave in (
        "planta_entregada", "en_ejecucion", "comprobacion_enviada", "verificada", "concluida",
    )
    if not sin_rec and not exp.solicitudes_pago.filter(ministracion=1, estado="pagada").exists():
        return []
    tipos_disponibles = [t["clave"] for t in comprobaciones.tipos_de_envio(exp)]
    hechas = []
    if clave == "CC":
        objetivos = [t for t in ("aviso_termino", "informe_final") if t in tipos_disponibles]
        for tipo in objetivos:
            if not exp.comprobaciones.filter(tipo=tipo).exists():
                etiqueta = "Informe final FO-PB-509-A" if tipo == "informe_final" else "Aviso de término"
                comprobaciones.registrar_envio(
                    deleg, _recargar(exp), tipo, archivo_demo(f"{tipo}_{exp.folio}.pdf", etiqueta, exp),
                    descripcion=f"{etiqueta} del escenario de prueba.",
                    fecha_hecho=hoy if tipo == "aviso_termino" else None)
                hechas.append(f"{exp.folio}: {etiqueta.lower()} registrado")
        return hechas
    if exp.comprobaciones.filter(tipo__in=ENTREGAS).exists():
        return []
    tipo = next((t for t in ENTREGAS if t in tipos_disponibles), None)
    if tipo is None:
        raise ValidationError("El programa no tiene una entrega con la que se comprueben las actividades.")
    comprobaciones.registrar_envio(
        deleg, exp, tipo, archivo_demo(f"{tipo}_{exp.folio}.pdf", tipo, exp),
        descripcion="Entrega del escenario de prueba.", fecha_hecho=hoy if tipo == "aviso_termino" else None)
    return [f"{exp.folio}: entrega «{tipo}» registrada"]


def _verificada(u, exp):
    """Completa la verificación en campo (o revisión documental en MFS) sin pagar M2 ni cerrar."""
    from ejecucion import verificacion
    from nucleo import montos

    from .demo import archivo_demo

    clave, deleg, hoy = exp.programa.clave, _ventanilla(u, exp), timezone.localdate()
    if clave == "PEG" or exp.estado.clave in SIN_CIERRE:
        return []
    sin_rec = _sin_recurso(exp) and exp.estado.clave in (
        "planta_entregada", "en_ejecucion", "comprobacion_enviada", "verificada", "concluida",
    )
    if not sin_rec and not exp.solicitudes_pago.filter(ministracion=1, estado="pagada").exists():
        return []
    v = verificacion.vigente(exp)
    if v is not None:
        if v.resultado == "incumplimiento" and not (v.datos or {}).get("aprobada_por_comite"):
            raise ValidationError("La verificación registró un incumplimiento: lo atiende el seguimiento de incumplimientos.")
        return []
    hechas = _comprobacion(u, exp)
    exp = _recargar(exp)
    cfg, monto = verificacion.config(exp), montos.monto_si_aprobado(exp)
    visita = not verificacion.motivo_sin_visita(exp)
    verificacion.registrar_verificacion(
        deleg if visita else _direccion(u, clave), exp, verificacion.documentos(exp)[0][0],
        archivo_demo(f"verificacion_{exp.folio}.pdf", "Verificación", exp), fecha_visita=hoy if visita else None,
        superficie_verificada=monto.superficie_ha if (cfg.get("superficie") and monto is not None and monto.por_hectarea) else None,
        sobrevivencia="85" if cfg.get("sobrevivencia") else None, observaciones="Verificación del escenario de prueba.")
    hechas.append(f"{exp.folio}: verificación registrada")
    return hechas


# W-82 · Cuántos casos debe tener cada final del ejercicio después de ``cierre_variado``. Se agregan solo los que faltan, así
# que se puede correr varias veces y respeta lo hecho a mano. ``no_factible`` alterna dictamen técnico y jurídico.
CASOS_CIERRE_VARIADO = {
    "ejercicio_cerrado": 3,     # cumplieron y concluyeron (en PEG, doce reportes y cuatro depósitos verificados)
    "en_devolucion": 2,         # incumplieron: requerimiento de devolución emitido, saldo por cobrar
    "reintegrada": 2,           # incumplieron y ya devolvieron el recurso, con su comprobante
    "lista_espera": 2,          # factibles sin recurso en el ejercicio
    "no_factible": 2,           # no aptos: uno por dictamen técnico y otro por jurídico
    "faltantes": 1,             # la solicitud no completó sus documentos
}


def _agregar_folios(clave, cuantas, destino):
    folios = []
    while cuantas > 0:
        lote = min(cuantas, 10)
        agregados, _ = agregar(clave, cuantas=lote, destino=destino)
        folios += [str(item).split(" · ", 1)[0].strip() for item in agregados]
        cuantas -= lote
    return folios


def _cierre_variado(u, clave):
    """W-79 y W-82 · Puebla el cierre del ejercicio con varios casos de cada final para la demostración ante el cliente,
    según ``CASOS_CIERRE_VARIADO``: concluidos en ``ejercicio_cerrado`` (en PEG con 12 reportes y 4 depósitos
    verificados), incumplimientos con devolución por cobrar (``en_devolucion``) y ya reintegrados (``reintegrada``, con
    comprobante en la carpeta 08), lista de espera, no factibles (técnico y jurídico) y documentación incompleta. Así todas
    las cifras de Análisis del ejercicio (aprobados, espera, incumplimientos, deudoras, saldo exigible, reintegrado,
    liberado y tasas) tienen datos. Es idempotente: solo agrega los casos que falten para llegar a cada cifra.
    """
    from dictamen import seguimiento as dictamen_seguimiento
    from seguimiento import incumplimientos, reasignacion
    from seguimiento.models import CuentaReintegro

    from .demo import archivo_demo

    ej = _ejercicio(clave)
    direccion = _direccion(u, clave)
    hechas = []

    def falta(estado):
        return max(0, CASOS_CIERRE_VARIADO[estado] - Expediente.objects.filter(ejercicio=ej, estado__clave=estado).count())

    falta_dev, falta_reint, falta_espera = falta("en_devolucion"), falta("reintegrada"), falta("lista_espera")
    falta_cerr, falta_rech, falta_docs = falta("ejercicio_cerrado"), falta("no_factible"), falta("faltantes")

    cuantos_factibles = falta_dev + falta_reint + falta_espera + falta_cerr
    folios_factibles = _agregar_folios(clave, cuantos_factibles, FACTIBLE) if cuantos_factibles else []
    if falta_rech:
        primero_juridico = falta_rech < CASOS_CIERRE_VARIADO["no_factible"]   # ya hay uno (el técnico del escenario)
        for i in range(falta_rech):
            _agregar_folios(clave, 1, JURIDICO_NO if (i + primero_juridico) % 2 else TECNICO_NO)
    if falta_docs:
        _agregar_folios(clave, falta_docs, FALTANTES)
        hechas.append(f"{clave}: {falta_docs} solicitud(es) con documentación incompleta")

    if cuantos_factibles or falta_rech:
        hechas += _comite(u, clave, en_espera=CASOS_CIERRE_VARIADO["lista_espera"] if falta_espera else False)
        hechas += _publicar(u, clave)

    if not CuentaReintegro.objects.filter(programa=ej.programa, vigente=True).exists():
        incumplimientos.registrar_cuenta(
            u["finanzas"], ej.programa, "Protectora de Bosques del Estado de México (PROBOSQUE)",
            "Banco del Estado de México", f"CLABE-REINT-{clave}-202600001", f"REINT-{clave}-2026",
            "Cuenta bancaria para reintegros (escenario de demostración).",
        )

    def _procesar_incumplimiento(exp, *, comprobar_reintegro=False):
        for paso_fn in (_notificar, _contrato, _firma, _planta, _pago):
            paso_fn(u, _recargar(exp))
        exp = _recargar(exp)
        disponibles = dict(reasignacion.tipos_propuesta(exp))
        tipo_prop = next(
            (t for t in ("cancelacion", "baja_reportes", "baja_cheque", "desistimiento") if t in disponibles),
            None,
        )
        if tipo_prop is None:
            return
        prop = reasignacion.proponer(
            direccion, exp, tipo_prop,
            "Incumplimiento de obligaciones comprometidas (escenario de demostración para cierre).",
        )
        sesion = _sesion_de_seguimiento(u, exp.ejercicio, f"Cancelación por incumplimiento · {exp.folio}")
        acuerdo = reasignacion.llevar_a_sesion(u["comite"], prop, sesion, True)
        quien = next(usr for usr in u.values() if usr.unidad_id == acuerdo.unidad_responsable_id)
        dictamen_seguimiento.cumplir(quien, acuerdo, "Acuerdo ejecutado en escenario de cierre.")
        exp = _recargar(exp)
        req = exp.requerimientos.order_by("-id").first()
        if req is None:
            return
        if incumplimientos.planta_aplica(exp):
            incumplimientos.emitir_requerimiento(
                u["juridica"], req, plantas=200, precio_planta="6.50",
                fuente_precio="Listado de precios de planta de demostración 2026",
            )
        else:
            incumplimientos.emitir_requerimiento(u["juridica"], req)
        req.refresh_from_db()
        if comprobar_reintegro:
            incumplimientos.comprobar_deposito(
                u["finanzas"], req, timezone.localdate(), req.monto_total,
                f"REINT-{exp.folio}",
                archivo_demo(f"reintegro_{exp.folio}.pdf", "Comprobante de depósito de reintegro", exp),
            )
            hechas.append(f"{exp.folio}: incumplimiento con reintegro comprobado (${req.monto_total:,.2f})")
        else:
            hechas.append(f"{exp.folio}: requerimiento de devolución emitido (${req.monto_total:,.2f} por cobrar)")

    aprobados_nuevos = list(
        Expediente.objects.filter(folio__in=folios_factibles, estado__clave="publicada").order_by("id")
    )
    for _ in range(falta_dev):
        if aprobados_nuevos:
            _procesar_incumplimiento(aprobados_nuevos.pop(0), comprobar_reintegro=False)
    for _ in range(falta_reint):
        if aprobados_nuevos:
            _procesar_incumplimiento(aprobados_nuevos.pop(0), comprobar_reintegro=True)
    for exp in aprobados_nuevos[:falta_cerr]:      # cumplen: recorren el trámite completo hasta el cierre
        for paso_fn in (_notificar, _contrato, _firma, _planta, _pago, _cerrar):
            hechas += paso_fn(u, _recargar(exp))

    hechas += _cierre_ejercicio(u, clave)
    return hechas


def _cierre_ejercicio(u, clave):
    """Publica el padrón del ejercicio y envía el informe anual al Comité si aún no se han emitido."""
    from seguimiento import cierre

    ejercicio = _ejercicio(clave)
    direccion = _direccion(u, clave)
    hechas = []
    if hasattr(cierre, "publicar_padron"):
        try:
            padron = cierre.publicar_padron(direccion, ejercicio)
            hechas.append(f"{clave}: padrón de beneficiarios publicado ({getattr(padron, 'folio', 'listo')})")
        except ValidationError:
            pass
    if hasattr(cierre, "enviar_informe"):
        try:
            inf = cierre.enviar_informe(direccion, ejercicio)
            hechas.append(f"{clave}: informe anual de ejecución enviado al Comité ({getattr(inf, 'folio', 'listo')})")
        except ValidationError:
            pass
    return hechas


def _cerrar(u, exp):
    """Lo que sigue al primer pago, hasta antes del padrón: entrega de la persona, verificación que cumple, ministraciones
    restantes si las hay y cierre del expediente. También atiende los casos sin recurso monetario (plantaciones navideñas
    de PS, con planta ya entregada). En PEG recorre los reportes mensuales, acuses y pagos verificados disponibles hasta
    cerrar el ejercicio. Retoma lo que ya se hizo en pantalla. Una verificación con incumplimiento no se cierra sola: la
    atiende el seguimiento."""
    from ejecucion import verificacion
    from seguimiento import cierre

    clave = exp.programa.clave
    if clave == "PEG":
        return _cerrar_peg(u, exp)
    sin_rec = _sin_recurso(exp) and exp.estado.clave in (
        "planta_entregada", "en_ejecucion", "comprobacion_enviada", "verificada", "concluida",
    )
    if exp.estado.clave in SIN_CIERRE or (
            not sin_rec and not exp.solicitudes_pago.filter(ministracion=1, estado="pagada").exists()):
        return []
    hechas = _verificada(u, exp)
    for n in verificacion.ministraciones_pendientes(_recargar(exp)):
        hechas += _ministrar(u, _recargar(exp), n)
    exp = _recargar(exp)
    if exp.estado.clave != "ejercicio_cerrado":
        cierre.cerrar_expediente(_direccion(u, clave), exp)
        hechas.append(f"{exp.folio}: expediente cerrado")
    return hechas


PASOS = {
    "visita": _visita,
    "validada": _validar,
    "dictaminada": _dictaminar,
    "notificada": _notificar,
    "contrato": _contrato,
    "firmada": _firma,
    "vale_emitido": _vale_emitido,
    "planta": _planta,
    "m1_reportes": lambda u, exp: _peg_reportes_ministracion(u, exp, 1),
    "m1_pagada_sin_acuse": _peg_pagada_sin_acuse,
    "m1_remitida": _psa_m1_remitida,
    "pagada": _pago,
    "m2_reportes": lambda u, exp: _peg_reportes_ministracion(u, exp, 2),
    "m2_pagada": lambda u, exp: _peg_ministrar_n(u, exp, 2),
    "m3_reportes": lambda u, exp: _peg_reportes_ministracion(u, exp, 3),
    "m3_pagada": lambda u, exp: _peg_ministrar_n(u, exp, 3),
    "m4_reportes": lambda u, exp: _peg_reportes_ministracion(u, exp, 4),
    "m4_pagada": lambda u, exp: _peg_ministrar_n(u, exp, 4),
    "comprobacion": _comprobacion,
    "verificada": _verificada,
    "cerrada": _cerrar,
}

_BASE_FIRMADA = ("visita", "validada", "dictaminada", "comite", "publicada", "notificada", "contrato", "firmada")
RUTAS_GRANULARES = {
    "vale_emitido": (*_BASE_FIRMADA, "vale_emitido"),
    "m1_reportes": (*_BASE_FIRMADA, "m1_reportes"),
    "m1_pagada_sin_acuse": (*_BASE_FIRMADA, "m1_reportes", "m1_pagada_sin_acuse"),
    "m1_remitida": (*_BASE_FIRMADA, "m1_remitida"),
    "m2_reportes": (*_BASE_FIRMADA, "planta", "pagada", "m2_reportes"),
    "m2_pagada": (*_BASE_FIRMADA, "planta", "pagada", "m2_reportes", "m2_pagada"),
    "m3_reportes": (*_BASE_FIRMADA, "planta", "pagada", "m2_reportes", "m2_pagada", "m3_reportes"),
    "m3_pagada": (*_BASE_FIRMADA, "planta", "pagada", "m2_reportes", "m2_pagada", "m3_reportes", "m3_pagada"),
    "m4_reportes": (*_BASE_FIRMADA, "planta", "pagada", "m2_reportes", "m2_pagada", "m3_reportes", "m3_pagada", "m4_reportes"),
    "m4_pagada": (*_BASE_FIRMADA, "planta", "pagada", "m2_reportes", "m2_pagada", "m3_reportes", "m3_pagada", "m4_reportes", "m4_pagada"),
    "comprobacion": (*_BASE_FIRMADA, "planta", "pagada", "comprobacion"),
    "verificada": (*_BASE_FIRMADA, "planta", "pagada", "comprobacion", "verificada"),
    "cierre_ejercicio": (*ETAPAS, "cierre_ejercicio"),
    "cierre_variado": (*ETAPAS, "cierre_variado"),
}
DETENIDOS = ("no_factible", "desechada", "lista_espera", "faltantes", "validada", "enviada_direccion", "recibida", "baja",
             "cancelada", "suspendida", "sin_firma_en_plazo")


class Avance(NamedTuple):
    hechas: list
    detenidas: list       # [(folio, programa, persona, perfil, estado)] que por su estado no siguen
    problemas: list       # ["folio (etapa): motivo"] de los pasos que no se pudieron hacer


def _intentar(problemas, quien, paso, *args):
    """Hace un paso en su propio punto de guardado: si las reglas no lo permiten, lo anota y deja seguir a las demás."""
    for intento in range(3):
        try:
            with transaction.atomic():
                return paso(*args)
        except ValidationError as e:
            problemas.append(f"{quien}: {'; '.join(e.messages)}")
        except DatabaseError as e:      # con varios programas a la vez, dos pasos pueden esperar el mismo contador
            if "deadlock" in str(e).lower() and intento < 2:
                continue
            problemas.append(f"{quien}: no se pudo hacer ({type(e).__name__}: {e})")
        except Exception as e:  # noqa: BLE001 — un expediente con un dato inesperado no debe detener a los demás
            problemas.append(f"{quien}: no se pudo hacer ({type(e).__name__}: {e})")
        return None


def avanzar(hasta, programas=None):
    """Lleva las solicitudes del escenario hasta ``hasta`` y devuelve un ``Avance``.

    La sesión del Comité y la publicación son de todo el listado, así que incluyen a las solicitudes que se tramitan a mano;
    los demás pasos solo mueven las del escenario. Cada paso mira el estado actual del expediente: si algo se hizo en
    pantalla (una firma, un oficio, un rechazo, una baja) lo respeta y sigue desde ahí. Si un expediente no puede avanzar,
    se anota el motivo y los demás siguen. Se puede repetir: lo que ya se hizo se omite."""
    if hasta not in ETAPAS_ACEPTADAS:
        raise ValidationError(f"Etapa no reconocida: {hasta}. Son {', '.join(ETAPAS_ACEPTADAS)}.")
    if not cargado():
        raise ValidationError("Primero cargue el escenario (escenario_prueba cargar --programa CLAVE).")
    if programas is None:
        elegidos = [c for c in PROGRAMAS if cargado(c)]
    else:
        elegidos = _normalizar_programas(programas)
        faltan = [c for c in elegidos if not cargado(c)]
        if faltan:
            raise ValidationError(
                f"Primero cargue el escenario de {', '.join(faltan)} "
                f"(escenario_prueba cargar --programa {faltan[0]})."
            )
    secuencia = RUTAS_GRANULARES[hasta] if hasta in RUTAS_GRANULARES else ETAPAS[:ETAPAS.index(hasta) + 1]
    u, hechas, problemas = _usuarios(), [], []
    for clave in elegidos:
        fallidos = set()
        for etapa in secuencia:
            if etapa in ("comite", "publicada", "cierre_ejercicio", "cierre_variado"):
                fn = {
                    "comite": _comite,
                    "publicada": _publicar,
                    "cierre_ejercicio": _cierre_ejercicio,
                    "cierre_variado": _cierre_variado,
                }[etapa]
                hechas += _intentar(problemas, f"{clave}, {etapa}", fn, u, clave) or []
                continue
            for exp in expedientes(clave):
                if exp.pk in fallidos:
                    continue
                r = _intentar(problemas, f"{exp.folio} ({etapa})", PASOS[etapa], u, _recargar(exp))
                if r is None:
                    fallidos.add(exp.pk)
                elif etapa == "validada" and hasta != "validada" and _recargar(exp).estado.clave == "faltantes":
                    # W-77: si se pide una etapa posterior de un jalón, el caso con faltante entrega su otra copia y se
                    # valida en la misma corrida, para llegar con los demás (antes se quedaba sin dictámenes).
                    hechas += r
                    r = _intentar(problemas, f"{exp.folio} ({etapa})", PASOS[etapa], u, _recargar(exp))
                    if r is None:
                        fallidos.add(exp.pk)
                hechas += r or []
    tarde = hasta in RUTAS_GRANULARES or ETAPAS.index(hasta) > ETAPAS.index("dictaminada")
    return Avance(hechas, [r for e, r in zip(expedientes(elegidos), resumen(elegidos))
                           if (tarde or not es_inicio(e)) and (e.estado.clave in DETENIDOS or (
                               hasta in ("pagada", "cerrada", "comprobacion", "verificada", "cierre_ejercicio", "cierre_variado")
                               and e.estado.clave == "planta_entregada" and _sin_recurso(e)))],
                  problemas)


# ----------------------------------------------------------------------------- solicitudes adicionales
NOMBRES_EXTRA = (("Adela", "M"), ("Benito", "H"), ("Carmen", "M"), ("Domingo", "H"), ("Esther", "M"), ("Fausto", "H"),
                 ("Gloria", "M"), ("Héctor", "H"), ("Irene", "M"), ("Julián", "H"), ("Leticia", "M"), ("Moisés", "H"))
APELLIDOS_EXTRA = ("Albarrán", "Benítez", "Camacho", "Escobar", "Fuentes", "Hinojosa", "Jardón", "Lara", "Mejía", "Nava",
                   "Olmos", "Pichardo", "Quiroz", "Reza", "Salinas", "Trujillo", "Urbina", "Valdés")
PERFIL_EXTRA = "Adicional"
MOTIVOS_EXTRA = {
    TECNICO_NO: "No cumple un criterio técnico de elegibilidad de las Reglas de Operación (solicitud adicional de prueba).",
    JURIDICO_NO: "El documento de propiedad no está vigente: no se acredita la legal posesión del predio.",
}
DESTINOS_EXTRA = (FACTIBLE, TECNICO_NO, JURIDICO_NO, VALIDADA, FALTANTES)


def _persona_extra(k):
    nombre, sexo = NOMBRES_EXTRA[k % len(NOMBRES_EXTRA)]
    ap1 = APELLIDOS_EXTRA[k % len(APELLIDOS_EXTRA)]
    ap2 = APELLIDOS_EXTRA[(7 * k + 3) % len(APELLIDOS_EXTRA)]
    return (nombre, ap1, ap2, f"19{60 + k % 35}-{1 + k % 12:02d}-{1 + k % 27:02d}", sexo)


def _solicitud_extra(clave, destino, k):
    """Otra solicitud válida con los datos de una factible del programa (la de persona física, si la hay), con persona,
    predio y, en los núcleos agrarios, núcleo propios, para que las reglas de una plaza por núcleo y de solicitudes repetidas
    no la detengan."""
    from dataclasses import replace

    factibles = [s for s in SOLICITUDES[clave] if s.destino == FACTIBLE]
    base = next((s for s in factibles if s.tipo == "fisica"), factibles[0])
    persona = _persona_extra(k)
    cambios = {"persona": persona, "destino": destino, "motivo": MOTIVOS_EXTRA.get(destino, ""),
               "predio": f"Predio {persona[1]} {k}", "perfil": f"{PERFIL_EXTRA} ({base.perfil.lower()})",
               "grupos": ("ninguno",)}
    if destino == JURIDICO_NO and base.propiedad == "escritura":
        cambios["propiedad"] = "constancia_posesion"
    if base.organizacion:
        cambios["organizacion"] = f"{base.organizacion.split()[0]} Loma de {persona[1]} {k}"
        cambios["predio"] = cambios["organizacion"] if base.guardabosque else cambios["predio"]
    if base.guardabosque:
        cambios["guardabosque"] = _persona_extra(k + 997)
    return replace(base, **cambios)


def agregar(programa, cuantas=2, destino=FACTIBLE):
    """Registra ``cuantas`` solicitudes más del programa, con el mismo camino que las del escenario (ventanilla, validación y
    dictámenes con las reglas vigentes). Se puede usar en cualquier momento, también después de una sesión del Comité: las
    nuevas dictaminadas entran a la siguiente. Devuelve ``(folios, problemas)``."""
    (clave,) = _normalizar_programas(programa)
    if destino not in DESTINOS_EXTRA:
        raise ValidationError(f"Destino no reconocido: {destino}. Son {', '.join(DESTINOS_EXTRA)}.")
    cuantas = int(cuantas)
    if not 1 <= cuantas <= 10:
        raise ValidationError("Agregue de 1 a 10 solicitudes a la vez.")
    if not Usuario.objects.filter(username="comite").exists():
        preparar()
    u, ejercicio = _usuarios(), _ejercicio(clave)
    ya = Expediente.objects.filter(ejercicio=ejercicio, observaciones__startswith=f"{MARCA}. Perfil: {PERFIL_EXTRA}").count()
    folios, problemas = [], []
    k = 50 * PROGRAMAS.index(clave) + ya
    intentos = 0
    with carga():
        while len(folios) < cuantas and intentos < 3 * cuantas:
            s = _solicitud_extra(clave, destino, k)
            exp = _intentar(problemas, f"{clave} · {s.predio}", _cargar_una, u, ejercicio, s, k % 8, 50 + k % 50)
            if exp is not None:
                folios.append(f"{exp.folio} · {exp.beneficiaria.nombre} · {exp.estado.nombre}")
            k, intentos = k + 1, intentos + 1
    return folios, problemas
