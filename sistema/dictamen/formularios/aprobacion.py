"""HU-2.3 · Formularios de la sesión de aprobación."""
from django import forms

from ..models import ResultadoListado
from .base import Bs


class PropuestaForm(Bs, forms.Form):
    presupuesto = forms.DecimalField(label="Recurso disponible ($)", required=False, max_digits=14, decimal_places=2,
                                     min_value=0, help_text="Indique el recurso disponible o confirme la casilla sin tope.")
    confirmar_sin_presupuesto = forms.BooleanField(
        label="Confirmar propuesta sin tope presupuestal (todas las factibles pasan a Beneficiarias sin lista de espera)",
        required=False,
    )

    def clean(self):
        datos = super().clean()
        if datos.get("presupuesto") is None and not datos.get("confirmar_sin_presupuesto"):
            raise forms.ValidationError(
                "Capture el recurso disponible ($) o marque la confirmación expresa para aprobar todas las factibles sin tope."
            )
        return datos


class AjusteForm(Bs, forms.Form):
    resultado = forms.ChoiceField(label="Listado", choices=ResultadoListado.choices)
    orden = forms.IntegerField(label="Lugar", required=False, min_value=1)
    motivo = forms.CharField(label="Motivo del ajuste del Comité", max_length=500)


class ActaForm(Bs, forms.Form):
    quorum_verificado = forms.BooleanField(
        label="Se verificó quórum legal de los integrantes del Comité (ROP 9.4)", required=False, initial=True,
    )
    asistentes = forms.CharField(
        label="Asistentes registrados (Presidencia, Secretaría Técnica y Vocales)", required=False, max_length=1000,
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Nombres o cargos de integrantes presentes"}),
    )
    votacion = forms.CharField(
        label="Sentido de la votación", required=False, max_length=250,
        widget=forms.TextInput(attrs={"placeholder": "Ej. Aprobado por unanimidad / Mayoría (5 a favor, 0 en contra)"}),
    )
    autoriza_publicacion = forms.BooleanField(
        label="El Comité autoriza publicar los listados en las Delegaciones y en la página de PROBOSQUE", required=False)
    observaciones = forms.CharField(label="Observaciones del acta", required=False, widget=forms.Textarea(attrs={"rows": 2}))
