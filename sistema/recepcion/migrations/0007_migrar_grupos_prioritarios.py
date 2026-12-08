"""Migración de datos (Paso 09, Punto 3): convierte grupo_prioritario único en lista grupos_prioritarios."""
from django.db import migrations


def migrar_grupos_a_lista(apps, schema_editor):
    Expediente = apps.get_model("nucleo", "Expediente")
    for exp in Expediente.objects.only("id", "datos_solicitud").iterator():
        datos = exp.datos_solicitud or {}
        if "grupo_prioritario" in datos and "grupos_prioritarios" not in datos:
            val = (datos.get("grupo_prioritario") or "ninguno").strip()
            datos["grupos_prioritarios"] = [val] if val else ["ninguno"]
            Expediente.objects.filter(pk=exp.pk).update(datos_solicitud=datos)


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("recepcion", "0006_migrar_sin_num_int"),
    ]

    operations = [
        migrations.RunPython(migrar_grupos_a_lista, noop),
    ]
