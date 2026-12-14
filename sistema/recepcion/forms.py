from django import forms

from nucleo.archivos import DOCUMENTOS, GEOGRAFICOS, campo_archivo
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from nucleo import reglas
from nucleo.models import (
    Ejercicio, Expediente, Modalidad, Municipio, Predio, Tecnico, TipoPersona, TipoPersonaGeneral, TipoTecnico,
)

from . import continuidad, formularios_dinamicos
from .models import EstadoRevision, LevantadoPor, ResultadoVisita


class Bs:
    """Agrega las clases de Bootstrap a los campos."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            w = campo.widget
            if isinstance(w, (forms.CheckboxInput, forms.RadioSelect)):
                w.attrs.setdefault("class", "form-check-input")
            elif isinstance(w, forms.Select):
                w.attrs.setdefault("class", "form-select")
            else:
                w.attrs.setdefault("class", "form-control")


class MunicipioDelegacionChoiceField(forms.ModelChoiceField):
    """Lista solo los municipios de la Delegación; si se fuerza otro en POST, indica qué Delegación lo atiende (A-05, P-73)."""

    def to_python(self, value):
        if value in self.empty_values:
            return None
        try:
            return super().to_python(value)
        except ValidationError:
            mun = (
                Municipio.objects.select_related("delegacion").filter(pk=value).first()
                if str(value).strip().isdigit()
                else None
            )
            if mun is not None:
                destino = mun.delegacion.nombre if mun.delegacion else "ninguna Delegación (municipio sin asignar)"
                detalle = ""
                if mun.delegacion:
                    tel = mun.delegacion.telefono or "S/N"
                    dom = mun.delegacion.domicilio or mun.delegacion.sede or ""
                    detalle = f" Dirección: {dom} Teléfono: {tel}." if dom else f" Teléfono: {tel}."
                raise ValidationError(
                    f"El predio está en {mun.nombre}, municipio que atiende {destino}.{detalle} "
                    "La solicitud debe presentarse en esa Delegación."
                )
            raise


class RegistroSolicitudForm(Bs, forms.Form):
    ejercicio = forms.ModelChoiceField(
        label="Programa y ejercicio", queryset=Ejercicio.objects.none(), empty_label=None,
        help_text="Solo aparecen los programas con reglas cargadas.",
    )
    tipo_persona = forms.ModelChoiceField(label="Tipo de persona", queryset=TipoPersona.objects.none())
    modalidad = forms.ModelChoiceField(label="Modalidad (tipo de superficie)", queryset=Modalidad.objects.none(),
                                       required=False)
    es_refrendo = forms.BooleanField(label="Es refrendo (persona beneficiaria del ejercicio anterior)", required=False)
    con_representante_legal = forms.BooleanField(label="Se solicita por medio de representante legal", required=False)
    folio_predio = forms.CharField(
        label="Folio de la solicitud del ejercicio anterior", required=False, max_length=40,
        help_text="Se llena al usar un resultado de la búsqueda. Si ya lo conoce, escríbalo (por ejemplo, CC-2025-AME-0001).",
    )
    folio_externo = forms.BooleanField(
        label="El folio anterior no está en el sistema (año sin digitalizar)", required=False)
    folio_externo_anio = forms.IntegerField(label="Año del folio anterior", required=False, min_value=1990)
    municipio = MunicipioDelegacionChoiceField(
        label="Municipio del predio",
        queryset=Municipio.objects.select_related("delegacion").order_by("nombre"),
    )
    nombre_predio = forms.CharField(label="Nombre del predio", max_length=200, required=False)
    localidad = forms.CharField(label="Localidad o paraje", max_length=200, required=False)
    superficie_solicitada_ha = forms.DecimalField(label="Superficie solicitada (ha)", max_digits=10, decimal_places=4,
                                                  required=False, min_value=0)
    solicitante_nombre = forms.CharField(label="Nombre de la persona solicitante o razón social", max_length=250,
                                         required=False)
    curp = forms.CharField(label="CURP", max_length=18, required=False)
    rfc = forms.CharField(label="RFC", max_length=13, required=False)
    representante = forms.CharField(label="Representante legal o comisariado", max_length=250, required=False)
    beneficiaria_nombre = forms.CharField(label="Nombre de la persona beneficiaria", max_length=250, required=False)
    beneficiaria_curp = forms.CharField(label="CURP", max_length=18, required=False)
    beneficiaria_telefono = forms.CharField(label="Teléfono", max_length=40, required=False)
    telefono = forms.CharField(label="Teléfono", max_length=40, required=False)
    correo = forms.EmailField(label="Correo electrónico", required=False)
    # A10: solo se muestran si ya hay otra solicitud del mismo año (``duplicados``).
    reingreso_acuerdo = forms.CharField(label="Acuerdo del CASPEG (número y fecha)", max_length=200, required=False)
    reingreso_causa = forms.CharField(label="Cómo se atendió la causa de la solicitud anterior", max_length=500,
                                      required=False)
    coincidencia_motivo = forms.CharField(label="En qué se distingue de la otra solicitud", max_length=500, required=False)
    observaciones = forms.CharField(label="Observaciones de la ventanilla", required=False, max_length=2000,
                                    widget=forms.Textarea(attrs={"rows": 2}))

    def __init__(self, *args, delegacion=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.delegacion = delegacion
        self.beneficiaria = None
        # Solo los programas en vigor hoy: entre su inicio y su fin del ejercicio (D-47).
        # Un programa desactivado por el administrador ya no recibe solicitudes (HU-8.3, AU-19).
        ejercicios = (Ejercicio.objects.filter(vigente=True, reglas_cargadas__isnull=False, programa__activo=True)
                      .filter(Ejercicio.en_vigor_el(timezone.localdate())).select_related("programa"))
        # Tampoco los que cerraron (o no abren todavía) su convocatoria (W-63); la ayuda del campo dice cuáles y por qué.
        from convocatorias.servicios import convocatoria_de, motivo_sin_recepcion

        cerrados = {e.pk: f"{e.programa.nombre} {e.anio}: {motivo}" for e in ejercicios
                    if (motivo := motivo_sin_recepcion(e))}
        ejercicios = ejercicios.exclude(pk__in=cerrados)
        sin_recepcion = "No reciben solicitudes. " + "; ".join(cerrados.values()) + "." if cerrados else ""
        self.fields["ejercicio"].help_text = sin_recepcion
        if sin_recepcion:
            self.fields["ejercicio"].error_messages["invalid_choice"] = f"Elija un programa con recepción abierta. {sin_recepcion}"
        self.fields["ejercicio"].queryset = ejercicios
        self.fields["ejercicio"].label_from_instance = lambda e: f"{e.programa.nombre} {e.anio}"
        ejercicio = None
        valor = self.data.get("ejercicio") if self.is_bound else self.initial.get("ejercicio")
        if valor:
            try:
                ejercicio = self.fields["ejercicio"].to_python(valor)
            except ValidationError:
                pass  # El formulario enlazado indicará si la elección es inválida.
        ejercicio = ejercicio or ejercicios.first()
        if ejercicio:
            self.ejercicio_actual = ejercicio
            self.config_programa = formularios_dinamicos.config_programa(ejercicio)
            self.fields["ejercicio"].initial = ejercicio.pk
            if ejercicio.periodo_texto:
                convocatoria = convocatoria_de(ejercicio)
                cierre = convocatoria.cierre_vigente if convocatoria else None
                periodo = (f"El programa recibe solicitudes hasta el {cierre:%d/%m/%Y}, cierre de su convocatoria."
                           if cierre else f"El programa recibe solicitudes {ejercicio.periodo_texto}.")
                self.fields["ejercicio"].help_text = f"{periodo} {sin_recepcion}".strip()
            qs_tp = reglas.tipos_persona_seleccionables(ejercicio)
            self.fields["tipo_persona"].queryset = qs_tp
            tp_actual = None
            val_tp = self.data.get("tipo_persona") if self.is_bound else self.initial.get("tipo_persona")
            if val_tp:
                try:
                    tp_actual = self.fields["tipo_persona"].to_python(val_tp)
                except ValidationError:
                    tp_actual = None
            self.tipo_persona_actual = tp_actual or qs_tp.first()
            self.beneficiaria = reglas.persona_beneficiaria_distinta(ejercicio)
            if self.beneficiaria:
                self.fields["beneficiaria_nombre"].label = f"Nombre: {self.beneficiaria['etiqueta']}"
            qs_mod = ejercicio.modalidades.filter(vigente=True, seleccionable=True)
            self.fields["modalidad"].queryset = qs_mod
            self.fields["modalidad"].required = qs_mod.exists()
            if not self.is_bound:
                # RU-08: con una sola opción no hay nada que elegir (PEG). Vale también al cambiar de programa, cuando
                # llega el valor del anterior, que aquí no existe.
                for nombre, opciones in (("tipo_persona", qs_tp), ("modalidad", qs_mod)):
                    unica = list(opciones[:2])
                    if len(unica) == 1:
                        self.initial[nombre] = unica[0].pk
            permite_ref = bool(self.config_programa.get("permite_refrendo", True))
            if not permite_ref:
                self.fields["es_refrendo"].initial = False
            fuente_ref = self.data if self.is_bound else self.initial
            es_ref_activo = permite_ref and (fuente_ref.get("es_refrendo") in ("on", "true", "1", True))
            self.es_refrendo_activo = es_ref_activo
            self.fields["folio_predio"].required = es_ref_activo
            if es_ref_activo and fuente_ref.get("folio_externo") in ("on", "true", "1", True):
                self.fields["folio_predio"].label = "Folio anterior, como aparece en el documento"
                self.fields["folio_predio"].help_text = ""
                self.fields["folio_externo_anio"].label = "Año del folio anterior *"
            if not es_ref_activo and not self.is_bound:
                self.initial["folio_predio"] = ""
            self.campos_seccion_2 = formularios_dinamicos.campos_seccion_2_para(ejercicio, self.tipo_persona_actual)
            for clave_s2, meta_s2 in self.campos_seccion_2.items():
                if clave_s2 not in self.fields:
                    continue
                if meta_s2.get("etiqueta"):
                    self.fields[clave_s2].label = meta_s2["etiqueta"]
                self.fields[clave_s2].required = bool(meta_s2.get("visible", True) and meta_s2.get("obligatorio", False))
            self.fields["nombre_predio"].required = True
            self.fields["superficie_solicitada_ha"].required = bool(self.config_programa.get("usa_superficie", True))
            self.fields["localidad"].required = ejercicio.programa.clave != "PEG"
        else:
            self.ejercicio_actual = None
            self.tipo_persona_actual = None
            self.config_programa = {}
            self.campos_seccion_2 = {}
            self.es_refrendo_activo = False
        if delegacion is not None:
            self.fields["municipio"].queryset = (
                Municipio.objects.filter(delegacion=delegacion).select_related("delegacion").order_by("nombre")
            )
        self.fields["municipio"].label_from_instance = lambda m: m.nombre
        htmx_recarga = {
            "hx-post": reverse("recepcion:campos_registro"), "hx-target": "#formulario-registro",
            "hx-select": "#formulario-registro", "hx-swap": "outerHTML",
        }
        for nombre_campo in ("ejercicio", "tipo_persona", "modalidad", "es_refrendo", "con_representante_legal",
                             "folio_externo"):
            self.fields[nombre_campo].widget.attrs.update(htmx_recarga)

    def clean(self):
        datos = super().clean()
        ej, tp = datos.get("ejercicio"), datos.get("tipo_persona")
        if ej and tp:
            campos_s2 = formularios_dinamicos.campos_seccion_2_para(ej, tp)
            for clave_s2, meta_s2 in campos_s2.items():
                if clave_s2 in datos and not meta_s2.get("visible", True):
                    datos[clave_s2] = ""
        # Folio del registro anterior solo aplica si «Es refrendo» (A-04, P-74).
        if not datos.get("es_refrendo"):
            datos["folio_predio"] = ""
            datos["predio_existente"] = None
            datos["folio_externo"], datos["folio_externo_anio"] = False, None
        elif datos.get("folio_externo"):  # U51: el sistema no tiene ese año; el servicio revisa que sea cierto
            datos["predio_existente"] = None
            if ej is not None:
                errores = continuidad.errores_folio_externo(
                    ej, datos.get("folio_predio") or "", datos.get("folio_externo_anio"),
                    modalidad=datos.get("modalidad"))
                for campo, mensaje in errores.items():
                    if campo not in self.errors:
                        self.add_error(campo, mensaje)
        else:
            datos["folio_externo_anio"] = None
            folio = (datos.get("folio_predio") or "").strip()
            if not folio:
                if "folio_predio" not in self.errors:
                    self.add_error("folio_predio", "Capture el folio de la solicitud del ejercicio anterior.")
                datos["predio_existente"] = None
            elif ej is not None:
                # Solo años anteriores (P-111). El servicio vuelve a comprobar persona, predio y regla del programa.
                qs_prog = Expediente.objects.filter(ejercicio__programa=ej.programa, folio__iexact=folio)
                if self.delegacion is not None:
                    qs_prog = qs_prog.filter(delegacion=self.delegacion)
                exp_prev = qs_prog.filter(ejercicio__anio__lt=ej.anio).select_related("predio").first()
                if exp_prev is None:
                    actual = qs_prog.filter(ejercicio__anio=ej.anio).first()
                    self.add_error(
                        "folio_predio",
                        f"El folio {actual.folio} es de {ej.anio}, el mismo ejercicio. El refrendo se apoya en una "
                        "solicitud de un año anterior." if actual else continuidad.mensaje_sin_antecedente(ej, folio),
                    )
                    datos["predio_existente"] = None
                else:
                    datos["folio_predio"] = exp_prev.folio
                    datos["predio_existente"] = exp_prev.predio
            else:
                datos["predio_existente"] = None
        if not datos.get("nombre_predio") and "nombre_predio" not in self.errors:
            self.add_error("nombre_predio", "Escriba el nombre del predio.")
        if not datos.get("solicitante_nombre") and "solicitante_nombre" not in self.errors:
            et = self.campos_seccion_2.get("solicitante_nombre", {}).get("etiqueta", "la persona solicitante")
            self.add_error("solicitante_nombre", f"Escriba: {et}.")
        if ej and tp and tp.ejercicio_id != ej.pk:
            self.add_error("tipo_persona", "El tipo de persona no corresponde al programa.")
        if ej and ej.modalidades.filter(vigente=True, seleccionable=True).exists() and not datos.get("modalidad") and "modalidad" not in self.errors:
            self.add_error("modalidad", "Elija la modalidad.")
        if self.beneficiaria and self.beneficiaria.get("obligatoria") and not datos.get("beneficiaria_nombre") and "beneficiaria_nombre" not in self.errors:
            self.add_error("beneficiaria_nombre", f"Escriba el nombre: {self.beneficiaria['etiqueta']}.")
        return datos

    @staticmethod
    def tipo_general(tipo_persona):
        claves = {c for c, _ in TipoPersonaGeneral.choices}
        return tipo_persona.clave if tipo_persona.clave in claves else TipoPersonaGeneral.JURIDICA_COLECTIVA


class RevisionForm(forms.Form):
    estado = forms.ChoiceField(choices=[c for c in EstadoRevision.choices if c[0] != EstadoRevision.PENDIENTE])
    archivo = forms.FileField(required=False)
    en_archivo_probosque = forms.BooleanField(required=False)
    fecha_documento = forms.DateField(required=False)
    observaciones = forms.CharField(required=False, max_length=500)
    aclaracion = forms.CharField(required=False, max_length=1000)


class PoligonoForm(Bs, forms.Form):
    archivo = forms.FileField(label="Archivo del polígono (GeoJSON, KML o Shapefile en .zip)", required=False,
                              widget=forms.ClearableFileInput(attrs={"accept": ".geojson,.json,.kml,.zip"}))
    dibujo = forms.CharField(required=False, widget=forms.HiddenInput)
    levantado_por = forms.ChoiceField(label="Levantado en campo por", choices=LevantadoPor.choices)
    tecnico = forms.ModelChoiceField(
        label="Técnico forestal / Prestador (selector del programa)", queryset=Tecnico.objects.none(),
        required=False, empty_label="— Seleccione del catálogo (o capture manualmente abajo) —",
    )
    responsable = forms.CharField(label="Nombre de quien lo levantó", max_length=200, required=False)
    prestador_rfn = forms.CharField(label="RFN del prestador de servicios forestales", max_length=60, required=False)
    fecha_levantamiento = forms.DateField(label="Fecha del levantamiento", initial=timezone.localdate,
                                          widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    motivo_cambio = forms.CharField(label="Motivo del cambio (si ya había polígono)", max_length=500, required=False)

    def __init__(self, *args, expediente=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.expediente = expediente
        self.permite_prestador = True
        if expediente is not None:
            self.permite_prestador = formularios_dinamicos.permite_prestador_externo(expediente.ejercicio)
            if not self.permite_prestador:
                self.fields["levantado_por"].choices = [(LevantadoPor.DELEGACION, LevantadoPor.DELEGACION.label)]
                self.fields["levantado_por"].initial = LevantadoPor.DELEGACION
                self.fields["tecnico"].queryset = Tecnico.objects.filter(
                    activo=True, tipo=TipoTecnico.DELEGACION, delegacion=expediente.delegacion,
                    programas=expediente.programa,
                ).order_by("nombre")
            else:
                from django.db.models import Q
                self.fields["tecnico"].queryset = Tecnico.objects.filter(
                    activo=True, programas=expediente.programa,
                ).filter(
                    Q(tipo=TipoTecnico.DELEGACION, delegacion=expediente.delegacion)
                    | Q(tipo=TipoTecnico.PRESTADOR, vigente=True)
                ).order_by("tipo", "nombre")
        self.fields["tecnico"].label_from_instance = lambda t: (
            f"[RFN {t.rfn}] {t.nombre}" if t.tipo == TipoTecnico.PRESTADOR else f"[Delegación] {t.nombre} ({t.cargo or 'Técnico'})"
        )

    def clean(self):
        datos = super().clean()
        if not datos.get("archivo") and not datos.get("dibujo"):
            raise forms.ValidationError("Cargue un archivo o dibuje el polígono en el mapa.")
        tec = datos.get("tecnico")
        if tec is not None:
            if not datos.get("responsable"):
                datos["responsable"] = tec.nombre
            if tec.tipo == TipoTecnico.PRESTADOR:
                datos["levantado_por"] = LevantadoPor.PRESTADOR
                if not datos.get("prestador_rfn"):
                    datos["prestador_rfn"] = tec.rfn
            else:
                datos["levantado_por"] = LevantadoPor.DELEGACION
        if not self.permite_prestador and datos.get("levantado_por") == LevantadoPor.PRESTADOR:
            self.add_error(
                "levantado_por",
                f"El programa {self.expediente.programa.nombre} no utiliza prestadores externos con RFN.",
            )
        if not datos.get("responsable"):
            self.add_error("responsable", "Seleccione un técnico del catálogo o escriba el nombre de quien levantó el polígono.")
        if datos.get("levantado_por") == LevantadoPor.PRESTADOR and not datos.get("prestador_rfn"):
            self.add_error("prestador_rfn", "Indique el RFN del prestador de servicios forestales.")
        fecha_lev = datos.get("fecha_levantamiento")
        if fecha_lev and fecha_lev > timezone.localdate():
            self.add_error("fecha_levantamiento", "La fecha del levantamiento no puede ser posterior a hoy.")
        return datos


def _tecnicos_visita_queryset(expediente):
    from django.db.models import Q

    if expediente is None:
        return Tecnico.objects.none()
    if not formularios_dinamicos.permite_prestador_externo(expediente.ejercicio):
        return Tecnico.objects.filter(
            activo=True, tipo=TipoTecnico.DELEGACION, delegacion=expediente.delegacion,
            programas=expediente.programa,
        ).order_by("nombre")
    return Tecnico.objects.filter(
        activo=True, programas=expediente.programa,
    ).filter(
        Q(tipo=TipoTecnico.DELEGACION, delegacion=expediente.delegacion)
        | Q(tipo=TipoTecnico.PRESTADOR, vigente=True)
    ).order_by("tipo", "nombre")


class TerrenoDeclaradoForm(Bs, forms.Form):
    """Carga del archivo de terreno declarado (croquis, plano o polígono) en pestaña Ubicación (HU-1.3)."""

    archivo = campo_archivo("Archivo del terreno declarado (PDF, imagen, GeoJSON, KML o .zip)", DOCUMENTOS + GEOGRAFICOS,
                            required=True)
    descripcion = forms.CharField(label="Referencia o nota (opcional)", max_length=250, required=False)


class AsignarTecnicoForm(Bs, forms.Form):
    """Asignación de técnico del catálogo para la visita técnica de campo (HU-1.3, Cambio 1)."""

    tecnico = forms.ModelChoiceField(
        label="Técnico comisionado (del catálogo del programa)",
        queryset=Tecnico.objects.none(), empty_label="— Seleccione técnico —",
    )
    fecha_programada = forms.DateField(
        label="Fecha programada de la visita", initial=timezone.localdate,
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    lugar_reunion = forms.CharField(
        label="Lugar de reunión acordado (comprobante FO-PB-501-A)", max_length=250,
    )

    def __init__(self, *args, expediente=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tecnico"].queryset = _tecnicos_visita_queryset(expediente)
        self.fields["tecnico"].label_from_instance = lambda t: (
            f"[RFN {t.rfn}] {t.nombre}" if t.tipo == TipoTecnico.PRESTADOR else f"[Delegación] {t.nombre} ({t.cargo or 'Técnico'})"
        )


class ReasignarTecnicoForm(Bs, forms.Form):
    """Reasignación del técnico de una visita de campo pendiente (HU-1.3, Cambio 1)."""

    tecnico = forms.ModelChoiceField(
        label="Nuevo técnico del catálogo", queryset=Tecnico.objects.none(), empty_label="— Seleccione técnico —",
    )
    motivo = forms.CharField(label="Motivo de la reasignación", max_length=500)
    fecha_programada = forms.DateField(
        label="Nueva fecha programada (opcional)", required=False,
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    lugar_reunion = forms.CharField(label="Nuevo lugar de reunión (opcional)", max_length=250, required=False)

    def __init__(self, *args, expediente=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tecnico"].queryset = _tecnicos_visita_queryset(expediente)
        self.fields["tecnico"].label_from_instance = lambda t: (
            f"[RFN {t.rfn}] {t.nombre}" if t.tipo == TipoTecnico.PRESTADOR else f"[Delegación] {t.nombre} ({t.cargo or 'Técnico'})"
        )


class ResultadoVisitaForm(Bs, forms.Form):
    """Registro del resultado de la visita técnica de campo y del polígono levantado (HU-1.3, Cambio 1)."""

    fecha_realizada = forms.DateField(
        label="Fecha real de la visita", initial=timezone.localdate,
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    resultado = forms.ChoiceField(label="Resultado de la verificación en campo", choices=ResultadoVisita.choices)
    archivo_poligono = forms.FileField(
        label="Polígono levantado en campo (GeoJSON, KML o Shapefile en .zip)", required=False,
        widget=forms.ClearableFileInput(attrs={"accept": ".geojson,.json,.kml,.zip"}),
    )
    dibujo = forms.CharField(required=False, widget=forms.HiddenInput)
    minuta = campo_archivo("Minuta o formato de campo firmado (PDF, JPG o PNG)")
    motivo_cambio = forms.CharField(label="Motivo del cambio (si ya existía un polígono)", max_length=500, required=False)
    observaciones = forms.CharField(
        label="Observaciones / motivo si no se verificó", required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )
