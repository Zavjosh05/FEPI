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

1. Intentar registrar **dejando documentos obligatorios sin revisar** → el sistema bloquea el alta; si se marcan expresamente como **Faltante**, genera acuse con prevención de **5 días hábiles** (ROP 9.1 / R-12) y bloquea el envío a Dirección hasta completarlos.
2. Intentar subir `archivos_invalidos/archivo_extension_no_permitida.txt` → debe rechazar la extensión.
3. Cambiar la fecha de nacimiento, sexo o último dígito verificador de la CURP → debe marcar inconsistencia.
4. Intentar omitir el **Tesorero(a)** del Comisariado o su CURP → el sistema debe bloquear el registro.
5. Intentar subir un PDF o un JPG distinto a **160×200 px** en `PEG-REQ-17` (fotografía) → solo admite `.jpg` válido de 160×200 px.

## 4. Sello de integridad e impresión de acuse

- Al registrar puede adjuntar `../firma_electronica/certificado_prueba_probosque.cer` como referencia opcional (sello de integridad SHA-256 + HMAC del sistema PROBOSQUE).
- Al terminar el registro, pulse **«Mandar a imprimir acuse»** y **«Verificar sello de integridad»**.
- En **Firma del contrato** (HU-3.3), puede probar tanto firma autógrafa como **Sello digital** usando el mismo `.cer`.
