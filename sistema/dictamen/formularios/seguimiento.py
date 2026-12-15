"""HU-2.4 · Formulario de acuerdos de seguimiento (incidentes y reasignaciones)."""
from django import forms

from nucleo.models import Expediente, Unidad

from .base import Bs


class AcuerdoForm(Bs, forms.Form):
    tipo = forms.ChoiceField(label="Tipo de acuerdo")
    causa = forms.CharField(label="Causa del incidente", required=False, widget=forms.Textarea(attrs={"rows": 2}),
                            help_text="Escrito de desistimiento, dictamen, aviso de la Delegación… Obligatoria en los incidentes.")
    descripcion = forms.CharField(label="Acuerdo", widget=forms.Textarea(attrs={"rows": 2}))
    expedientes = forms.ModelMultipleChoiceField(label="Expedientes a los que aplica", queryset=Expediente.objects.none(),
                                                 widget=forms.SelectMultiple(attrs={"size": 6}), required=False,
                                                 help_text="En la autorización de publicación se toman los del acta.")
    sesion_autorizada = forms.ModelChoiceField(label="Sesión de aprobación cuya publicación se autoriza", required=False,
                                               queryset=None, empty_label="— Solo para la autorización de publicación —")
    unidad_responsable = forms.ModelChoiceField(label="Área que debe cumplirlo", queryset=Unidad.objects.filter(activa=True),
                                                required=False, help_text="Vacío = la que corresponde al tipo de acuerdo.")
    ministracion = forms.IntegerField(label="Ministración (PSAHEM)", required=False, min_value=1)
    periodo = forms.CharField(label="Periodo de reportes (PEG)", required=False, max_length=40)

    def __init__(self, *args, sesion=None, tipos=(), **kwargs):
        super().__init__(*args, **kwargs)
        from ..deshacer import sesiones_por_autorizar
        from ..models import SesionComite

        self.fields["tipo"].choices = [(t["clave"], t["nombre"]) for t in tipos]
        self.fields["sesion_autorizada"].queryset = (sesiones_por_autorizar(sesion.ejercicio) if sesion is not None
                                                     else SesionComite.objects.none())
        self.fields["sesion_autorizada"].label_from_instance = (
            lambda s: f"{s.numero} · acta del {s.acta_fecha:%d/%m/%Y}" if s.acta_fecha else s.numero)
        if sesion is not None:
            self.fields["expedientes"].queryset = (Expediente.objects.filter(ejercicio=sesion.ejercicio)
                                                   .exclude(estado__clave__in=["recibida", "faltantes", "desechada", "baja"])
                                                   .select_related("predio", "estado").order_by("estado__orden", "folio"))
            self.fields["expedientes"].label_from_instance = lambda e: f"{e.folio} · {e.predio.nombre} ({e.estado})"
