# Guía de prueba completa — MFS (Manejo Forestal Sustentable)

- **Formato oficial:** FO-PB-501-B + FO-PB-502
- **Ventanilla (Delegación):** usuario `del_amecameca` / contraseña `Probosque2026`
- **Instancia Ejecutora (Dirección):** usuario `dir_drff`
- **Municipio del predio:** Amecameca
- **¿Aplica RFN / Prestador externo?:** Sí
- **¿Usa polígono?:** Sí
- **Técnico sugerido:** Ing. Raúl Antonio Ortega Villalobos (RFN-L3-PF-V2-0145-2021) o técnico de Delegación

## 1. Datos de captura (Ventanilla: `/recepcion/registrar/`)

```json
{
  "tipo_persona": "nucleo_agrario",
  "modalidad": "etf_pmf_maderable_95_250",
  "municipio": "Amecameca",
  "predio": "Ejido Bosque Los Volcanes",
  "localidad": "San Antonio Zoyatzingo",
  "superficie_solicitada_ha": 120.0,
  "solicitante": {
    "nombre": "Ejido San Antonio Zoyatzingo",
    "nombres": "Roberto",
    "primer_apellido": "Martínez",
    "segundo_apellido": "Cruz",
    "curp": "MACR780315HMCRTN01",
    "rfc": "ESZ900101AB2",
    "fecha_nacimiento": "1978-03-15",
    "sexo": "H",
    "estado_civil": "casado",
    "grado_estudios": "secundaria",
    "tipo_identificacion": "INE",
    "folio_identificacion": "IDMEX78031502",
    "telefono": "5979782040",
    "correo": "ejido.zoyatzingo@example.com",
    "calidad_juridica": "ejido",
    "domicilio": {
      "calle": "Plaza Ejidal",
      "num_ext": "S/N",
      "colonia": "Centro",
      "cp": "56910"
    },
    "fo_pb_502": {
      "f502_telefono_fijo": "5979782040",
      "f502_celular": "5523456789",
      "f502_correo": "ejido.zoyatzingo@example.com",
      "f502_notificacion_persona": "Lucía Gómez Nava"
    },
    "comisariado": {
      "presidente": "Roberto Martínez Cruz",
      "presidente_curp": "MACR780315HMCRTN01",
      "secretario": "Lucía Gómez Nava",
      "secretario_curp": "GONL810722MMCMNV04",
      "tesorero": "Pedro Sánchez Díaz",
      "tesorero_curp": "SADP751109HMCNDZ06"
    },
    "segunda_beneficiaria": {
      "cargo": "secretario",
      "nombre": "Lucía",
      "primer_apellido": "Gómez",
      "segundo_apellido": "Nava"
    }
  },
  "campos_programa": {
    "recursos_aprovechar": "maderables",
    "prestador_rfn": "Ing. Raúl Antonio Ortega Villalobos — RFN-L3-PF-V2-0145-2021 (Libro 3, Persona Física, Vol. II, Núm. 0145, Año 2021)"
  }
}
```

## 2. Documentos de registro (`documentos/`)

