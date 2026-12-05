# Guía de prueba completa — CC (Capturando Carbono)

- **Formato oficial:** FO-PB-501-A + FO-PB-502
- **Ventanilla (Delegación):** usuario `del_amecameca` / contraseña `Probosque2026`
- **Instancia Ejecutora (Dirección):** usuario `dir_drff`
- **Municipio del predio:** Amecameca
- **¿Aplica RFN / Prestador externo?:** No
- **¿Usa polígono?:** Sí
- **Técnico sugerido:** Ing. Carlos Alberto Morales Reyes (Delegación Amecameca — CC NO usa RFN)

## 1. Datos de captura (Ventanilla: `/recepcion/registrar/`)

```json
{
  "tipo_persona": "fisica",
  "modalidad": "reforestacion",
  "municipio": "Amecameca",
  "predio": "Paraje Los Pinos de Nexapa",
  "localidad": "San Pedro Nexapa",
  "superficie_solicitada_ha": 10.0,
  "solicitante": {
    "nombre": "Carlos Alberto Mendoza Soto",
    "nombres": "Carlos Alberto",
    "primer_apellido": "Mendoza",
    "segundo_apellido": "Soto",
    "curp": "MESC840620HMCNDR09",
    "rfc": "MESC8406204A1",
    "fecha_nacimiento": "1984-06-20",
    "sexo": "H",
    "estado_civil": "casado",
    "grado_estudios": "bachillerato",
    "tipo_identificacion": "INE",
    "folio_identificacion": "IDMEX84062001",
    "telefono": "5979781020",
    "correo": "carlos.mendoza@example.com",
    "calidad_juridica": "propietario",
    "domicilio": {
      "calle": "Av. Hidalgo",
      "num_ext": "45",
      "colonia": "Centro",
      "cp": "56900"
    },
    "fo_pb_502": {
      "f502_telefono_fijo": "5979781020",
      "f502_celular": "5512345678",
      "f502_correo": "carlos.mendoza@example.com",
      "f502_notificacion_persona": "Laura Mendoza Soto"
    },
    "segunda_beneficiaria": {
      "nombre": "Laura",
      "primer_apellido": "Mendoza",
      "segundo_apellido": "Soto"
    }
  },
  "campos_programa": {
    "pmf_vigente": "no",
    "predio_certificado": "no",
    "sup_reforestacion_ha": 10.0,
    "anio_establecimiento": 2019
  }
}
```

## 2. Documentos de registro (`documentos/`)

| Clave | Archivo generado | En registro |
| --- | --- | --- |
| `CC-REQ-01` | `documentos/CC-REQ-01_CC.pdf` | **Obligatorio** |
| `CC-REQ-02` | `documentos/CC-REQ-02_CC.pdf` | **Obligatorio** |
| `CC-REQ-03` | `documentos/CC-REQ-03_CC.pdf` | **Obligatorio** |
| `CC-REQ-04` | `documentos/CC-REQ-04_CC.pdf` | Condicional / Opcional |
| `CC-REQ-05` | `documentos/CC-REQ-05_CC.pdf` | **Obligatorio** |
| `CC-REQ-06` | `documentos/CC-REQ-06_CC.pdf` | **Obligatorio** |
| `CC-REQ-07` | `documentos/CC-REQ-07_CC.pdf` | Condicional / Opcional |
| `CC-REQ-08` | `documentos/CC-REQ-08_CC.pdf` | **Obligatorio** |
| `CC-REQ-10` | `documentos/CC-REQ-10_CC.pdf` | **Obligatorio** |
| `CC-REQ-11` | `documentos/CC-REQ-11_CC.pdf` | Condicional / Opcional |
| `CC-REQ-12` | `documentos/CC-REQ-12_CC.pdf` | Condicional / Opcional |
| `CC-REQ-13` | `documentos/CC-REQ-13_CC.pdf` | **Obligatorio** |
| `CC-REQ-14` | `documentos/CC-REQ-14_CC.pdf` | Condicional / Opcional |
| `CC-REQ-17` | `documentos/CC-REQ-17_CC.pdf` | Condicional / Opcional |
| `CC-REQ-20` | `documentos/CC-REQ-20_CC.pdf` | **Obligatorio** |
| `CC-REQ-21` | `documentos/CC-REQ-21_CC.pdf` | **Obligatorio** |
| `CC-REQ-23` | `documentos/CC-REQ-23_CC.pdf` | Condicional / Opcional |
| `CC-REQ-24` | `documentos/CC-REQ-24_CC.pdf` | Condicional / Opcional |
| `CC-REQ-25` | `documentos/CC-REQ-25_CC.pdf` | Condicional / Opcional |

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
