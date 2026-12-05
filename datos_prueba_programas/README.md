# Datos de prueba completos por programa (PROBOSQUE 2026)

Esta carpeta contiene todos los archivos, polígonos, certificados de firma electrónica de prueba y guías
de captura necesarios para probar de principio a fin cada uno de los **seis programas** del sistema
en la rama `cambios-en-procesos`.

## Cómo levantar el sistema en WSL / Docker

```bash
cd sistema
docker compose up --build
```

Abrir **http://localhost:8080/entrar/**. Contraseña de todos los usuarios de prueba: **`Probosque2026`**.

## Usuarios por etapa del flujo (Miro 2026)

| Usuario | Unidad | Rol en el flujo |
| --- | --- | --- |
| `del_amecameca` / `del_toluca` / `del_valle` | Delegaciones Regionales Forestales | Ventanilla única (registro fusionado con documentos, acuse firmado e impreso, polígono, notificaciones, firma de contrato, vale de planta, cheques, verificación) |
| `dir_drff` | Dirección de Restauración y Fomento Forestal | Instancia Ejecutora de CC, MFS, PS, RHF y PSAHEM |
| `dir_dpf` | Dirección de Protección Forestal | Instancia Ejecutora de PEG (Guardabosques) |
| `juridica` | Unidad Jurídica | Dictamen jurídico, validación de modelos de contrato, incumplimientos |
| `comite` | Secretaría Técnica del Comité | Sesiones de aprobación y seguimiento (CAS, Comité MFS, FIPASAHEM, CASPEG) |
| `finanzas` | Administración y Finanzas | Revisión y pago de ministraciones y reintegros |
| `vivero` | Vivero PROBOSQUE | Validación del Vale de Planta y salidas de planta (PS y RHF) |
| `fiduciaria` | Fiduciaria FIPASAHEM | Emisión y envío de cheques a Delegaciones (PSAHEM) |

## Carpetas por programa

| Programa | Carpeta | Formato | ¿Usa RFN? | ¿Usa polígono? |
| --- | --- | --- | --- | --- |
| **CC** (Capturando Carbono) | [`CC/`](CC/GUIA_PRUEBA.md) | FO-PB-501-A + FO-PB-502 | No | Sí |
| **MFS** (Manejo Forestal Sustentable) | [`MFS/`](MFS/GUIA_PRUEBA.md) | FO-PB-501-B + FO-PB-502 | Sí | Sí |
| **PS** (Plantaciones Sustentables) | [`PS/`](PS/GUIA_PRUEBA.md) | FO-PB-501-A + FO-PB-502 | No | Sí |
| **RHF** (Restauración Hidrológico-Forestal) | [`RHF/`](RHF/GUIA_PRUEBA.md) | FO-PB-501-A + FO-PB-502 | Sí | Sí |
| **PSA** (Pago por Servicios Ambientales Hidrológicos (PSAHEM)) | [`PSA/`](PSA/GUIA_PRUEBA.md) | FO-PB-501-A + FO-PB-502 | Sí | Sí |
| **PEG** (Programa Estatal de Guardabosques (PEG)) | [`PEG/`](PEG/GUIA_PRUEBA.md) | SOLICITUD-PEG (sin FO-PB-502) | No | No |

## Certificado e.firma de prueba

- [`firma_electronica/certificado_prueba_probosque.cer`](firma_electronica/certificado_prueba_probosque.cer)

Para regenerar toda esta carpeta en cualquier momento: `python herramientas/generar_datos_prueba_programas.py`.
