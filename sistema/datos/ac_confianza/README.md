# Autoridades Certificadoras (AC) de confianza para e.firma (V-01, W-03)

Por seguridad (`W-03`), esta carpeta **no incluye certificados de prueba** y `EFIRMA_AC_DIR` está vacío por omisión en
`sistema/probosque/settings.py`: sin certificados de AC configurados, el sistema rechaza cualquier certificado e.firma.

## En producción

1. Copie los certificados públicos (`.cer` DER o `.pem`) de las Autoridades Certificadoras del SAT a un directorio de
   solo lectura en el servidor (nunca guarde llaves privadas `.key` aquí).
2. Configure `EFIRMA_AC_DIR=/ruta/a/ac_sat` en `.env`.

## En desarrollo y pruebas locales

`sistema/docker-compose.yml` monta en solo lectura únicamente la AC de prueba desde
`datos_prueba_programas/firma_electronica/ac_prueba/` en `/srv/ac_prueba` y establece `EFIRMA_AC_DIR=/srv/ac_prueba`.
Ese certificado nunca debe instalarse en un servidor de producción.
