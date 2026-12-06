# Datos de prueba por programa (PROBOSQUE 2026)

Archivos para probar de principio a fin cada uno de los **seis programas** del sistema. Cada programa tiene su
carpeta con una **guía de llenado en PDF** (`GUIA_DE_LLENADO_<CLAVE>.pdf`) y sus archivos acomodados en el orden en
que se usan: las carpetas llevan el número del paso y, dentro de `01_registro/`, los documentos van numerados en el
orden en que los pide la sección 6 del registro.

## Cómo empezar

1. Desde `sistema/` (en Windows, con `wsl` delante): `docker compose down -v` y luego `docker compose up --build`.
2. Abre **http://localhost:8080/entrar/**. Contraseña de demostración de todos los usuarios: **`Probosque2026`**
   (solo para pruebas locales).
3. Abre la guía del programa y síguela de arriba abajo.

## Guías y carpetas

| Programa | Guía de llenado | Formato | Ventanilla | ¿Usa polígono? | ¿Admite RFN? |
| --- | --- | --- | --- | --- | --- |
| **CC** (Capturando Carbono) | [`CC/GUIA_DE_LLENADO_CC.pdf`](CC/GUIA_DE_LLENADO_CC.pdf) | FO-PB-501-A + FO-PB-502 | `del_amecameca` | Sí | No |
| **MFS** (Manejo Forestal Sustentable) | [`MFS/GUIA_DE_LLENADO_MFS.pdf`](MFS/GUIA_DE_LLENADO_MFS.pdf) | FO-PB-501-B + FO-PB-502 | `del_amecameca` | Sí | Sí |
| **PS** (Plantaciones Sustentables) | [`PS/GUIA_DE_LLENADO_PS.pdf`](PS/GUIA_DE_LLENADO_PS.pdf) | FO-PB-501-A + FO-PB-502 | `del_amecameca` | Sí | No |
| **RHF** (Restauración Hidrológico-Forestal) | [`RHF/GUIA_DE_LLENADO_RHF.pdf`](RHF/GUIA_DE_LLENADO_RHF.pdf) | FO-PB-501-A + FO-PB-502 | `del_amecameca` | Sí | Sí |
| **PSA** (Pago por Servicios Ambientales Hidrológicos (PSAHEM)) | [`PSA/GUIA_DE_LLENADO_PSA.pdf`](PSA/GUIA_DE_LLENADO_PSA.pdf) | FO-PB-501-A + FO-PB-502 | `del_valle` | Sí | Sí |
| **PEG** (Programa Estatal de Guardabosques (PEG)) | [`PEG/GUIA_DE_LLENADO_PEG.pdf`](PEG/GUIA_DE_LLENADO_PEG.pdf) | SOLICITUD-PEG (sin FO-PB-502) | `del_amecameca` | No | No |

En cada carpeta de programa:

| Carpeta o archivo | Qué hay |
| --- | --- |
| `GUIA_DE_LLENADO_<CLAVE>.pdf` | Los pasos en orden: registro campo por campo como aparece en la pantalla, ubicación y visita, dictamen, Comité y el resto del trámite con los expedientes de la demostración |
| `01_registro/` | Documentos de la sección 6 del registro, numerados en el orden de la pantalla (`_opcional` si el requisito es condicional) |
| `02_ubicacion/`, `03_visita_tecnica/` | Terreno declarado, polígono del predio (GeoJSON, KML y Shapefile) y resultado de la visita técnica (no en PEG) |
| `NN_<etapa>/` | Archivos de la parte 2 de la guía, con el número de carpeta en el orden del trámite |
| `complementarios/` | Documentos de etapas posteriores que la guía no pide en un paso fijo |
| `pruebas_negativas/` | Archivos que el sistema debe rechazar o señalar |
| `datos_captura.json` | Los mismos valores del registro, en el orden de la pantalla, para capturar a mano o automatizar |

El orden de los campos sale del formulario que pinta el sistema (`herramientas/formulario_registro.json`) y cada guía
se comprueba registrando una solicitud con sus valores y archivos (`herramientas/revisar_formulario_registro.py`).

## Firma electrónica de prueba (`firma_electronica/`, común a los seis programas)

- **AC de confianza de prueba** (solo certificado público, montada únicamente en desarrollo y pruebas): [`firma_electronica/ac_prueba/ac_prueba_probosque.cer`](firma_electronica/ac_prueba/ac_prueba_probosque.cer) (`AC DE PRUEBA PROBOSQUE EDOMEX`).
- **Servidor público** (`del_amecameca`, acuses de recepción): [`certificado_prueba_probosque.cer`](firma_electronica/certificado_prueba_probosque.cer) + [`llave_privada_prueba_probosque.key`](firma_electronica/llave_privada_prueba_probosque.key) (`LAURA MENDOZA RUIZ`, RFC `MERL820418AB1`).
- **Persona beneficiaria de CC** (firma de contrato, HU-3.3): [`certificado_beneficiario_CC.cer`](firma_electronica/certificado_beneficiario_CC.cer) + [`llave_privada_beneficiario_CC.key`](firma_electronica/llave_privada_beneficiario_CC.key) (`CARLOS ALBERTO MENDOZA SOTO`).
- **Prueba negativa** (autofirmado, se rechaza): `certificado_autofirmado_invalido.cer` + `llave_privada_autofirmado_invalido.key`.
- Contraseña de todos los `.key`: **`Probosque2026`** (solo pruebas locales).

## Regenerar

Con la imagen de pruebas (trae WeasyPrint y `cryptography`), desde la raíz del repositorio:

```bash
docker run --rm -v "$(pwd):/repo" -w /repo --entrypoint python probosque-sistema-pruebas:0.1 \
    herramientas/generar_datos_prueba_programas.py
```

La firma electrónica de prueba se conserva; para emitir una AC y certificados nuevos agrega `--renovar-efirma`.
Si cambia el formulario de registro, primero se vuelve a extraer su orden (`MODO=extraer` en
`herramientas/revisar_formulario_registro.py`) y después se comprueba la guía con `MODO=validar`.
