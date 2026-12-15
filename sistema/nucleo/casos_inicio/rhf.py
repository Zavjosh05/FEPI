"""Restauración Hidrológico-Forestal: cinco casos desde el registro (G-32). Ver la descripción de las claves en ``__init__``.

Las cuatro modalidades del programa (RFI Modalidad uno y dos, Bosques de Agua y Preservación de reforestaciones), dos núcleos
agrarios (ejido y comunidad) con su Comisariado, una sociedad por su representante legal y dos personas físicas, en las tres
Delegaciones. La Modalidad uno no lleva planta (ROP 7.2.1.1): no recibe Vale de Planta. Cada polígono es un solo cuadro de la
superficie solicitada, mayor que el mínimo de 0.25 ha por polígono (ROP 5 c).
"""

# Estados con que queda un caso que sigue todo el trámite, etapa por etapa (los .bat 02 a 12).
_COMPLETO = {"visita": "visita_realizada", "validada": "validada", "dictaminada": "dictaminada", "comite": "aprobada",
             "publicada": "publicada", "notificada": "notificada", "contrato": "contrato_en_delegacion",
             "firmada": "contratada", "planta": "planta_entregada", "pagada": "pagada", "cerrada": "ejercicio_cerrado"}

# Prestador de servicios forestales del catálogo (``datos/tecnicos.json``, PSF-MEX-001) que elabora el PTRFI.
_PRESTADOR = {"prestador_ptrfi": "si", "psf_nombre": "Ing. Raúl Antonio Ortega Villalobos",
              "psf_rfn": "RFN-L3-PF-V2-0145-2021"}

