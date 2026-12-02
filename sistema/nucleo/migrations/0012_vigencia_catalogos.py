from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("nucleo", "0011_ejercicio_vigencia")]

    operations = [
        migrations.AddField(
            model_name=modelo,
            name="vigente",
            field=models.BooleanField(default=True, help_text="Incluido en las reglas actuales del ejercicio."),
        )
        for modelo in ("tipopersona", "modalidad", "requisito")
    ]
