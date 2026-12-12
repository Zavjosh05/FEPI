"""Migración de datos (U09, RU-02): regulariza los documentos que genera el sistema y quedaron «Sin revisar».

La Solicitud Única (FO-PB-501), el FO-PB-502 y la declaratoria no se adjuntan: el sistema los genera con los datos del
expediente (vistas ``fo_pb_502_pdf`` y ``solicitud_generada_pdf``), así que existen para todo folio registrado. Los
expedientes registrados por servicio antes de U09 (entre ellos Los Ocotes, de la demostración) dejaron esas filas en
«pendiente», sin botón para revisarlas, y el envío a la Dirección quedaba bloqueado.

Solo cambia las filas de requisitos generados (``datos/formatos_documentos.json``) que siguen «pendiente», sin archivo
y sin documentación en PROBOSQUE. No toca los faltantes explícitos ni las condiciones sin archivo. Cada cambio deja un
evento ``regularizacion_requisito`` en la bitácora del expediente con el valor anterior y el nuevo. Es idempotente y se
revierte con los mismos eventos.
"""
from django.db import migrations
from django.utils import timezone

MARCA = "U09"
TIPO_EVENTO = "regularizacion_requisito"


def _generados_por_programa():
    from convocatorias.documentos_formato import claves_generadas_sistema, tabla_formatos_documentos

    programas = set()
    for g in tabla_formatos_documentos().get("documentos_generados_sistema", []):
        programas.update((g.get("requisitos") or {}).keys())
    return {p: claves_generadas_sistema(p) for p in programas}


def regularizar(apps, schema_editor):
    RevisionRequisito = apps.get_model("recepcion", "RevisionRequisito")
    Evento = apps.get_model("nucleo", "Evento")
    generados = _generados_por_programa()
    ahora = timezone.now()
    candidatas = (
        RevisionRequisito.objects
        .filter(estado="pendiente", documento__isnull=True, en_archivo_probosque=False)
        .select_related("requisito", "expediente__ejercicio__programa")
    )
    for rev in candidatas.iterator():
        clave = rev.requisito.clave
        if clave not in generados.get(rev.expediente.ejercicio.programa.clave, set()):
            continue
        Evento.objects.create(
            expediente_id=rev.expediente_id, usuario=None, unidad=None, fecha_hora=ahora, tipo=TIPO_EVENTO,
            descripcion=(f"{clave}: de «Sin revisar» a «Entregado». Documento generado por el sistema con los datos "
                         f"del registro (regularización {MARCA})."),
            datos={
                "regularizacion": MARCA, "requisito": clave, "revision": rev.pk,
                "antes": "pendiente", "despues": "entregado",
                "revisado_en_antes": rev.revisado_en.isoformat() if rev.revisado_en else None,
                "revisado_por_antes": rev.revisado_por_id,
            },
        )
        RevisionRequisito.objects.filter(pk=rev.pk).update(estado="entregado", revisado_en=ahora)


def revertir(apps, schema_editor):
    from django.utils.dateparse import parse_datetime

    RevisionRequisito = apps.get_model("recepcion", "RevisionRequisito")
    Evento = apps.get_model("nucleo", "Evento")
    eventos = Evento.objects.filter(tipo=TIPO_EVENTO, datos__regularizacion=MARCA)
    for ev in eventos.iterator():
        antes = ev.datos.get("revisado_en_antes")
        (RevisionRequisito.objects
         .filter(pk=ev.datos.get("revision"), estado="entregado", documento__isnull=True)
         .update(estado="pendiente", revisado_en=parse_datetime(antes) if antes else None,
                 revisado_por_id=ev.datos.get("revisado_por_antes")))
    eventos.delete()


class Migration(migrations.Migration):
    dependencies = [
        ("recepcion", "0010_visita_confirmaciones_campo"),
        ("nucleo", "0022_tecnico_cola_disponibilidad"),
    ]

    operations = [
        migrations.RunPython(regularizar, revertir),
    ]
