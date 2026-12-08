"""Migración de datos (Paso 08, DEC-2): convierte sin_num_int=True en dom_num_int vacío."""
from django.db import migrations


def limpiar_sin_num_int(apps, schema_editor):
    Expediente = apps.get_model("nucleo", "Expediente")
    for exp in Expediente.objects.only("id", "datos_solicitud").iterator():
        datos = exp.datos_solicitud or {}
        f502 = datos.get("fo_pb_502")
        if isinstance(f502, dict) and "sin_num_int" in f502:
            if f502.get("sin_num_int"):
                f502["dom_num_int"] = ""
            f502.pop("sin_num_int", None)
            datos["fo_pb_502"] = f502
            Expediente.objects.filter(pk=exp.pk).update(datos_solicitud=datos)


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("recepcion", "0005_visita_campo"),
        ("nucleo", "0016_procesos_tecnico_firma_solicitud"),
    ]

    operations = [
        migrations.RunPython(limpiar_sin_num_int, noop),
    ]
