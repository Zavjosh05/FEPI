# Guía de prueba completa — PEG (Programa Estatal de Guardabosques (PEG))

- **Formato oficial:** SOLICITUD-PEG (sin FO-PB-502)
- **Ventanilla (Delegación):** usuario `del_amecameca` / contraseña `Probosque2026`
- **Instancia Ejecutora (Dirección):** usuario `dir_dpf`
- **Municipio del predio:** Amecameca
- **¿Aplica RFN / Prestador externo?:** No
- **¿Usa polígono?:** No
- **Técnico sugerido:** PEG NO usa polígono ni RFN ni verificación de campo (opera con reportes mensuales evaluados por DPF y CASPEG)

## 1. Datos de captura (Ventanilla: `/recepcion/registrar/`)

```json
{
  "tipo_persona": "nucleo_agrario",
  "modalidad": "apoyo_monetario_guardabosque",
  "municipio": "Amecameca",
  "predio": "Ejido San Juan Grande",
  "localidad": "San Juan Grande",
  "superficie_solicitada_ha": null,
  "solicitante": {
    "nombre": "Ejido San Juan Grande",
    "calidad_juridica": "ejido",
    "comisariado": {
      "presidente": "Francisco Javier Nava Ortiz",
      "presidente_curp": "NAOF730614HMCNVR03",
      "secretario": "Teresa Mendoza Ríos",
      "secretario_curp": "MERT790821MMCNDR03",
      "tesorero": "Guillermo Paredes Salas",
      "tesorero_curp": "PASG760110HMCRDS00"
    },
    "vigencia_organo": {
      "inicio": "2024-06-01",
      "fin": "2027-05-31"
    },
    "guardabosque": {
      "nombre_completo": "Margarito Sánchez Ruiz",
      "nombres": "Margarito",
      "primer_apellido": "Sánchez",
      "segundo_apellido": "Ruiz",
      "curp": "SARM850415HMCNZR09",
      "fecha_nacimiento": "1985-04-15",
      "sexo": "H",
      "estado_civil": "casado",
      "grado_estudios": "secundaria",
      "tipo_identificacion": "INE",
      "folio_identificacion": "IDMEX85041509",
      "telefono": "5979789012",
      "correo": "guardabosque.sanjuangrande@example.com",
      "domicilio": {
        "calle": "Calle Bosque",
        "num_ext": "10",
        "colonia": "San Juan Grande",
        "cp": "56900"
      }
    }
  },
  "campos_programa": {
    "criterios_seleccion": [
      "8.1.2 a) Pueblo originario",
      "8.1.2 b) Sin otro apoyo PROBOSQUE",
      "8.1.2 f) Bosque de Agua"
    ]
  }
}
```

## 2. Documentos de registro (`documentos/`)

| Clave | Archivo generado | En registro |
| --- | --- | --- |
| `PEG-REQ-01` | `documentos/PEG-REQ-01_PEG.pdf` | **Obligatorio** |
| `PEG-REQ-02` | `documentos/PEG-REQ-02_PEG.pdf` | Condicional / Opcional |
| `PEG-REQ-03` | `documentos/PEG-REQ-03_PEG.pdf` | **Obligatorio** |
| `PEG-REQ-04` | `documentos/PEG-REQ-04_PEG.pdf` | **Obligatorio** |
| `PEG-REQ-05` | `documentos/PEG-REQ-05_PEG.pdf` | **Obligatorio** |
| `PEG-REQ-06` | `documentos/PEG-REQ-06_PEG.pdf` | **Obligatorio** |
| `PEG-REQ-07` | `documentos/PEG-REQ-07_PEG.pdf` | **Obligatorio** |
| `PEG-REQ-08` | `documentos/PEG-REQ-08_PEG.pdf` | **Obligatorio** |
| `PEG-REQ-09` | `documentos/PEG-REQ-09_PEG.pdf` | Condicional / Opcional |
| `PEG-REQ-10` | `documentos/PEG-REQ-10_PEG.pdf` | **Obligatorio** |
| `PEG-REQ-11` | `documentos/PEG-REQ-11_PEG.pdf` | **Obligatorio** |
| `PEG-REQ-12` | `documentos/PEG-REQ-12_PEG.pdf` | **Obligatorio** |
| `PEG-REQ-14` | `documentos/PEG-REQ-14_PEG.pdf` | Condicional / Opcional |
| `PEG-REQ-15` | `documentos/PEG-REQ-15_PEG.pdf` | **Obligatorio** |
| `PEG-REQ-16` | `documentos/PEG-REQ-16_PEG.pdf` | **Obligatorio** |
| `PEG-REQ-17` | `documentos/PEG-REQ-17_foto_guardabosque_160x200.jpg` | Condicional / Opcional |
| `PEG-REQ-18` | `documentos/PEG-REQ-18_PEG.pdf` | Condicional / Opcional |

