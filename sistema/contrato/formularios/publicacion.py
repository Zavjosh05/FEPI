"""HU-3.1 · Formularios de la publicación y de la entrega de notificaciones."""
from django import forms

from django.utils import timezone

from nucleo.models import MedioNotificacion

from .base import Bs


def ahora_local():
    """Valor inicial visible del campo: la hora del centro de México al abrir la pantalla, que la persona confirma o
    corrige (W-77)."""
    return timezone.localtime().replace(microsecond=0)


class PublicarForm(Bs, forms.Form):
    lugares = forms.CharField(
        label="Dónde se publica", required=False, widget=forms.Textarea(attrs={"rows": 2}),
        help_text="Si se deja vacío: página de PROBOSQUE, Oficinas Centrales y Delegaciones Regionales Forestales.")


class EntregaForm(Bs, forms.Form):
    medio = forms.ChoiceField(label="Medio", choices=MedioNotificacion.choices, initial=MedioNotificacion.PERSONAL)
    fecha_hora = forms.DateTimeField(
        label="Fecha y hora de la notificación", required=False, initial=ahora_local,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local", "step": "1"}, format="%Y-%m-%dT%H:%M:%S"),
        help_text="Cuándo se notificó a la persona. Fuera de la demostración no puede ser futura ni anterior al envío. Con «Correo electrónico» "
                  "déjela vacía para que el sistema mande el aviso y registre la hora del envío, o escríbala para "
                  "registrar un correo que ya envió.")
    observaciones = forms.CharField(label="Observaciones", required=False, widget=forms.Textarea(attrs={"rows": 2}))

    def clean(self):
        datos = super().clean()
        # W-77: una notificación hecha fuera del sistema no se registra sin su fecha y hora (antes tomaba «ahora»).
        if datos.get("medio") and datos["medio"] != MedioNotificacion.CORREO and not datos.get("fecha_hora") \
                and "fecha_hora" not in self.errors:
            self.add_error("fecha_hora", "Escriba la fecha y la hora en que se notificó a la persona.")
        return datos
