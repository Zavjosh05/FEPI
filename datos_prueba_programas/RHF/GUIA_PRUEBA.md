# Guía de prueba completa — RHF (Restauración Hidrológico-Forestal)

- **Formato oficial:** FO-PB-501-A + FO-PB-502
- **Ventanilla (Delegación):** usuario `del_amecameca` / contraseña `Probosque2026`
- **Instancia Ejecutora (Dirección):** usuario `dir_drff`
- **Municipio del predio:** Amecameca
- **¿Aplica RFN / Prestador externo?:** Sí
- **¿Usa polígono?:** Sí
- **Técnico sugerido:** Ing. Luis Fernando Aguilar Soto (Delegación) o Prestador RFN (PTRFI)

## 1. Datos de captura (Ventanilla: `/recepcion/registrar/`)

```json
{
  "tipo_persona": "nucleo_agrario",
  "modalidad": "rfi_modalidad_dos",
  "municipio": "Amecameca",
  "predio": "Microcuenca Barranca Honda",
  "localidad": "Santiago Cuauhtenco",
  "superficie_solicitada_ha": 8.0,
  "solicitante": {
    "nombre": "Comunidad Agraria Santiago Cuauhtenco",
    "nombres": "Miguel Ángel",
    "primer_apellido": "Castillo",
    "segundo_apellido": "Herrera",
    "curp": "CAHM720918HMCSRN09",
    "rfc": "CAS850410CD4",
    "fecha_nacimiento": "1972-09-18",
    "sexo": "H",
    "estado_civil": "casado",
    "grado_estudios": "secundaria",
    "tipo_identificacion": "INE",
    "folio_identificacion": "IDMEX72091804",
    "telefono": "5979784060",
    "correo": "comunidad.cuauhtenco@example.com",
    "calidad_juridica": "comunidad",
    "domicilio": {
      "calle": "Av. Reforma",
      "num_ext": "7",
      "colonia": "Cuauhtenco",
      "cp": "56905"
    },
    "fo_pb_502": {
      "f502_telefono_fijo": "5979784060",
      "f502_celular": "5545678901",
      "f502_correo": "comunidad.cuauhtenco@example.com",
      "f502_notificacion_persona": "Rosa María Juárez Vega"
    },
    "comisariado": {
      "presidente": "Miguel Ángel Castillo Herrera",
      "presidente_curp": "CAHM720918HMCSRN09",
      "secretario": "Rosa María Juárez Vega",
      "secretario_curp": "JUVR790512MMCRVG03",
      "tesorero": "Antonio Morales León",
      "tesorero_curp": "MOLA740228HMCRLN04"
    },
    "segunda_beneficiaria": {
      "cargo": "tesorero",
      "nombre": "Antonio",
      "primer_apellido": "Morales",
      "segundo_apellido": "León"
    }
  },
  "campos_programa": {
    "pmf_vigente": "no",
    "predio_certificado": "no",
    "rhf_mod_dos_ha": 8.0,
    "prestador_rfn": "Ing. Mariana Leticia Peñaloza Guzmán — RFN-L3-PF-V4-0412-2023 (opcional PTRFI)"
  }
}
```

## 2. Documentos de registro (`documentos/`)

| Clave | Archivo generado | En registro |
| --- | --- | --- |
| `RHF-REQ-02` | `documentos/RHF-REQ-02_RHF.pdf` | **Obligatorio** |
| `RHF-REQ-05` | `documentos/RHF-REQ-05_RHF.pdf` | **Obligatorio** |
| `RHF-REQ-06` | `documentos/RHF-REQ-06_RHF.pdf` | **Obligatorio** |
| `RHF-REQ-07` | `documentos/RHF-REQ-07_RHF.pdf` | Condicional / Opcional |
| `RHF-REQ-08` | `documentos/RHF-REQ-08_RHF.pdf` | **Obligatorio** |
| `RHF-REQ-09` | `documentos/RHF-REQ-09_RHF.pdf` | **Obligatorio** |
| `RHF-REQ-15` | `documentos/RHF-REQ-15_RHF.pdf` | Condicional / Opcional |
| `RHF-REQ-16` | `documentos/RHF-REQ-16_RHF.pdf` | Condicional / Opcional |
| `RHF-REQ-17` | `documentos/RHF-REQ-17_RHF.pdf` | **Obligatorio** |
| `RHF-REQ-18` | `documentos/RHF-REQ-18_RHF.pdf` | Condicional / Opcional |
| `RHF-REQ-23` | `documentos/RHF-REQ-23_RHF.pdf` | Condicional / Opcional |
| `RHF-REQ-24` | `documentos/RHF-REQ-24_RHF.pdf` | **Obligatorio** |
| `RHF-REQ-26` | `documentos/RHF-REQ-26_RHF.pdf` | Condicional / Opcional |
| `RHF-REQ-27` | `documentos/RHF-REQ-27_RHF.pdf` | Condicional / Opcional |
| `RHF-REQ-28` | `documentos/RHF-REQ-28_RHF.pdf` | Condicional / Opcional |
| `RHF-REQ-29` | `documentos/RHF-REQ-29_RHF.pdf` | Condicional / Opcional |
| `RHF-REQ-30` | `documentos/RHF-REQ-30_RHF.pdf` | Condicional / Opcional |
| `RHF-REQ-32` | `documentos/RHF-REQ-32_RHF.pdf` | Condicional / Opcional |

## 3. Pruebas negativas recomendadas

1. Intentar registrar **sin adjuntar algún documento obligatorio** → el sistema bloquea el registro y **no genera folio ni acuse** (acuerdo de revisión R-1; la convivencia con la prevención de 5 días hábiles de ROP 8.1.1.2, fr. XIV queda registrada como decisión para el cliente y la subsanación de faltantes sigue disponible en la validación de la Dirección, HU-1.4).
2. Intentar subir `archivos_invalidos/archivo_extension_no_permitida.txt` → debe rechazar la extensión.
3. Cambiar la fecha de nacimiento, sexo o último dígito verificador de la CURP → debe marcar inconsistencia.
4. En **Ubicación**, cargar `poligonos/poligono_fuera_municipio_toluca.geojson` → el mapa marca el municipio y rechaza el polígono por estar fuera.
5. Cargar `poligonos/poligono_invalido_autocruce.geojson` → rechaza geometría inválida.
6. Cargar `poligonos/poligono_valido_amecameca.geojson` (o `.kml` / `.zip`) y elegir técnico del selector → registra correctamente.

## 4. Firma electrónica (e.firma X.509) e impresión de acuse

- En la sección **7. Firma electrónica (e.firma)** del registro puede adjuntar `../firma_electronica/certificado_prueba_probosque.cer`, `../firma_electronica/llave_privada_prueba_probosque.key` y contraseña **`Probosque2026`** para firmar localmente la cadena original con **RSA-SHA256** (la llave privada y la contraseña solo se usan en memoria y nunca se almacenan).
- Prueba negativa de e.firma: introduzca una contraseña errónea → el sistema rechaza la firma.
- Si no adjunta e.firma al registrar, el acuse se respalda con el **Sello de integridad del sistema PROBOSQUE (HMAC-SHA256)** (indicando explícitamente que no constituye e.firma).
- Al terminar el registro, pulse **«Mandar a imprimir acuse»** y **«Verificar firma electrónica»** (o **«Verificar sello de integridad»**).
- En **Firma del contrato** (HU-3.3), puede probar tanto firma autógrafa como **Firma electrónica (e.firma)** usando el mismo `.cer`, `.key` y contraseña **`Probosque2026`**.
