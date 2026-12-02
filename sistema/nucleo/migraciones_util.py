"""Auxiliares de las migraciones de la consolidación 3FN (D-50): trasladan los datos de las tablas que se eliminan a las
que las absorben, para que una base con datos (la demostración o la de cada integrante) migre sin perder registros."""
from django.db import migrations


def inmediatas(schema_editor):
    """Revisa las llaves foráneas al terminar cada sentencia y no al confirmar: Postgres no deja alterar una tabla con
    revisiones pendientes en la misma transacción («pending trigger events»)."""
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("SET CONSTRAINTS ALL IMMEDIATE")


def ordenar(operaciones, origen, *pasos):
    """Reordena las operaciones generadas: primero los cambios a las tablas que se quedan (campos nuevos o que dejan de
    ser obligatorios), luego ``pasos`` (el traslado de datos) y al final lo que quita las tablas de ``origen`` (nombres
    de modelo en minúsculas; sus tablas de historial van con ellas). Los campos que se agregan van siempre antes del
    traslado, aunque sean de una tabla de origen (sirven de puente)."""

    def de_origen(op):
        if isinstance(op, migrations.DeleteModel):
            return True
        if isinstance(op, (migrations.AddField, migrations.AlterField, migrations.CreateModel,
                           migrations.AlterModelOptions)):
            return False
        nombre = (getattr(op, "model_name", None) or getattr(op, "name", "")).lower()
        return nombre.removeprefix("historical") in origen

    return [op for op in operaciones if not de_origen(op)] + list(pasos) + [op for op in operaciones if de_origen(op)]


def unidad_de(apps, usuario_id):
    Usuario = apps.get_model("nucleo", "Usuario")
    return Usuario.objects.filter(pk=usuario_id).values_list("unidad_id", flat=True).first()
