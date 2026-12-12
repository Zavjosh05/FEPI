"""Formularios comunes de las sesiones del Comité (convocatoria y documentos)."""
from django import forms

from nucleo.archivos import campo_archivo

from nucleo.models import Ejercicio

from ..models import CaracterSesion, TipoSesion
from .base import Bs


FALTA_FECHA = "Indique la fecha y hora de la sesión."


class SesionForm(Bs, forms.Form):
    ejercicio = forms.ModelChoiceField(label="Programa y ejercicio", queryset=Ejercicio.objects.none(), empty_label=None)
    tipo = forms.ChoiceField(label="Tipo de sesión", choices=TipoSesion.choices)
    caracter = forms.ChoiceField(label="Carácter", choices=CaracterSesion.choices)
    fecha_hora = forms.DateTimeField(label="Fecha y hora de la sesión",
                                     widget=forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
                                     input_formats=["%Y-%m-%dT%H:%M"])
    lugar = forms.CharField(label="Lugar o plataforma digital", max_length=250)
    capacidad = forms.IntegerField(
        label="Capacidad máxima de expedientes (opcional)", required=False, min_value=1,
        help_text="Cuántos expedientes alcanza a revisar el Comité en esta sesión; en blanco, sin límite.")
    orden_del_dia = forms.CharField(label="Orden del día (un punto por renglón)", widget=forms.Textarea(attrs={"rows": 5}))
    inmediata = forms.BooleanField(
        label="Sesión inmediata (solo demostración)", required=False,
        help_text="Convoca y permite registrar el acta en este momento, sin la anticipación de las Reglas. La sesión, "
                  "el acta y su PDF quedan marcados como demostrativos.")
    presupuesto = forms.DecimalField(
        label="Recurso disponible ($) (opcional)", required=False, max_digits=14, decimal_places=2, min_value=0,
        help_text="Solo en la sesión inmediata de aprobación: con él se arma de una vez la propuesta de listados; en blanco, sin tope.")

    def __init__(self, *args, demostracion=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not demostracion:
            # B-10 (S-3): sin demostración la opción no existe
            del self.fields["inmediata"]
            del self.fields["presupuesto"]
        # Con la demostración la fecha depende de «Sesión inmediata»: la pantalla la pide y ``clean`` la valida (RU-13).
        self.fields["fecha_hora"].required = not demostracion
        self.fields["fecha_hora"].error_messages["required"] = FALTA_FECHA
        self.fields["ejercicio"].queryset = Ejercicio.objects.filter(vigente=True).select_related("programa")
        self.fields["ejercicio"].label_from_instance = lambda e: f"{e.programa.nombre} {e.anio}"

    def clean(self):
        datos = super().clean()
        if not datos.get("inmediata") and not datos.get("fecha_hora") and "fecha_hora" not in self.errors:
            self.add_error("fecha_hora", FALTA_FECHA)
        return datos


class DocumentoSesionForm(Bs, forms.Form):
    nombre = forms.CharField(label="Nombre del documento", max_length=250, required=False)
    archivo = campo_archivo("Archivo (PDF, JPG o PNG)", required=True)
