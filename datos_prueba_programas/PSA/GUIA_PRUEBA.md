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
    "curp": "DOPE760812HMCMRN06",
    "rfc": "EMA800520EF5",
    "fecha_nacimiento": "1976-08-12",
    "sexo": "H",
    "estado_civil": "casado",
    "grado_estudios": "preparatoria",
    "tipo_identificacion": "INE",
    "folio_identificacion": "IDMEX76081205",
    "telefono": "7262625070",
    "correo": "ejido.montealto@ejemplo.mx",
    "domicilio": {
      "calle": "Camino Real",
      "num_ext": "22",
      "colonia": "Avándaro",
      "cp": "51200"
    },
    "comisariado": {
      "presidente": "Ernesto Domínguez Peralta",
      "secretario": "Silvia Reyes Carbajal",
      "tesorero": "Héctor Luna Esquivel"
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

1. Intentar registrar **sin adjuntar documentos obligatorios** → el sistema debe bloquear el alta y **NO generar acuse**.
2. Intentar subir `archivos_invalidos/archivo_extension_no_permitida.txt` → debe rechazar la extensión.
3. Cambiar la fecha de nacimiento o sexo para que no coincida con la CURP → debe marcar inconsistencia.
4. En **Ubicación**, cargar `poligonos/poligono_fuera_municipio_toluca.geojson` → el mapa marca el municipio y rechaza el polígono por estar fuera.
5. Cargar `poligonos/poligono_invalido_autocruce.geojson` → rechaza geometría inválida.
6. Cargar `poligonos/poligono_valido_valle_de_bravo.geojson` (o `.kml` / `.zip`) y elegir técnico del selector → registra correctamente.

## 4. Firma electrónica e impresión de acuse

- Al registrar puede adjuntar `../firma_electronica/certificado_prueba_probosque.cer` (opcional).
- Al terminar el registro, pulse **«Mandar a imprimir acuse»** y **«Verificar firma electrónica»**.
- En **Firma del contrato** (HU-3.3), puede probar tanto firma autógrafa como **Firma electrónica** usando el mismo `.cer`.
