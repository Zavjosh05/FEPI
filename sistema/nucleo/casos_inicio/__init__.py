"""Diez casos por programa que empiezan en el registro y que los scripts de prueba suben de etapa a la vez (G-32 y G-44).

``escenario_prueba cargar --inicio`` registra los diez casos de cada programa en la ventanilla («Solicitud recibida», con su
acuse); después cada ``avanzar --hasta ETAPA`` los lleva juntos a la etapa siguiente: visita de campo, envío y validación de la
Dirección, dictámenes, Comité, publicación, notificación, contrato, firma, planta, pago y cierre. Las guías de llenado
(``herramientas/generar_datos_prueba_programas.py``) muestran los mismos diez casos para capturarlos a mano o seguirlos.

En cada programa los casos 1 a 7 cumplen y siguen todo el trámite (G-44 agregó el 6 y el 7); el 8 cumple los dictámenes pero
el Comité lo deja en lista de espera; el 9 no es apto en el dictamen técnico y el 10 no es apto en el jurídico: esos dos
quedan «No factible» en la sesión del Comité.

Cada programa tiene su archivo (``ps.py``, ``peg.py``…) con una lista ``CASOS`` de diccionarios. Este paquete no usa Django:
el generador de las guías lo lee sin base de datos. Claves de cada caso:

- ``caso`` (1 a 10) y ``perfil``: cómo se le conoce en la bandeja y en la guía («Caso 3 · Ejido con mantenimiento»).
- ``delegacion`` (usuario de la ventanilla), ``municipio``, ``predio`` y, opcional, ``localidad``.
- ``persona``: (nombre, primer apellido, segundo apellido, nacimiento AAAA-MM-DD, sexo H/M) de la persona física, de quien
  representa a la sociedad o de quien preside el Comisariado.
- ``tipo`` (``fisica``, ``nucleo_agrario``, ``juridica_colectiva``…), ``organizacion`` (razón social o núcleo agrario) y
  ``propiedad`` (``escritura``, ``carpeta_basica``, ``constancia_posesion``, ``usufructo``, ``certificado_parcelario``).
- ``modalidad`` y ``ha`` (superficie solicitada; ``None`` en PEG). ``desglose``: {campo del formulario: ha}; si falta, toda la
  superficie va al campo de la modalidad.
- ``grupos``: claves de los grupos prioritarios marcados (``("ninguno",)`` si no se marca ninguno).
- ``extra``: datos propios del programa (criterios de PEG, cobeneficiaria…). ``predio_extra``: datos del predio (PMF vigente,
  certificación, otro apoyo…).
- ``comisariado``: {``presidente``|``secretario``|``tesorero``: (nombre, ap1, ap2, nacimiento, sexo)}; por omisión la
  presidencia es ``persona`` y las demás se inventan.
- ``segunda``: (nombre, ap1, ap2) de la segunda persona beneficiaria; en núcleos agrarios, más el cargo del Comisariado.
- ``guardabosque``: (nombre, ap1, ap2, nacimiento, sexo) de la persona designada en PEG.
- ``representante_legal``: si se solicita por representante legal (por omisión, solo las sociedades).
- ``opcionales``: requisitos condicionales que sí se entregan (por ejemplo, el comprobante de domicilio o la carta poder).
- ``archivo_probosque``: requisitos que se marcan «Ya obra en PROBOSQUE» en lugar de subir el archivo.
- ``faltante``: (requisito, observación) que la Dirección devuelve en la validación; el caso pasa por el aviso de faltantes,
  la notificación y la entrega de otra copia, y alcanza a los demás en la etapa siguiente.
- ``destino``: ``factible`` (por omisión), ``tecnico_no`` o ``juridico_no``; ``motivo`` del dictamen no favorable.
- ``lista_espera``: ``True`` si, con dictámenes favorables, el Comité la deja en lista de espera (G-44).
- ``calle``, ``estado_civil`` y ``grado_estudios`` del FO-PB-502.
- ``prueba``: qué revisa este caso (lista de frases para la guía).
- ``estados``: {etapa: clave del estado} con que queda el caso después de cada ``.bat``; lo comprueba
  ``pruebas/test_nucleo_escenario_inicio.py`` y lo muestra la guía.
- ``captura_extra``: [(sección, campo, valor)] renglones que la guía agrega a la captura del caso.

Todas las personas, predios y núcleos agrarios son ficticios.
"""
from importlib import import_module

PROGRAMAS = ("CC", "MFS", "PS", "RHF", "PSA", "PEG")
# Etapas que suben los .bat, en orden. «cargar» es el registro.
ETAPAS_INICIO = ("cargar", "visita", "validada", "dictaminada", "comite", "publicada", "notificada", "contrato", "firmada",
                 "planta", "pagada", "cerrada")
PREFIJO_PERFIL = "Caso "


def detenido_en_comite(completo, estado):
    """Estados de un caso que sigue el trámite hasta los dictámenes y desde el Comité se queda en ``estado`` (``lista_espera``
    o ``no_factible``)."""
    despues = ETAPAS_INICIO[ETAPAS_INICIO.index("comite"):]
    return {k: (estado if k in despues else v) for k, v in completo.items()}


def casos(clave):
    """Los casos del programa (lista vacía si todavía no tiene)."""
    try:
        modulo = import_module(f"{__name__}.{clave.lower()}")
    except ModuleNotFoundError:
        return []
    return list(modulo.CASOS)


def perfil_de(caso):
    """Texto con que el caso queda en las observaciones del expediente: «Caso 2 · Ejido San Pedro»."""
    return f"{PREFIJO_PERFIL}{caso['caso']} · {caso['perfil']}"


def curp_ficticia(nombre, ap1, ap2, nacimiento, sexo):
    """CURP con las iniciales, la fecha y el dígito verificador que corresponden (persona inventada)."""
    try:
        from .. import curp
    except ImportError:     # leído sin el paquete ``nucleo`` (no pasa en el sistema ni en el generador)
        import curp  # type: ignore[no-redef]

    def consonante(texto):
        palabra = curp._limpiar_palabra(texto.split()[0])
        return next((c for c in palabra[1:] if c not in "AEIOUÑ"), "X")

    anio, mes, dia = nacimiento.split("-")
    base = (curp.iniciales_esperadas(nombre, ap1, ap2) + anio[2:] + mes + dia + sexo + "MC"
            + consonante(ap1) + consonante(ap2) + consonante(nombre) + ("A" if int(anio) >= 2000 else "0"))
    return base + str(curp.calcular_digito_verificador(base))
