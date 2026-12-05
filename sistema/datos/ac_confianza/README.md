# Autoridades Certificadoras (AC) de confianza para e.firma local (V-01)

Esta carpeta contiene **exclusivamente certificados públicos** (`.cer` / `.pem` / `.crt`) de las Autoridades Certificadoras (AC) que el sistema acepta al validar firmas electrónicas X.509 (`nucleo/firma_electronica.py`). **Nunca** coloque llaves privadas (`.key`) en esta carpeta.

- **En demostración y pruebas locales:** contiene `ac_prueba_probosque.cer`, la AC de prueba que emite los certificados de `datos_prueba_programas/firma_electronica/`.
- **En producción:** elimine `ac_prueba_probosque.cer` y coloque los certificados públicos oficiales de las AC del SAT (o apunte la variable de entorno `EFIRMA_AC_DIR` a la carpeta de producción con dichos certificados), sin modificar el código del sistema.
