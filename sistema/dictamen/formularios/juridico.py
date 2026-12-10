"""HU-2.2 · Formularios del dictamen jurídico y de los catálogos de incumplimiento."""
from django import forms

from nucleo.models import Municipio

from ..models import PersonaIncumplida, PredioSancionado, ResultadoJuridico
from .base import Bs


SI_NO = [("si", "Sí"), ("no", "No")]


class DictamenJuridicoForm(Bs, forms.Form):
    # Propiedad o legal posesión del predio (B-09: va en el renglón del documento de propiedad)
    tipo_documento = forms.ChoiceField(label="Tipo de documento")
    titular_coincide = forms.ChoiceField(label="¿Está a nombre del titular?", choices=SI_NO, widget=forms.RadioSelect)
    superficie_documento_ha = forms.DecimalField(label="Superficie que ampara (ha)", required=False,
                                                 min_value=0, decimal_places=4, max_digits=12)
    vigente_hasta = forms.DateField(label="Vigente hasta", required=False,
                                    widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    fecha_documento = forms.DateField(label="Fecha del documento", required=False,
                                      widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    hay_conflicto = forms.BooleanField(
        label="Hay evidencia de conflicto de propiedad, posesión o representación (la solicitud es inelegible)",
        required=False)
    observaciones_propiedad = forms.CharField(label="Observaciones (opcional)", required=False,
                                              widget=forms.Textarea(attrs={"rows": 2}))
    # Resultado
    resultado = forms.ChoiceField(label="Resultado del dictamen jurídico", choices=ResultadoJuridico.choices,
                                  widget=forms.RadioSelect)
    motivo = forms.CharField(label="Motivo", widget=forms.Textarea(attrs={"rows": 3}))

    def __init__(self, *args, tipos_documento=(), pide_superficie=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.tipos_vigencia = {t["clave"] for t in tipos_documento if t.get("requiere_vigencia")}
        self.fields["tipo_documento"].choices = [("", "— Elija —")] + [(t["clave"], t["nombre"]) for t in tipos_documento]
        if not pide_superficie:
            del self.fields["superficie_documento_ha"]  # B-09: PEG no pide hectáreas

    def propiedad(self):
        d = self.cleaned_data
        con_vigencia = d["tipo_documento"] in self.tipos_vigencia
        return {"tipo_documento": d["tipo_documento"], "titular_coincide": d["titular_coincide"] == "si",
                "superficie_documento_ha": d.get("superficie_documento_ha"),
                "vigente_hasta": d.get("vigente_hasta") if con_vigencia else None,
                "fecha_documento": d.get("fecha_documento") if con_vigencia else None,
                "sin_conflicto": not d.get("hay_conflicto"), "observaciones": d.get("observaciones_propiedad", "")}


class PersonaIncumplidaForm(Bs, forms.ModelForm):
    class Meta:
        model = PersonaIncumplida
        fields = ["nombre", "curp", "rfc", "programa", "anio", "motivo", "acuerdo", "fecha_inscripcion"]
        widgets = {"motivo": forms.Textarea(attrs={"rows": 2}), "fecha_inscripcion": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["programa"].required = False
        self.fields["anio"].required = False


class PredioSancionadoForm(Bs, forms.ModelForm):
    folio_predio = forms.CharField(label="Folio de solicitud (opcional, para ligar al predio)", required=False)

    class Meta:
        model = PredioSancionado
        fields = ["descripcion_predio", "municipio", "tipo", "descripcion", "autoridad", "fecha"]
        widgets = {"descripcion": forms.Textarea(attrs={"rows": 2}), "fecha": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["municipio"].queryset = Municipio.objects.all()
        self.fields["municipio"].required = False