| Clave | Archivo generado | En registro |
| --- | --- | --- |
| `MFS-REQ-02` | `documentos/MFS-REQ-02_MFS.pdf` | **Obligatorio** |
| `MFS-REQ-05` | `documentos/MFS-REQ-05_MFS.pdf` | **Obligatorio** |
| `MFS-REQ-06` | `documentos/MFS-REQ-06_MFS.pdf` | **Obligatorio** |
| `MFS-REQ-07` | `documentos/MFS-REQ-07_MFS.pdf` | Condicional / Opcional |
| `MFS-REQ-08` | `documentos/MFS-REQ-08_MFS.pdf` | **Obligatorio** |
| `MFS-REQ-10` | `documentos/MFS-REQ-10_MFS.pdf` | Condicional / Opcional |
| `MFS-REQ-11` | `documentos/MFS-REQ-11_MFS.pdf` | Condicional / Opcional |
| `MFS-REQ-12` | `documentos/MFS-REQ-12_MFS.pdf` | Condicional / Opcional |
| `MFS-REQ-13` | `documentos/MFS-REQ-13_MFS.pdf` | Condicional / Opcional |
| `MFS-REQ-14` | `documentos/MFS-REQ-14_MFS.pdf` | **Obligatorio** |
| `MFS-REQ-15` | `documentos/MFS-REQ-15_MFS.pdf` | **Obligatorio** |
| `MFS-REQ-16` | `documentos/MFS-REQ-16_MFS.pdf` | **Obligatorio** |
| `MFS-REQ-17` | `documentos/MFS-REQ-17_poligono_estudio_shapefile.zip` | **Obligatorio** |
| `MFS-REQ-29` | `documentos/MFS-REQ-29_MFS.pdf` | Condicional / Opcional |
| `MFS-REQ-30` | `documentos/MFS-REQ-30_MFS.pdf` | Condicional / Opcional |

## 3. Pruebas negativas recomendadas

1. Marcar algún documento obligatorio como **«Faltante»** al registrar → el sistema registra la solicitud con folio y estado «Solicitud recibida» **sin emitir acuse de recepción**, genera el **Aviso de documentación faltante** (plazo de 5 días hábiles, topado al cierre de Convocatoria) y lo envía por correo electrónico; al completar el requisito dentro del plazo en la pestaña «Requisitos», emite automáticamente el acuse de recepción (decisión R-1 del 5-dic-2026).
2. Intentar subir `archivos_invalidos/archivo_extension_no_permitida.txt` → debe rechazar la extensión.
3. Cambiar la fecha de nacimiento, sexo o último dígito verificador de la CURP → debe marcar inconsistencia.
4. En **Ubicación**, cargar `poligonos/poligono_fuera_municipio_toluca.geojson` → el mapa marca el municipio y rechaza el polígono por estar fuera.
5. Cargar `poligonos/poligono_invalido_autocruce.geojson` → rechaza geometría inválida.
6. Cargar `poligonos/poligono_valido_amecameca.geojson` (o `.kml` / `.zip`) y elegir técnico del selector → registra correctamente.

## 4. Firma electrónica (e.firma X.509) e impresión de acuse

- En la sección **7. Firma electrónica (e.firma)** del registro (como `del_amecameca`) puede adjuntar `../firma_electronica/certificado_prueba_probosque.cer`, `../firma_electronica/llave_privada_prueba_probosque.key` y contraseña **`Probosque2026`** (emitido por la AC de prueba montada en desarrollo desde `datos_prueba_programas/firma_electronica/ac_prueba/`, con el RFC/CURP de `del_amecameca`). La llave privada y la contraseña solo se usan en memoria y nunca se almacenan.
- Pruebas negativas de e.firma (`V-01` y `V-02`):
  1. Introducir una contraseña errónea → el sistema rechaza la firma.
  2. Adjuntar `../firma_electronica/certificado_autofirmado_invalido.cer` + `llave_privada_autofirmado_invalido.key` → el sistema rechaza el certificado por ser autofirmado (no emitido por una AC de confianza).
  3. Adjuntar el par del beneficiario (`certificado_beneficiario_CC.cer`) al registrar el acuse como servidor público → el sistema rechaza por no coincidir el RFC/CURP con el servidor público emisor.
- Si no adjunta e.firma al registrar, el acuse se respalda con el **Sello de integridad del sistema PROBOSQUE (HMAC-SHA256)** (indicando explícitamente que no constituye e.firma).
- Al terminar el registro, pulse **«Mandar a imprimir acuse»** y **«Verificar firma electrónica»** (muestra la AC emisora y el uso de llave).
- En **Firma del contrato** (HU-3.3), la persona titular escribe su propia contraseña en ventanilla (`V-03`); para el caso CC puede usar `../firma_electronica/certificado_beneficiario_CC.cer` + `llave_privada_beneficiario_CC.key` (contraseña **`Probosque2026`**).
