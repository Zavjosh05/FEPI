"""Escenario corto para probar el Comité y lo que sigue (W-63): pocas solicitudes, una por perfil de solicitante y programa.

Sustituye a la demostración completa cuando la base se prepara con ``DEMO_ESCENARIO=por_programa`` (0 solicitudes al arrancar,
listas para cargar solo el programa elegido) o ``DEMO_ESCENARIO=corto`` (los seis programas de golpe) y se maneja con
``manage.py escenario_prueba``:

- ``preparar``: deja listos usuarios, convocatorias, antecedentes, catálogo de planta y modelos de contrato sin solicitudes
  de 2026.
- ``cargar [--programa CLAVE ...]``: registra las solicitudes de ``SOLICITUDES`` (de un programa o de varios) y las lleva
  hasta donde dice su destino. Las factibles y las rechazadas en dictamen quedan «Dictaminada», listas para el Comité.
- ``avanzar``: lleva las solicitudes del escenario hasta una etapa posterior (``ETAPAS``) para que acompañen a la que una
  persona tramita a mano. Cada paso usa el servicio del sistema con el usuario que le toca, en la fecha y hora reales: una
  solicitud no factible, desechada o en lista de espera se queda donde está.

Todas las personas, predios y documentos son ficticios.
"""
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from . import reloj
from .demo_calendario import carga, cuando, fecha_corte, habil, habil_antes
from .models import Ejercicio, Expediente, Municipio, Plazo, TipoUnidad, Unidad, Usuario

MARCA = "Escenario de prueba"
ANIO = 2026
LIMITE_DE_PRUEBA = date(ANIO, 12, 31)
PROGRAMAS = ("CC", "MFS", "PS", "RHF", "PSA", "PEG")
ETAPAS = ("comite", "publicada", "notificada", "contrato", "firmada", "planta", "pagada", "cerrada")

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
    from .curp import _limpiar_palabra, calcular_digito_verificador, iniciales_esperadas

    def consonante(texto):
        palabra = _limpiar_palabra(texto.split()[0])
        return next((c for c in palabra[1:] if c not in "AEIOUÑ"), "X")

    anio, mes, dia = nacimiento.split("-")
    base = (iniciales_esperadas(nombre, ap1, ap2) + anio[2:] + mes + dia + sexo + "MC"
            + consonante(ap1) + consonante(ap2) + consonante(nombre) + ("A" if int(anio) >= 2000 else "0"))
    return base + str(calcular_digito_verificador(base))


def _correo(nombre, apellido):
    limpio = f"{nombre.split()[0]}.{apellido}".lower().translate(str.maketrans("áéíóúüñ", "aeiouun"))
    return f"{limpio}@example.com"


def _comisariado(s, n):
    """Presidencia (la persona de la solicitud), secretaría y tesorería del Comisariado."""
    otras = {"secretario": ("Amalia", "Nieto", "Franco", f"19{60 + n % 30}-05-11", "M"),
             "tesorero": ("Rogelio", "Campos", "Duarte", f"19{61 + n % 30}-08-19", "H")}
    datos = {}
    for cargo, p in {"presidente": s.persona, **otras}.items():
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
    if s.modalidad in DESGLOSE:
        extra[DESGLOSE[s.modalidad]] = str(s.ha)
    if clave == "CC":
        extra["anio_establecimiento"] = "2019"
    elif clave == "PS":
        predio["otro_programa_apoyo"] = "no"
        if s.modalidad == "mantenimiento_navidenas":
            extra["ps_navidenas_anio"] = "2021"
    elif clave == "PSA":
        extra.update(psa_fondos_concurrentes="no", asesoria_tecnica="probosque")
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
    return predio, extra


