# Datos de prueba completos por programa (PROBOSQUE 2026)

Esta carpeta contiene todos los archivos, polígonos, certificados de firma electrónica de prueba y guías
de captura necesarios para probar de principio a fin cada uno de los **seis programas** del sistema.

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

Cada carpeta trae dos guías: `GUIA_PRUEBA.md` (datos de captura, documentos del registro y pruebas negativas
del formulario) y `FLUJO_PRUEBA.md` (el trámite completo, de la solicitud al cierre, con el usuario de cada paso
y el estado esperado).

| Programa | Carpeta | Guías | Formato | ¿Usa RFN? | ¿Usa polígono? |
| --- | --- | --- | --- | --- | --- |
| **CC** (Capturando Carbono) | [`CC/`](CC/) | [Registro](CC/GUIA_PRUEBA.md) · [Flujo completo](CC/FLUJO_PRUEBA.md) | FO-PB-501-A + FO-PB-502 | No | Sí |
| **MFS** (Manejo Forestal Sustentable) | [`MFS/`](MFS/) | [Registro](MFS/GUIA_PRUEBA.md) · [Flujo completo](MFS/FLUJO_PRUEBA.md) | FO-PB-501-B + FO-PB-502 | Sí | Sí |
| **PS** (Plantaciones Sustentables) | [`PS/`](PS/) | [Registro](PS/GUIA_PRUEBA.md) · [Flujo completo](PS/FLUJO_PRUEBA.md) | FO-PB-501-A + FO-PB-502 | No | Sí |
| **RHF** (Restauración Hidrológico-Forestal) | [`RHF/`](RHF/) | [Registro](RHF/GUIA_PRUEBA.md) · [Flujo completo](RHF/FLUJO_PRUEBA.md) | FO-PB-501-A + FO-PB-502 | Sí | Sí |
| **PSA** (Pago por Servicios Ambientales Hidrológicos (PSAHEM)) | [`PSA/`](PSA/) | [Registro](PSA/GUIA_PRUEBA.md) · [Flujo completo](PSA/FLUJO_PRUEBA.md) | FO-PB-501-A + FO-PB-502 | Sí | Sí |
| **PEG** (Programa Estatal de Guardabosques (PEG)) | [`PEG/`](PEG/) | [Registro](PEG/GUIA_PRUEBA.md) · [Flujo completo](PEG/FLUJO_PRUEBA.md) | SOLICITUD-PEG (sin FO-PB-502) | No | No |

## Autoridad Certificadora (AC) y pares e.firma X.509 de prueba (RSA-2048 local)

- **AC de confianza de prueba (solo certificado público, montada únicamente en desarrollo/pruebas en `ac_prueba/`, W-03):** [`firma_electronica/ac_prueba/ac_prueba_probosque.cer`](firma_electronica/ac_prueba/ac_prueba_probosque.cer) (`AC DE PRUEBA PROBOSQUE EDOMEX`)
- **Par servidor público (`del_amecameca`, para acuses de recepción):** [`firma_electronica/certificado_prueba_probosque.cer`](firma_electronica/certificado_prueba_probosque.cer) + [`firma_electronica/llave_privada_prueba_probosque.key`](firma_electronica/llave_privada_prueba_probosque.key) (serie `00001000000700002026`, `LAURA MENDOZA RUIZ`, RFC `MERL820418AB1`)
- **Par beneficiario (caso CC, para firma de contrato HU-3.3):** [`firma_electronica/certificado_beneficiario_CC.cer`](firma_electronica/certificado_beneficiario_CC.cer) + [`firma_electronica/llave_privada_beneficiario_CC.key`](firma_electronica/llave_privada_beneficiario_CC.key) (serie `00001000000700002027`, `CARLOS ALBERTO MENDOZA SOTO`, RFC `MESC8406204A1`)
- **Prueba negativa (autofirmado, rechazado por `V-01`):** `firma_electronica/certificado_autofirmado_invalido.cer` + `llave_privada_autofirmado_invalido.key`
- **Contraseña de prueba de todos los `.key`:** **`Probosque2026`** *(uso exclusivamente local de pruebas; nunca usar en producción)*

Para regenerar toda esta carpeta y la AC de prueba en cualquier momento (dentro de un entorno con `cryptography`, por ejemplo el contenedor Docker): `python herramientas/generar_datos_prueba_programas.py`.
