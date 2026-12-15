"""Guardabosques: cinco casos desde el registro (G-32). Ver la descripción de las claves en ``__init__``.

Solicita el núcleo agrario y la persona beneficiaria es la que designa su Asamblea. Son cinco núcleos distintos (una persona
por núcleo, ROP 8.1.2 k) en las tres Delegaciones, con criterios 8.1.2 marcados y sin marcar. PEG no lleva visita de campo
ni Vale de Planta: en «pagada» se completa el primer reporte mensual, su acuse, la validación del CASPEG y el primer pago
verificado (envío y recepción con acuse de depósito); en «cerrada» se recorren los reportes, acuses y pagos restantes
disponibles y se cierra el expediente (``ejercicio_cerrado`` cuando están habilitados todos los periodos del ejercicio; si
la fecha de firma limita los periodos disponibles, queda en ``pagada`` sin fallo).
"""

# Estados con que queda un caso que sigue todo el trámite, etapa por etapa (los .bat 02 a 12).
# Nota: cuando el ejercicio expone todos los periodos del año (modo piloto con 12 periodos), «cerrada» llega a
# ``ejercicio_cerrado``; mientras la firma en diciembre limite los periodos disponibles a uno solo, queda en ``pagada``.
_COMPLETO = {"visita": "recibida", "validada": "validada", "dictaminada": "dictaminada", "comite": "aprobada",
             "publicada": "publicada", "notificada": "notificada", "contrato": "contrato_en_delegacion",
             "firmada": "contratada", "planta": "contratada", "pagada": "pagada", "cerrada": "pagada"}

_VIGENCIA = {"vigencia_representacion_inicio": "2024-06-01", "vigencia_representacion_fin": "2027-05-31"}