def _datos_solicitud(clave, s, n):
    """Lo que la ventanilla captura en la Solicitud Única y en el FO-PB-502."""
    from recepcion import formularios_dinamicos as fd

    cfg = fd.config_programa(clave)
    quien = s.guardabosque or s.persona
    nombre, ap1, ap2, nacimiento, sexo = quien
    curp = curp_ficticia(*quien)
    cp, colonia = _codigo_postal(s.municipio)
    domicilio = {"dom_calle": "Calle Morelos", "dom_num_ext": str(10 + n), "dom_entre_calle": "Hidalgo",
                 "dom_y_calle": "Juárez", "dom_referencia": "Frente a la plaza principal", "dom_colonia": colonia, "dom_cp": cp,
                 "dom_localidad": s.municipio, "dom_municipio": s.municipio, "dom_entidad": "Estado de México"}
    f502 = {"fecha_nacimiento": nacimiento, "sexo": sexo, "entidad_nacimiento": "MC", "correo": _correo(nombre, ap1),
            **domicilio}
    if clave != "PEG":
        f502.update({"nombres": nombre, "primer_apellido": ap1, "segundo_apellido": ap2, "estado_civil": "casado",
                     "grado_estudios": "bachillerato", "nacionalidad": "Mexicana", "tipo_identificacion": "INE",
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
        segunda = ("Amalia", "Nieto", "Franco") if nucleo else ("Julio", ap1, ap2)
        datos["segunda_beneficiaria"] = {"nombre": segunda[0], "primer_apellido": segunda[1],
                                         "segundo_apellido": segunda[2], "curp": "",
                                         "cargo_comisariado": "secretario" if nucleo else ""}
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
        localidad=s.municipio, tipo_persona=ejercicio.tipos_persona.get(clave=s.tipo),
        modalidad=ejercicio.modalidades.get(clave=s.modalidad),
        solicitante_nombre=completo if fisica else s.organizacion,
        solicitante_tipo=s.tipo if s.tipo in ("fisica", "juridica_colectiva", "nucleo_agrario") else "juridica_colectiva",
        superficie_solicitada_ha=Decimal(str(s.ha)) if s.ha is not None else None,
        curp=curp if fisica else "", rfc=f"{curp[:10]}A{n % 10}1" if fisica else "",
        telefono=f"72255{n:05d}", correo=_correo(nombre, ap1),
        representante="" if fisica else completo, con_representante_legal=not fisica and clave != "PEG",
        datos_solicitud=_datos_solicitud(clave, s, n), validar_formato_estricto=True,   # completa, como en la ventanilla
        observaciones=f"{MARCA}. Perfil: {s.perfil}.",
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
            for d in ((0, 0), (1500, 900), (-1500, -900), (1500, -1500), (-1800, 1500), (2600, 0), (0, 2600)):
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
                           verificacion_revisada(exp))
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


@transaction.atomic
def abrir_plazos():
    """Mueve al cierre del ejercicio la fecha límite para concluir las actividades (CC 13-nov, PS 30-sep y RHF 30-sep y 30-oct),
    para que el aviso de término, el informe y la verificación no nazcan vencidos al probar en diciembre. De ella se calcula
    el plazo de entrega. Solo cambia la base de prueba: ``reglas/*.json`` conserva la oficial, que se vuelve a cargar en cada
    arranque y aquí se ajusta de nuevo. Devuelve los plazos movidos."""
    movidos = []
    for p in Plazo.objects.filter(ejercicio__anio=ANIO, clave__startswith="fecha_limite_conclusion_actividades",
                                  fecha_fin__lt=LIMITE_DE_PRUEBA).select_related("ejercicio__programa"):
        movidos.append(f"{p.ejercicio.programa.clave}: conclusión de actividades, del {p.fecha_fin:%d/%m/%Y} al "
                       f"{LIMITE_DE_PRUEBA:%d/%m/%Y}")
        p.datos = {**(p.datos or {}), "fecha_oficial": p.fecha_fin.isoformat()}
        p.fecha_fin = LIMITE_DE_PRUEBA
        p.save(update_fields=["fecha_fin", "datos"])
    return movidos


def preparar():
    """Deja listos usuarios, convocatorias, antecedentes, catálogo de planta y modelos de contrato sin solicitudes de 2026."""
    from contrato import planta
    from convocatorias.demo import cargar_convocatorias_demo
    from recepcion.demo_antecedentes import cargar_antecedentes_demo

    from .demo import crear_usuarios

    crear_usuarios()
    abrir_plazos()
    with carga():
        cargar_convocatorias_demo()
        cargar_antecedentes_demo()
        with _paso("2026-06-01", 9):
            planta.cargar_catalogo()
        u = _usuarios()
        _modelos_de_contrato(u)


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


# ----------------------------------------------------------------------------- avanzar
def _recargar(exp):
    """El expediente leído de nuevo: un paso anterior pudo dejar relaciones en memoria."""
    return Expediente.objects.select_related("ejercicio__programa", "estado", "solicitante", "predio", "modalidad",
                                             "delegacion", "tipo_persona").get(pk=exp.pk)


def _ventanilla(u, exp):
    return next(x for x in u.values() if x.unidad_id == exp.delegacion_id and x.tipo_unidad == TipoUnidad.DELEGACION
                and x.username.startswith("del_"))


def _comite(u, clave, en_espera=True):
    """Sesión inmediata de demostración con todas las dictaminadas del programa (también la tramitada a mano). La última
    factible del escenario queda en lista de espera, como cuando el recurso no alcanza."""
    from dictamen import aprobacion, sesiones
    from dictamen.models import ResultadoListado, TipoSesion

    ejercicio, st = _ejercicio(clave), u["comite"]
    if not Expediente.objects.filter(ejercicio=ejercicio, estado__clave="dictaminada").exists():
        return []
    sesion = sesiones.crear_sesion(
        st, ejercicio, TipoSesion.APROBACION, None, "Sala de juntas de PROBOSQUE, Metepec",
        "Lista de asistencia y declaración de quórum\nPresentación del listado preliminar\nAprobación de los listados\n"
        "Autorización de la publicación de resultados", inmediata=True)
    sesiones.preparar_inmediata(st, sesion)
    beneficiarias = sesion.resoluciones.filter(resultado=ResultadoListado.BENEFICIARIA).order_by("orden")
    if not beneficiarias:
        raise ValidationError(f"{clave}: la sesión {sesion.numero} no tiene solicitudes factibles programadas.")
    propias = [r for r in beneficiarias if r.expediente.observaciones.startswith(MARCA)]
    espera = sesion.resoluciones.filter(resultado=ResultadoListado.LISTA_ESPERA).exists()
    if en_espera and not espera and len(propias) > 1:
        aprobacion.ajustar(st, propias[-1], ResultadoListado.LISTA_ESPERA, 1,
                           "El recurso del ejercicio no alcanza para esta solicitud.")
    integrantes = [x["clave"] for x in sesiones.integrantes_sesion(sesion)]
    con_voto = any(x["voto"] for x in sesiones.integrantes_sesion(sesion))
    aprobacion.registrar_acta(
        st, sesion, True, "Acta del escenario de prueba.",
        asistentes=integrantes if con_voto else "Integrantes del Comité Técnico", quorum_verificado=True,
        votacion={"sentido": "unanimidad"})
    return [f"{clave}: sesión {sesion.numero} con acta"]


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
        contratos.elaborar_contrato(direccion, exp, contratos.modelos_elegibles(exp)[0])
        exp = _recargar(exp)
    if exp.estado.clave != "contrato_elaborado":
        return []
    contratos.enviar_a_delegacion(direccion, exp.contrato)
    return [f"{exp.folio}: contrato elaborado y enviado a la Delegación"]


def _firma(u, exp):
    from contrato import firma

    from .demo import archivo_demo

    if exp.estado.clave != "contrato_en_delegacion":
        return []
    rfn = firma.rfn_de_solicitud(exp) or "RFN-DEMO"
    elementos = {e["clave"]: {"archivo": archivo_demo(f"{e['clave']}.pdf", e.get("nombre") or e["clave"], exp),
                              "dato": rfn if e.get("dato") else ""} for e in firma.formalizacion_propia(exp)["elementos"]}
    firma.registrar_firma(
        _ventanilla(u, exp), exp, None, "persona", exp.solicitante.nombre,
        archivo_demo(f"contrato_firmado_{exp.folio}.pdf", exp=exp), [p["clave"] for p in firma.puntos_de_verificacion(exp)],
        elementos, "Firmó en la Delegación (escenario de prueba).")
    return [f"{exp.folio}: contrato firmado"]


def _planta(u, exp):
    from contrato import planta
    from contrato.models import Especie

    if exp.estado.clave != "contratada" or not planta.situacion_para_emitir(exp)["puede"]:
        return []
    vivero = Unidad.objects.filter(tipo=TipoUnidad.VIVERO, usuarios__isnull=False).first()
    especie = Especie.objects.get(nombre="Pino patula")
    total = planta.propuesta(exp)["total"] or 900
    vale = planta.emitir_vale(_ventanilla(u, exp), exp, vivero, [(especie, total)])
    planta.registrar_salida(u["vivero"], vale, especie, total)
    return [f"{exp.folio}: Vale de Planta {vale.folio} surtido ({total} piezas)"]


def _validar_reportes(u, exp):
    """PEG: reporte del primer periodo, su evaluación y la validación del CASPEG, que condicionan el primer depósito."""
    from dictamen import seguimiento
    from ejecucion import comprobaciones, reportes

    from .demo import archivo_demo

    direccion, deleg = u["dir_dpf"], _ventanilla(u, exp)
    for p in reportes.periodos_de_ministracion(exp, 1):
        if reportes.reporte_vigente(exp, p["clave"]) is None:
            c = comprobaciones.registrar_envio(
                deleg, exp, "reporte_mensual", archivo=archivo_demo(f"reporte_{exp.folio}.pdf", "reporte", exp),
                descripcion="Recorridos de vigilancia y brechas cortafuego.", periodo=p["clave"])
            reportes.revisar(deleg, c, "revisado", "")
            reportes.evaluar_periodo(direccion, _recargar(exp), p["clave"], "cumple")
            reportes.enviar_evaluacion(direccion, exp.ejercicio, p["clave"], expedientes=[exp])
            seguimiento.registrar_acuerdo(
                u["comite"], _sesion_de_seguimiento(u, exp.ejercicio, "Validación de la evaluación de reportes"),
                "validacion_reportes", f"Se valida la evaluación de {p['nombre']}.", [exp], periodo=p["clave"])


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


def _pago(u, exp):
    """Primera ministración: oficio, comprobante de la cuenta, solicitud, revisión y pago (en PSAHEM, cheque entregado)."""
    from pagos import solicitudes

    from .demo import archivo_demo

    clave, deleg = exp.programa.clave, _ventanilla(u, exp)
    if exp.estado.clave not in ("contratada", "planta_entregada") or exp.solicitudes_pago.exists() or _sin_recurso(exp):
        return []
    claves = {x["clave"] for x in solicitudes.soportes_requeridos(exp, 1)}
    if "oficio_delegacion" in claves:
        solicitudes.emitir_oficio(deleg, exp)
    if "comprobante_cuenta" in claves:
        solicitudes.adjuntar_comprobante(deleg, exp, archivo_demo(f"cuenta_{exp.folio}.pdf", "Estado de cuenta", exp),
                                         "Estado de cuenta bancario (escenario de prueba)")
    if clave == "PEG":
        _validar_reportes(u, exp)
    return _ministrar(u, exp, 1)


def _ministrar(u, exp, n):
    """Solicitud, revisión y pago de la ministración ``n``; en PSAHEM, con su instrucción y su cheque entregado."""
    from dictamen import seguimiento
    from pagos import cheques, pagos, solicitudes

    clave, deleg = exp.programa.clave, _ventanilla(u, exp)
    direccion, finanzas = _direccion(u, clave), u["finanzas"]
    cual = {1: "primera", 2: "segunda"}[n]
    if clave == "PSA":
        seguimiento.registrar_acuerdo(
            u["comite"], _sesion_de_seguimiento(u, exp.ejercicio, "Instrucción de pago a la Fiduciaria"),
            "instruccion_pago", f"Instruir a la Fiduciaria el pago de la {cual} ministración.", [exp],
            Unidad.objects.get(clave="FIDUCIARIA"), ministracion=n)
    sol = solicitudes.enviar_solicitud(direccion, _recargar(exp), n, "Solicitud del escenario de prueba.")
    pagos.revisar_solicitud(finanzas, sol, "aceptada", "Soportes completos.")
    if clave != "PSA":
        pagos.registrar_pago(finanzas, sol, f"DEP-{sol.pk:06d}", timezone.localdate())
        return [f"{exp.folio}: {cual} ministración pagada"]
    pagos.remitir_a_fiduciaria(u["comite"], sol, f"ST-FIPASAHEM/{sol.pk:03d}/{ANIO}", "Con la instrucción del Comité.")
    sol.refresh_from_db()
    cheque = cheques.emitir_cheque(u["fiduciaria"], sol, f"FIPASAHEM-{sol.pk:06d}")
    cheques.enviar_a_delegacion(u["fiduciaria"], cheque)
    cheques.registrar_entrega(deleg, cheque, exp.solicitante.nombre)
    return [f"{exp.folio}: cheque de la {cual} ministración entregado"]


def _cerrar(u, exp):
    """Lo que sigue al primer pago, hasta antes del padrón: entrega de la persona, verificación que cumple, segunda ministración
    si la hay y cierre del expediente. Guardabosques no entra: su ejercicio son los reportes de todo el año."""
    from ejecucion import comprobaciones, verificacion
    from nucleo import montos
    from seguimiento import cierre

    from .demo import archivo_demo

    clave, deleg, hoy = exp.programa.clave, _ventanilla(u, exp), timezone.localdate()
    if clave == "PEG" or exp.estado.clave not in ("pagada", "cheque_entregado") or verificacion.vigente(exp) is not None:
        return []
    tipos = [t["clave"] for t in comprobaciones.tipos_de_envio(exp)]
    tipo = next(t for t in ("bitacora_etf", "solicitud_auditoria_fsc", "aviso_termino", "informe_final") if t in tipos)
    comprobaciones.registrar_envio(
        deleg, exp, tipo, None if tipo == "aviso_termino" else archivo_demo(f"{tipo}_{exp.folio}.pdf", tipo, exp),
        descripcion="Entrega del escenario de prueba.", fecha_hecho=hoy if tipo == "aviso_termino" else None)
    cfg, monto = verificacion.config(exp), montos.monto_si_aprobado(exp)
    visita = not verificacion.motivo_sin_visita(exp)
    verificacion.registrar_verificacion(
        deleg if visita else _direccion(u, clave), _recargar(exp), verificacion.documentos(exp)[0][0],
        archivo_demo(f"verificacion_{exp.folio}.pdf", "Verificación", exp), fecha_visita=hoy if visita else None,
        superficie_verificada=monto.superficie_ha if cfg.get("superficie") else None,
        sobrevivencia="85" if cfg.get("sobrevivencia") else None, observaciones="Verificación del escenario de prueba.")
    hechas = [f"{exp.folio}: entrega recibida y verificada"]
    for n in verificacion.ministraciones_pendientes(_recargar(exp)):
        hechas += _ministrar(u, _recargar(exp), n)
    cierre.cerrar_expediente(_direccion(u, clave), _recargar(exp))
    return [*hechas, f"{exp.folio}: expediente cerrado"]


PASOS = {"notificada": _notificar, "contrato": _contrato, "firmada": _firma, "planta": _planta, "pagada": _pago,
         "cerrada": _cerrar}


def avanzar(hasta, programas=None):
    """Lleva las solicitudes del escenario hasta ``hasta`` y devuelve ``(hechas, sin_avance)``.

    La sesión del Comité y la publicación son de todo el listado, así que incluyen a la solicitud que se tramita a mano; los
    demás pasos solo mueven las del escenario. Se puede repetir: cada paso que ya se hizo se omite."""
    if hasta not in ETAPAS:
        raise ValidationError(f"Etapa no reconocida: {hasta}. Son {', '.join(ETAPAS)}.")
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
    u, hechas = _usuarios(), []
    for clave in elegidos:
        with transaction.atomic():
            for etapa in ETAPAS[:ETAPAS.index(hasta) + 1]:
                try:
                    if etapa == "comite":
                        hechas += _comite(u, clave)
                    elif etapa == "publicada":
                        hechas += _publicar(u, clave)
                    else:
                        for exp in expedientes(clave):
                            hechas += PASOS[etapa](u, _recargar(exp))
                except ValidationError as e:
                    raise ValidationError(f"{clave}, etapa «{etapa}»: {'; '.join(e.messages)}") from e
    detenidos = ("no_factible", "desechada", "lista_espera", "faltantes", "validada", "enviada_direccion")
    return hechas, [r for e, r in zip(expedientes(elegidos), resumen(elegidos))
                    if e.estado.clave in detenidos or (
                        hasta in ("pagada", "cerrada") and e.estado.clave == "planta_entregada" and _sin_recurso(e))]