CASOS = [
    dict(caso=1, perfil="Ejido con Modalidad dos y prestador con RFN", delegacion="del_toluca", municipio="Xalatlaco",
         predio="Paraje Las Trancas", localidad="San Juan Tomasquillo", tipo="nucleo_agrario",
         organizacion="Ejido Agua Blanca de Xalatlaco", propiedad="carpeta_basica",
         persona=("Eleuterio", "Almazán", "Cedillo", "1963-08-14", "H"),
         comisariado={"secretario": ("Natividad", "Ordóñez", "Bobadilla", "1974-03-22", "M"),
                      "tesorero": ("Primitivo", "Zepeda", "Arellano", "1969-11-30", "H")},
         segunda=("Primitivo", "Zepeda", "Arellano", "tesorero"),
         modalidad="rfi_modalidad_dos", ha=7, desglose={"rhf_mod_dos_ha": 7}, levantado_por="prestador", extra=dict(_PRESTADOR),
         calle="Camino a la Cañada", grado_estudios="secundaria",
         prueba=("Núcleo agrario (ejido) con Comisariado completo; la segunda persona beneficiaria es el tesorero.",
                 "RFI Modalidad dos (7 ha): reforestación con Vale de Planta.",
                 "Un prestador con RFN elabora el PTRFI («Sí» y sus datos) y levanta el polígono en la visita.",
                 "Ningún grupo prioritario marcado."),
         estados=dict(_COMPLETO)),
    dict(caso=2, perfil="Comunidad indígena con Bosques de Agua", delegacion="del_amecameca", municipio="Ecatzingo",
         predio="Barranca Los Tecorrales", localidad="San Marcos Tecomaxusco", tipo="nucleo_agrario",
         organizacion="Comunidad Tecomaxusco", propiedad="carpeta_basica",
         persona=("Macrina", "Tapia", "Xolalpa", "1970-06-05", "M"),
         comisariado={"secretario": ("Rutilio", "Celis", "Pineda", "1966-01-18", "H"),
                      "tesorero": ("Clotilde", "Amaro", "Sánchez", "1978-09-09", "M")},
         segunda=("Rutilio", "Celis", "Pineda", "secretario"),
         modalidad="bosques_de_agua", ha=3, desglose={"rhf_bosques_agua_ha": 3}, grupos=("mujeres_indigenas",),
         opcionales=("RHF-REQ-07",),
         calle="Domicilio conocido, barrio Tecorrales", grado_estudios="primaria",
         prueba=("Núcleo agrario (comunidad) presidido por una mujer; la segunda persona beneficiaria es el secretario.",
                 "Bosques de Agua (3 ha) con grupo prioritario de mujeres o pueblos indígenas.",
                 "Entrega el comprobante de domicilio (RHF-REQ-07), que solo se pide si la identificación no lo trae."),
         estados=dict(_COMPLETO)),
    dict(caso=3, perfil="Sociedad con preservación de reforestaciones", delegacion="del_valle", municipio="Donato Guerra",
         predio="Loma de los Cedros", tipo="juridica_colectiva", organizacion="Reforestadora Monte Alto del Valle, S.C. de R.L.",
         persona=("Leticia", "Montiel", "Saldaña", "1981-05-27", "M"), segunda=("Arturo", "Quiroz", "Benhumea"),
         modalidad="preservacion_reforestaciones", ha=4,
         desglose={"rhf_preservacion_2024_ha": 2.5, "rhf_preservacion_2025_ha": 1.5}, representante_legal=True,
         predio_extra={"predio_certificado": "si", "tipo_certificado": "Certificado de manejo forestal sustentable"},
         calle="Carretera Donato Guerra km 7", estado_civil="soltero", grado_estudios="licenciatura",
         prueba=("Persona jurídico colectiva por su representante legal: acta constitutiva y poder (RHF-REQ-21 y 19).",
                 "Preservación de reforestaciones de dos años (2024: 2.5 ha y 2025: 1.5 ha) que suman la superficie.",
                 "Predio con certificación: se marca «Sí» y aparece el campo del tipo de certificado."),
         estados=dict(_COMPLETO)),
    dict(caso=4, perfil="Propietaria con Modalidad uno sin planta", delegacion="del_valle", municipio="Valle de Bravo",
         predio="Rancho La Peña Colorada", localidad="Avándaro", tipo="fisica", propiedad="escritura",
         persona=("Esperanza", "Domínguez", "Carbajal", "1985-02-03", "M"), segunda=("Octavio", "Domínguez", "Carbajal"),
         modalidad="rfi_modalidad_uno", ha=2.5, desglose={"rhf_mod_uno_ha": 2.5}, grupos=("mujeres_cuidadoras", "enfermedades_cronicas"),
         opcionales=("RHF-REQ-04",), extra={"prestador_ptrfi": "no"}, calle="Calle Fray Gregorio Jiménez",
         estado_civil="divorciado", grado_estudios="posgrado",
         prueba=("Persona física propietaria con escritura.",
                 "RFI Modalidad uno (2.5 ha): obras de suelo y agua sin planta; no recibe Vale de Planta.",
                 "El PTRFI no lo elabora un prestador («No»): el polígono lo levanta la Delegación.",
                 "Dos grupos prioritarios marcados y carta poder alterna opcional (RHF-REQ-04)."),
         estados={**_COMPLETO, "planta": "contratada"}),
    dict(caso=5, perfil="Usufructuario con faltante", delegacion="del_amecameca", municipio="Juchitepec",
         predio="Parcela Tlacotitla", tipo="fisica", propiedad="usufructo",
         persona=("Wenceslao", "Ruiz", "Escamilla", "1971-07-16", "H"), segunda=("Luz María", "Ruiz", "Escamilla"),
         modalidad="rfi_modalidad_dos", ha=1.5, desglose={"rhf_mod_dos_ha": 1.5}, grupos=("repatriadas",), calle="Callejón de los Magueyes",
         estado_civil="union_libre", grado_estudios="tecnico",
         faltante=("RHF-REQ-11", "El contrato de usufructo no trae la hoja de firmas: entregar el contrato completo."),
         prueba=("Persona física usufructuaria: acredita con contrato de usufructo vigente (RHF-REQ-11).",
                 "La Dirección devuelve el contrato de usufructo: aviso de faltantes, notificación y otra copia.",
                 "RFI Modalidad dos con superficie pequeña (1.5 ha); un grupo prioritario (repatriadas)."),
         estados={**_COMPLETO, "validada": "faltantes"}),
]
