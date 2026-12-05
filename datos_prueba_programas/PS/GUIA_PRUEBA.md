# Guía de prueba completa — PS (Plantaciones Sustentables)

- **Formato oficial:** FO-PB-501-A + FO-PB-502
- **Ventanilla (Delegación):** usuario `del_amecameca` / contraseña `Probosque2026`
- **Instancia Ejecutora (Dirección):** usuario `dir_drff`
- **Municipio del predio:** Tlalmanalco
- **¿Aplica RFN / Prestador externo?:** No
- **¿Usa polígono?:** Sí
- **Técnico sugerido:** Ing. Patricia Hernández Gómez (Delegación Amecameca — PS NO usa RFN)

## 1. Datos de captura (Ventanilla: `/recepcion/registrar/`)

```json
{
  "tipo_persona": "fisica",
  "modalidad": "plantacion_forestal_comercial",
  "municipio": "Tlalmanalco",
  "predio": "Rancho Plantación Los Pinos",
  "localidad": "San Rafael",
  "superficie_solicitada_ha": 4.0,
  "solicitante": {
    "nombre": "María Guadalupe Ramírez Flores",
    "nombres": "María Guadalupe",
    "primer_apellido": "Ramírez",
    "segundo_apellido": "Flores",
    "curp": "RAFM881105MMCLRN04",
    "rfc": "RAFM8811059K3",
    "fecha_nacimiento": "1988-11-05",
    "sexo": "M",
    "estado_civil": "soltero",
    "grado_estudios": "licenciatura",
    "tipo_identificacion": "INE",
    "folio_identificacion": "IDMEX88110503",
    "telefono": "5979773050",
    "correo": "guadalupe.ramirez@example.com",
    "calidad_juridica": "propietario",
    "domicilio": {
      "calle": "Calle Pino",
      "num_ext": "18",
      "colonia": "San Rafael",
      "cp": "56740"
    },
    "fo_pb_502": {
      "f502_telefono_fijo": "5979773050",
      "f502_celular": "5534567890",
      "f502_correo": "guadalupe.ramirez@example.com",
      "f502_notificacion_persona": "Jorge Ramírez Flores"
    },
    "segunda_beneficiaria": {
      "nombre": "Jorge",
      "primer_apellido": "Ramírez",
      "segundo_apellido": "Flores"
    }
  },
  "campos_programa": {
    "pmf_vigente": "no",
    "predio_certificado": "no",
    "otro_programa_apoyo": "no",
    "ps_maderable_ha": 4.0
  }
}
```

## 2. Documentos de registro (`documentos/`)

| Clave | Archivo generado | En registro |
| --- | --- | --- |
| `PS-REQ-02` | `documentos/PS-REQ-02_PS.pdf` | **Obligatorio** |
| `PS-REQ-04` | `documentos/PS-REQ-04_PS.pdf` | Condicional / Opcional |
| `PS-REQ-05` | `documentos/PS-REQ-05_PS.pdf` | **Obligatorio** |
| `PS-REQ-06` | `documentos/PS-REQ-06_PS.pdf` | **Obligatorio** |
| `PS-REQ-07` | `documentos/PS-REQ-07_PS.pdf` | Condicional / Opcional |
| `PS-REQ-08` | `documentos/PS-REQ-08_PS.pdf` | **Obligatorio** |
| `PS-REQ-10` | `documentos/PS-REQ-10_PS.pdf` | **Obligatorio** |
| `PS-REQ-11` | `documentos/PS-REQ-11_PS.pdf` | Condicional / Opcional |
| `PS-REQ-12` | `documentos/PS-REQ-12_PS.pdf` | Condicional / Opcional |
| `PS-REQ-13` | `documentos/PS-REQ-13_PS.pdf` | Condicional / Opcional |
| `PS-REQ-17` | `documentos/PS-REQ-17_PS.pdf` | Condicional / Opcional |
| `PS-REQ-19` | `documentos/PS-REQ-19_PS.pdf` | **Obligatorio** |
| `PS-REQ-20` | `documentos/PS-REQ-20_PS.pdf` | Condicional / Opcional |
| `PS-REQ-21` | `documentos/PS-REQ-21_PS.pdf` | Condicional / Opcional |
| `PS-REQ-22` | `documentos/PS-REQ-22_PS.pdf` | Condicional / Opcional |

## 3. Pruebas negativas recomendadas

1. Intentar registrar **sin adjuntar algún documento obligatorio** → el sistema bloquea el registro y **no genera folio ni acuse** (acuerdo de revisión R-1; la convivencia con la prevención de 5 días hábiles de ROP 8.1.1.2, fr. XIV queda registrada como decisión para el cliente y la subsanación de faltantes sigue disponible en la validación de la Dirección, HU-1.4).
2. Intentar subir `archivos_invalidos/archivo_extension_no_permitida.txt` → debe rechazar la extensión.
3. Cambiar la fecha de nacimiento, sexo o último dígito verificador de la CURP → debe marcar inconsistencia.
4. En **Ubicación**, cargar `poligonos/poligono_fuera_municipio_toluca.geojson` → el mapa marca el municipio y rechaza el polígono por estar fuera.
5. Cargar `poligonos/poligono_invalido_autocruce.geojson` → rechaza geometría inválida.
6. Cargar `poligonos/poligono_valido_tlalmanalco.geojson` (o `.kml` / `.zip`) y elegir técnico del selector → registra correctamente.

## 4. Firma electrónica (e.firma X.509) e impresión de acuse

- En la sección **7. Firma electrónica (e.firma)** del registro puede adjuntar `../firma_electronica/certificado_prueba_probosque.cer`, `../firma_electronica/llave_privada_prueba_probosque.key` y contraseña **`Probosque2026`** para firmar localmente la cadena original con **RSA-SHA256** (la llave privada y la contraseña solo se usan en memoria y nunca se almacenan).
- Prueba negativa de e.firma: introduzca una contraseña errónea → el sistema rechaza la firma.
- Si no adjunta e.firma al registrar, el acuse se respalda con el **Sello de integridad del sistema PROBOSQUE (HMAC-SHA256)** (indicando explícitamente que no constituye e.firma).
- Al terminar el registro, pulse **«Mandar a imprimir acuse»** y **«Verificar firma electrónica»** (o **«Verificar sello de integridad»**).
- En **Firma del contrato** (HU-3.3), puede probar tanto firma autógrafa como **Firma electrónica (e.firma)** usando el mismo `.cer`, `.key` y contraseña **`Probosque2026`**.
