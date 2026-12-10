"""HU-2.3 · Formularios de la sesión de aprobación."""
from django import forms

from ..aprobacion import SENTIDOS_VOTACION
from ..models import ResultadoListado
from .base import Bs


class PropuestaForm(Bs, forms.Form):
    presupuesto = forms.DecimalField(
        label="Recurso disponible ($)", required=False, max_digits=14, decimal_places=2, min_value=0,
        help_text="Dinero del ejercicio para esta sesión: las factibles entran a Beneficiarias en orden hasta agotarlo.")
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
    resultado = forms.ChoiceField(label="Listado", choices=ResultadoListado.choices,
                                  help_text="Beneficiarias (aprobado) o lista de espera.")
    orden = forms.IntegerField(label="Lugar en el listado", required=False, min_value=1,
                               help_text="Posición del expediente en el listado aprobado; 1 es el primero.")
    motivo = forms.CharField(label="Motivo del ajuste", max_length=500,
                             help_text="Por qué el Comité cambia la propuesta; queda como constancia en el acta.")


class ActaForm(Bs, forms.Form):
    """B-10: asistentes en lista (de los integrantes de la sesión), quórum calculado con ella y votación con opciones
    fijas. Si las Reglas no traen a los integrantes (PSAHEM), los asistentes se escriben y el quórum se marca."""
    asistente = forms.MultipleChoiceField(label="Asistentes registrados", required=False,
                                          widget=forms.CheckboxSelectMultiple)
    asistentes_texto = forms.CharField(
        label="Asistentes registrados", required=False, max_length=1000,
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Nombres y cargo de los integrantes presentes"}))
    quorum_verificado = forms.BooleanField(
        label="Se verificó el quórum legal conforme al Reglamento Interno del Comité", required=False, initial=False)
    sentido = forms.ChoiceField(label="Sentido de la votación", choices=SENTIDOS_VOTACION, widget=forms.RadioSelect)
    a_favor = forms.IntegerField(label="A favor", required=False, min_value=0)
    en_contra = forms.IntegerField(label="En contra", required=False, min_value=0)
    abstenciones = forms.IntegerField(label="Abstenciones", required=False, min_value=0)
    autoriza_publicacion = forms.BooleanField(
        label="El Comité autoriza publicar los listados en las Delegaciones y en la página de PROBOSQUE", required=False)
    observaciones = forms.CharField(label="Observaciones del acta (opcional)", required=False,
                                    widget=forms.Textarea(attrs={"rows": 2}))

    def __init__(self, *args, integrantes=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.integrantes = list(integrantes)
        self.con_lista = any(x["voto"] for x in self.integrantes)
        self.fields["asistente"].choices = [(x["clave"], f"{x['caracter']}: {x['nombre']}") for x in self.integrantes]
        for campo in ("a_favor", "en_contra", "abstenciones"):
            self.fields[campo].widget.attrs.update({"class": "form-control form-control-sm", "style": "width: 6rem"})

    def clean(self):
        datos = super().clean()
        if self.con_lista and not datos.get("asistente"):
            self.add_error("asistente", "Agregue a la lista a los integrantes presentes.")
        if not self.con_lista:
            if not (datos.get("asistentes_texto") or "").strip():
                self.add_error("asistentes_texto", "Escriba los asistentes de la sesión.")
            if not datos.get("quorum_verificado"):
                self.add_error("quorum_verificado", "Verifique el quórum legal del Comité.")
        if datos.get("sentido") == "mayoria" and datos.get("a_favor") is None:
            self.add_error("a_favor", "Indique cuántos votos hubo a favor.")
        return datos

    def para_servicio(self):
        d = self.cleaned_data
        votacion = {"sentido": d["sentido"]}
        if d["sentido"] == "mayoria":
            votacion.update({k: d.get(k) or 0 for k in ("a_favor", "en_contra", "abstenciones")})
        if self.con_lista:
            return {"asistentes": list(d["asistente"]), "votacion": votacion}
        return {"asistentes": d["asistentes_texto"], "quorum_verificado": True, "votacion": votacion}
