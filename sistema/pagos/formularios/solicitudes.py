"""HU-5.1 · Formularios: comprobante de la cuenta bancaria y envío de la solicitud."""
from django import forms

from nucleo.archivos import campo_archivo

from ..cuentas import normalizar
from .base import Bs


class ComprobanteForm(Bs, forms.Form):
    archivo = campo_archivo("Comprobante de la cuenta bancaria (PDF, JPG o PNG)")
    numero_cuenta = forms.CharField(label="Número de cuenta", required=False, max_length=40,
                                    widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "off",
                                                                  "aria-describedby": "estado-cuenta"}))
    revisada = forms.BooleanField(required=False, widget=forms.HiddenInput)
    descripcion = forms.CharField(label="Descripción", required=False, max_length=250,
                                  help_text="Opcional: banco o nota (un cambio de cuenta se registra con un comprobante nuevo).")

    def clean_numero_cuenta(self):
        numero = normalizar(self.cleaned_data["numero_cuenta"])
        if self.cleaned_data["numero_cuenta"] and (not numero.isascii() or not numero.isdigit() or len(numero) == 18):
            raise forms.ValidationError("Escriba el número de cuenta con dígitos. No capture la CLABE de 18 dígitos.")
        return numero


class EnvioForm(Bs, forms.Form):
    observaciones = forms.CharField(label="Observaciones", required=False, widget=forms.Textarea(attrs={"rows": 2}))
