# Pruebas con archivos fuera de plazo

## Qué se puede probar

La demostración permite retomar un expediente en otra fecha sin cambiar el reloj ni modificar las Reglas de Operación. La fecha capturada describe el hecho o el documento. El servidor estampa en el acuse el momento en que lo expide. La interfaz muestra la hora del centro de México.

| Paso | Comportamiento en la demostración |
| --- | --- |
| Registro y actualización | Admite ejemplos vencidos, representación vencida y fechas de expedición fuera del periodo. Conserva la fecha requerida. |
| Campo y Comité | Permite programar y registrar visitas, subir el polígono, cerrar la sesión de seguimiento y publicar resultados con el acta aprobada aunque cambie el reloj del escenario. |
| Contrato y planta | Permite capturar la notificación y la firma, retomar un vale pendiente y registrar la salida de planta sin esperar una fecha. |
| Ejecución y pagos | Permite entregar avisos y comprobaciones, verificar, registrar pagos y tramitar cheques aunque el ejemplo esté fuera de plazo. |
| Guardabosques | Los meses configurados están disponibles con contrato firmado. Solo se envían reportes revisados y evaluados. El paso del tiempo por sí solo no genera ausencias. Para confirmar un depósito se puede adjuntar el acuse firmado o generar la constancia del portal. |

Se conservan los permisos, los formatos, las fechas válidas, la firma electrónica, las etapas previas y los cierres. Un envío al CASPEG ya cerrado no se reabre. Para practicar una corrección, usa un periodo devuelto aún sin enviar al CASPEG. Un vale surtido no se puede surtir dos veces.

## Cómo reproducirlo

1. En una base de demostración, activa `CARGAR_DEMO=1` y `VIGENCIA_PRUEBAS=1`. Reinicia el servicio. Tras iniciar sesión debe aparecer el aviso de demostración. El piloto independiente de PEG no sustituye la vigencia de pruebas.
2. En [PS](../../sistema/scripts_prueba/PS/por_folio.bat), consulta el estado de un folio de prueba. Avanza a `vale`, registra la salida en vivero y revisa el acuse. En [PEG](../../sistema/scripts_prueba/PEG/por_folio.bat), elige un folio autorizado, la ministración y el punto `enviado`. Desde el portal confirma el depósito y consulta el archivo resultante.
3. Para probar ambos caminos usa dos depósitos pendientes distintos. Adjunta el archivo en uno y deja el campo vacío en el otro. Verifica que ambos quedan pendientes de verificación. La emisión de la constancia no acredita por sí sola el pago.
4. Para operación oficial fija `CARGAR_DEMO=0`, `VIGENCIA_PRUEBAS=0` y `PILOTO_SIN_FECHAS=0`. Reinicia el servicio. Usa una base separada de los ejemplos.

Los scripts por folio cubren PS y PEG del ejercicio 2026. Hay scripts por etapa para los seis programas. El avance de cada folio se conserva aunque otro falle. Consulta el estado antes de repetir el lote. Los puntos de respaldo y recuperación requieren Docker.

## Propuesta para operación oficial, pendiente de autorización

Cuando las reglas del programa lo permitan, ofrecer «Recibir fuera de plazo» a personal autorizado. Guardar el archivo como nueva versión con su huella, fecha declarada, plazo aplicable, hora del servidor, motivo, folio y persona que recibe. Emitir un acuse de recepción con la leyenda «Pendiente de revisión». Conservar el vencimiento original y el documento anterior.

El área responsable que designe PROBOSQUE revisaría la excepción y registraría su decisión y fundamento. Hasta que se acepte, el archivo no cubriría el requisito, reabriría una evaluación ni habilitaría pagos. Antes de habilitarlo habría que acordar los documentos y las etapas elegibles y quién puede resolver por programa. Esta opción queda como propuesta.

## Verificación local del 16 de diciembre

Base `dc688d82`, computadora 4, PostgreSQL de pruebas separado. El selector `python herramientas/pruebas_afectadas.py --base dc688d82 --solo-rutas` recomienda la batería del sistema por el método del vale. Se ejecutaron pruebas mínimas en el entorno nativo. No se ejecutó la batería completa ni un recorrido con navegador.

- La primera ejecución reprodujo tres fallos en el vale de PS, la vigencia de documentos y el calendario de PEG. En la primera repetición pasaron dos. La prueba de PEG requirió volver a iniciar sesión al simular el salto de año.
- Pasaron 16 casos de PS, PEG, reportes, cargas y calendario oficial, 7 de los demás flujos y del piloto, 5 de fechas de publicación, pagos, cheques y planta, y 5 de scripts. Total de 33 casos distintos.
- Se repitieron las dos variantes de acuse con `PDF_REAL=1 python -m pytest -q pruebas/test_portal_peg_depositos.py -k demo_recibe_acuse_firmado_o_genera_constancia` desde `sistema/`. Ambas pasaron.
- `manage.py check` y `manage.py makemigrations --check --dry-run` sin incidencias. Los lanzadores de Windows listaron PS y PEG y la consulta conjunta de estado respondió sin escribir en la demostración.