CASOS = [
    dict(caso=1, perfil="Ejido con guardabosque mujer y cobeneficiaria", delegacion="del_amecameca",
         municipio="Tlalmanalco", predio="Ejido San Rafael", organizacion="Ejido San Rafael", tipo="nucleo_agrario",
         propiedad="carpeta_basica", modalidad="apoyo_monetario_guardabosque", ha=None,
         persona=("Bernardino", "Ocampo", "Reyes", "1964-05-02", "H"),
         comisariado={"secretario": ("Felipa", "Rosas", "Martínez", "1971-02-14", "M"),
                      "tesorero": ("Lorenzo", "Bravo", "Solano", "1968-12-01", "H")},
         guardabosque=("Graciela", "Ocampo", "Luna", "1987-03-15", "M"), calle="Calle Bosque de Agua",
         predio_extra=dict(_VIGENCIA),
         extra={"peg_criterio_sin_otro_apoyo": True, "peg_criterio_bosque_agua": True,
                "peg_registrar_cobeneficiaria": True, "peg_cobeneficiaria_nombre": "Tomás Ocampo Luna"},
         prueba=("Guardabosque mujer: el criterio g) se calcula solo con su CURP.",
                 "Criterios b) sin otro apoyo y f) Bosque de Agua marcados; los demás sin marcar.",
                 "Registra persona cobeneficiaria (casilla marcada, con nombre)."),
         estados=dict(_COMPLETO)),
    dict(caso=2, perfil="Comunidad indígena con guardabosque joven", delegacion="del_toluca", municipio="Temoaya",
         predio="Comunidad Otomí San Diego Alcalá", organizacion="Comunidad Otomí San Diego Alcalá",
         tipo="nucleo_agrario", propiedad="carpeta_basica", modalidad="apoyo_monetario_guardabosque", ha=None,
         persona=("Cándido", "Sánchez", "Bernal", "1960-10-20", "H"),
         comisariado={"secretario": ("Ofelia", "Martínez", "Cruz", "1975-07-08", "M"),
                      "tesorero": ("Isidro", "Reyes", "Álvarez", "1966-04-30", "H")},
         guardabosque=("Néstor", "Sánchez", "Florencio", "2002-01-25", "H"), calle="Domicilio conocido, barrio centro",
         predio_extra={"vigencia_representacion_inicio": "2025-01-15", "vigencia_representacion_fin": "2028-01-14"},
         extra={"peg_criterio_indigena": True, "peg_criterio_zona_critica": True},
         prueba=("Núcleo indígena: criterio a) pueblo originario marcado.",
                 "Guardabosque joven (24 años): el criterio i) se calcula solo.",
                 "Zona crítica marcada; sin cobeneficiaria."),
         estados=dict(_COMPLETO)),
    dict(caso=3, perfil="Ejido en ANP con carpeta básica en archivo", delegacion="del_toluca", municipio="Zinacantepec",
         predio="Ejido Santa María del Monte", organizacion="Ejido Santa María del Monte", tipo="nucleo_agrario",
         propiedad="carpeta_basica", modalidad="apoyo_monetario_guardabosque", ha=None,
         persona=("Gilberto", "Díaz", "Mejía", "1958-09-09", "H"),
         comisariado={"secretario": ("Rosario", "Pliego", "Ortiz", "1970-11-11", "M"),
                      "tesorero": ("Heriberto", "Morales", "Gómez", "1963-06-06", "H")},
         guardabosque=("Faustino", "Díaz", "Arriaga", "1979-08-17", "H"), calle="Camino al Nevado",
         predio_extra=dict(_VIGENCIA), archivo_probosque=("PEG-REQ-02",),
         extra={"peg_criterio_cosecha_agua": True, "peg_criterio_anp": True},
         prueba=("La carpeta básica (PEG-REQ-02) «ya obra en PROBOSQUE»: no se sube archivo.",
                 "Criterios d) cosecha de agua y e) ANP estatal marcados (4 pts el de ANP).",
                 "Guardabosque hombre de 47 años: no suma g) ni i)."),
         estados=dict(_COMPLETO)),
    dict(caso=4, perfil="Ejido con guardabosque joven mujer y faltante", delegacion="del_valle", municipio="Amanalco",
         predio="Ejido San Bartolo Amanalco", organizacion="Ejido San Bartolo Amanalco", tipo="nucleo_agrario",
         propiedad="carpeta_basica", modalidad="apoyo_monetario_guardabosque", ha=None,
         persona=("Marcelino", "Vargas", "Peñaloza", "1967-02-27", "H"),
         comisariado={"secretario": ("Leonor", "Garduño", "Vilchis", "1980-05-05", "M"),
                      "tesorero": ("Abundio", "Castro", "Mondragón", "1965-03-03", "H")},
         guardabosque=("Yesenia", "Vargas", "Quintero", "2004-06-12", "M"), calle="Calle Presa Corral de Piedra",
         predio_extra=dict(_VIGENCIA),
         extra={"peg_criterio_victima_genero": True, "peg_criterio_bosque_agua": True,
                "peg_registrar_cobeneficiaria": True, "peg_cobeneficiaria_nombre": "Rosa Quintero Vargas"},
         faltante=("PEG-REQ-10", "El certificado médico tiene más de 90 días: entregar uno reciente."),
         prueba=("Guardabosque mujer de 22 años: suma g) e i) automáticos.",
                 "Criterio h) víctima con perspectiva de género marcado.",
                 "La Dirección devuelve el certificado médico: aviso de faltantes, notificación y otra copia.",
                 "Otra Delegación: Valle de Bravo."),
         estados={**_COMPLETO, "validada": "faltantes"}),
    dict(caso=5, perfil="Comunidad sin criterios marcados", delegacion="del_amecameca", municipio="Amecameca",
         predio="Comunidad San Pedro Nexapa", organizacion="Comunidad San Pedro Nexapa", tipo="nucleo_agrario",
         propiedad="carpeta_basica", modalidad="apoyo_monetario_guardabosque", ha=None,
         persona=("Teodoro", "Galicia", "Ramos", "1961-12-24", "H"),
         comisariado={"secretario": ("Evangelina", "Ramos", "Aguilar", "1974-09-29", "M"),
                      "tesorero": ("Jacinto", "Solís", "Medina", "1969-07-07", "H")},
         guardabosque=("Lauro", "Galicia", "Nava", "1968-04-04", "H"), calle="Avenida Popocatépetl",
         predio_extra={**_VIGENCIA, "peg_clave_ran": "RAN-15-009-0421"},
         extra={},
         prueba=("Ningún criterio 8.1.2 marcado (puntaje mínimo); sin cobeneficiaria.",
                 "Captura la clave del núcleo en el RAN (campo opcional).",
                 "Guardabosque de 58 años."),
         estados=dict(_COMPLETO)),
]