## 3. Pruebas negativas recomendadas

1. Marcar algún documento obligatorio como **«Faltante»** al registrar → el sistema registra la solicitud con folio y estado «Solicitud recibida» **sin emitir acuse de recepción**, genera el **Aviso de documentación faltante** (plazo de 5 días hábiles, topado al cierre de Convocatoria) y lo envía por correo electrónico; al completar el requisito dentro del plazo en la pestaña «Requisitos», emite automáticamente el acuse de recepción (decisión R-1 del 5-dic-2026).
2. Intentar subir `archivos_invalidos/archivo_extension_no_permitida.txt` → debe rechazar la extensión.
3. Cambiar la fecha de nacimiento, sexo o último dígito verificador de la CURP → debe marcar inconsistencia.
4. Intentar omitir el **Tesorero(a)** del Comisariado o su CURP → el sistema debe bloquear el registro.
5. Intentar subir un PDF o un JPG distinto a **160×200 px** en `PEG-REQ-17` (fotografía) → solo admite `.jpg` válido de 160×200 px.

## 4. Firma electrónica (e.firma X.509) e impresión de acuse

- En la sección **7. Firma electrónica (e.firma)** del registro (como `del_amecameca`) puede adjuntar `../firma_electronica/certificado_prueba_probosque.cer`, `../firma_electronica/llave_privada_prueba_probosque.key` y contraseña **`Probosque2026`** (emitido por la AC de prueba montada en desarrollo desde `datos_prueba_programas/firma_electronica/ac_prueba/`, con el RFC/CURP de `del_amecameca`). La llave privada y la contraseña solo se usan en memoria y nunca se almacenan.
- Pruebas negativas de e.firma (`V-01` y `V-02`):
  1. Introducir una contraseña errónea → el sistema rechaza la firma.
  2. Adjuntar `../firma_electronica/certificado_autofirmado_invalido.cer` + `llave_privada_autofirmado_invalido.key` → el sistema rechaza el certificado por ser autofirmado (no emitido por una AC de confianza).
  3. Adjuntar el par del beneficiario (`certificado_beneficiario_CC.cer`) al registrar el acuse como servidor público → el sistema rechaza por no coincidir el RFC/CURP con el servidor público emisor.
- Si no adjunta e.firma al registrar, el acuse se respalda con el **Sello de integridad del sistema PROBOSQUE (HMAC-SHA256)** (indicando explícitamente que no constituye e.firma).
- Al terminar el registro, pulse **«Mandar a imprimir acuse»** y **«Verificar firma electrónica»** (muestra la AC emisora y el uso de llave).
- En **Firma del contrato** (HU-3.3), la persona titular escribe su propia contraseña en ventanilla (`V-03`); para el caso CC puede usar `../firma_electronica/certificado_beneficiario_CC.cer` + `llave_privada_beneficiario_CC.key` (contraseña **`Probosque2026`**).
