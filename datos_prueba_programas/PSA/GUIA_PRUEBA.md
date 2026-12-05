# Guía de prueba completa — PSA (Pago por Servicios Ambientales Hidrológicos (PSAHEM))

- **Formato oficial:** FO-PB-501-A + FO-PB-502
- **Ventanilla (Delegación):** usuario `del_valle` / contraseña `Probosque2026`
- **Instancia Ejecutora (Dirección):** usuario `dir_drff`
- **Municipio del predio:** Valle de Bravo
- **¿Aplica RFN / Prestador externo?:** Sí
- **¿Usa polígono?:** Sí
- **Técnico sugerido:** Ing. Verónica Estrada Salazar (Delegación Valle de Bravo) o Asesor Técnico RFN

## 1. Datos de captura (Ventanilla: `/recepcion/registrar/`)

```json
{
  "tipo_persona": "nucleo_agrario",
  "modalidad": "cuenca_alta",
  "municipio": "Valle de Bravo",
  "predio": "Bosque Hidrológico Monte Alto",
  "localidad": "Avándaro",
  "superficie_solicitada_ha": 50.0,
  "solicitante": {
    "nombre": "Ejido Monte Alto Valle de Bravo",
    "nombres": "Ernesto",
    "primer_apellido": "Domínguez",
    "segundo_apellido": "Peralta",
    "curp": "DOPE760812HMCMRN00",
    "rfc": "EMA800520EF5",
    "fecha_nacimiento": "1976-08-12",
    "sexo": "H",
    "estado_civil": "casado",
    "grado_estudios": "preparatoria",
    "tipo_identificacion": "INE",
    "folio_identificacion": "IDMEX76081205",
    "telefono": "7262625070",
    "correo": "ejido.montealto@example.com",
    "calidad_juridica": "ejido",
    "domicilio": {
      "calle": "Camino Real",
      "num_ext": "22",
      "colonia": "Avándaro",
      "cp": "51200"
    },
    "fo_pb_502": {
      "f502_telefono_fijo": "7262625070",
      "f502_celular": "7225678901",
      "f502_correo": "ejido.montealto@example.com",
      "f502_notificacion_persona": "Silvia Reyes Carbajal"
    },
    "comisariado": {
      "presidente": "Ernesto Domínguez Peralta",
      "presidente_curp": "DOPE760812HMCMRN00",
      "secretario": "Silvia Reyes Carbajal",
      "secretario_curp": "RECS800403MMCYCR09",
      "tesorero": "Héctor Luna Esquivel",
      "tesorero_curp": "LUEH771019HMCNLQ02"
    },
    "segunda_beneficiaria": {
      "cargo": "secretario",
      "nombre": "Silvia",
      "primer_apellido": "Reyes",
      "segundo_apellido": "Carbajal"
    }
  },
  "campos_programa": {
    "pmf_vigente": "si",
    "predio_certificado": "no",
    "psa_fondos_concurrentes": "no",
    "prestador_rfn": "Ing. Fernando Esteban Chávez Pineda — RFN-L2-PF-V1-0098-2020 (opcional)"
  }
}
```

## 2. Documentos de registro (`documentos/`)

| Clave | Archivo generado | En registro |
| --- | --- | --- |
| `PSA-REQ-02` | `documentos/PSA-REQ-02_PSA.pdf` | **Obligatorio** |
| `PSA-REQ-05` | `documentos/PSA-REQ-05_PSA.pdf` | **Obligatorio** |
| `PSA-REQ-06` | `documentos/PSA-REQ-06_PSA.pdf` | **Obligatorio** |
| `PSA-REQ-07` | `documentos/PSA-REQ-07_PSA.pdf` | Condicional / Opcional |
| `PSA-REQ-08` | `documentos/PSA-REQ-08_PSA.pdf` | **Obligatorio** |
| `PSA-REQ-09` | `documentos/PSA-REQ-09_PSA.pdf` | **Obligatorio** |
| `PSA-REQ-12` | `documentos/PSA-REQ-12_PSA.pdf` | **Obligatorio** |
| `PSA-REQ-13` | `documentos/PSA-REQ-13_PSA.pdf` | **Obligatorio** |
| `PSA-REQ-14` | `documentos/PSA-REQ-14_PSA.pdf` | **Obligatorio** |
| `PSA-REQ-17` | `documentos/PSA-REQ-17_PSA.pdf` | Condicional / Opcional |

## 3. Pruebas negativas recomendadas

1. Marcar algún documento obligatorio como **«Faltante»** al registrar → el sistema registra la solicitud con folio y estado «Solicitud recibida» **sin emitir acuse de recepción**, genera el **Aviso de documentación faltante** (plazo de 5 días hábiles, topado al cierre de Convocatoria) y lo envía por correo electrónico; al completar el requisito dentro del plazo en la pestaña «Requisitos», emite automáticamente el acuse de recepción (decisión R-1 del 5-dic-2026).
2. Intentar subir `archivos_invalidos/archivo_extension_no_permitida.txt` → debe rechazar la extensión.
3. Cambiar la fecha de nacimiento, sexo o último dígito verificador de la CURP → debe marcar inconsistencia.
4. En **Ubicación**, cargar `poligonos/poligono_fuera_municipio_toluca.geojson` → el mapa marca el municipio y rechaza el polígono por estar fuera.
5. Cargar `poligonos/poligono_invalido_autocruce.geojson` → rechaza geometría inválida.
6. Cargar `poligonos/poligono_valido_valle_de_bravo.geojson` (o `.kml` / `.zip`) y elegir técnico del selector → registra correctamente.

## 4. Firma electrónica (e.firma X.509) e impresión de acuse

- En la sección **7. Firma electrónica (e.firma)** del registro (como `del_amecameca`) puede adjuntar `../firma_electronica/certificado_prueba_probosque.cer`, `../firma_electronica/llave_privada_prueba_probosque.key` y contraseña **`Probosque2026`** (emitido por la AC de prueba montada en desarrollo desde `datos_prueba_programas/firma_electronica/ac_prueba/`, con el RFC/CURP de `del_amecameca`). La llave privada y la contraseña solo se usan en memoria y nunca se almacenan.
- Pruebas negativas de e.firma (`V-01` y `V-02`):
  1. Introducir una contraseña errónea → el sistema rechaza la firma.
  2. Adjuntar `../firma_electronica/certificado_autofirmado_invalido.cer` + `llave_privada_autofirmado_invalido.key` → el sistema rechaza el certificado por ser autofirmado (no emitido por una AC de confianza).
  3. Adjuntar el par del beneficiario (`certificado_beneficiario_CC.cer`) al registrar el acuse como servidor público → el sistema rechaza por no coincidir el RFC/CURP con el servidor público emisor.
- Si no adjunta e.firma al registrar, el acuse se respalda con el **Sello de integridad del sistema PROBOSQUE (HMAC-SHA256)** (indicando explícitamente que no constituye e.firma).
- Al terminar el registro, pulse **«Mandar a imprimir acuse»** y **«Verificar firma electrónica»** (muestra la AC emisora y el uso de llave).
- En **Firma del contrato** (HU-3.3), la persona titular escribe su propia contraseña en ventanilla (`V-03`); para el caso CC puede usar `../firma_electronica/certificado_beneficiario_CC.cer` + `llave_privada_beneficiario_CC.key` (contraseña **`Probosque2026`**).
