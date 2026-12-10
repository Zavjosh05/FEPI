"""Pruebas de A-01 (HU-1.1): datos obligatorios y opcionales visibles en todo el registro.

Verifica que:
- una sola fuente (``datos/formularios_programas.json``) gobierna la visibilidad, etiqueta,
  asterisco ``*`` y validación en servidor de la sección 2 en los seis programas y cada tipo de persona;
- en PEG y en todo núcleo agrario no se muestran CURP del solicitante ni Representante legal,
  el nombre aparece como «Nombre del ejido o comunidad *» y en PEG el correo es obligatorio con ``*``;
- las tres casillas «No tiene…» del FO-PB-502 ya no existen, el registro pasa sin esos tres datos
  y el PDF del FO-PB-502 se genera igual.
"""
import re
from datetime import date

import pytest
from django.template.loader import render_to_string
from django.utils import timezone

from nucleo import reglas
from nucleo.models import Ejercicio, Expediente, Municipio
from recepcion import formularios_dinamicos, servicios
from recepcion.forms import RegistroSolicitudForm

pytestmark = pytest.mark.django_db


def _etiquetas_html(html):
    """Devuelve ``{for_id: texto_limpio}`` para cada ``<label for="...">`` de la página."""
    resultado = {}
    for m in re.finditer(r'<label[^>]*\bfor="([^"]+)"[^>]*>(.*?)</label>', html, re.S):
        for_id = m.group(1)
        texto = re.sub(r"<[^>]+>", " ", m.group(2))
        texto = " ".join(texto.split())
        resultado[for_id] = texto
    return resultado


def test_hu_1_1_leyenda_y_paridad_obligatorios_en_seis_programas(client, usuarios, catalogos):
    """Recorre los 6 programas × cada tipo de persona seleccionable y verifica paridad HTML ↔ servidor."""
    client.force_login(usuarios["del_amecameca"])
    ejercicios = list(
        Ejercicio.objects.filter(vigente=True, reglas_cargadas__isnull=False, programa__activo=True)
        .select_related("programa")
        .order_by("programa__clave")
    )
    claves = {e.programa.clave for e in ejercicios}
    assert {"CC", "MFS", "PS", "RHF", "PSA", "PEG"}.issubset(claves)

    for ej in ejercicios:
        tipos = list(reglas.tipos_persona_seleccionables(ej))
        assert tipos, f"{ej.programa.clave} sin tipos de persona seleccionables"
        for tp in tipos:
            resp = client.post("/recepcion/registrar/campos/", {
                "ejercicio": str(ej.pk),
                "tipo_persona": str(tp.pk),
            })
            assert resp.status_code == 200
            html = resp.content.decode()
            assert 'data-prueba="leyenda-obligatorios"' in html
            assert "Dato obligatorio" in html

            etiquetas = _etiquetas_html(html)
            cfg_s2 = formularios_dinamicos.campos_seccion_2_para(ej, tp)
            form = RegistroSolicitudForm(initial={"ejercicio": str(ej.pk), "tipo_persona": str(tp.pk)})

            for clave_campo, meta in cfg_s2.items():
                id_html = f"id_{clave_campo}"
                visible = bool(meta.get("visible", True))
                obligatorio = bool(visible and meta.get("obligatorio", False))
                # En programas sin persona beneficiaria distinta, los campos beneficiaria_* nunca se renderizan
                if clave_campo.startswith("beneficiaria_") and not form.beneficiaria:
                    assert id_html not in etiquetas
                    assert form.fields[clave_campo].required is False
                    continue

                if visible:
                    assert id_html in etiquetas, f"{ej.programa.clave}/{tp.clave}: falta {id_html}"
                    tiene_asterisco = "*" in etiquetas[id_html]
                    assert tiene_asterisco is obligatorio, (
                        f"{ej.programa.clave}/{tp.clave}/{clave_campo}: "
                        f"asterisco={tiene_asterisco} != obligatorio={obligatorio} ({etiquetas[id_html]!r})"
                    )
                    assert form.fields[clave_campo].required is obligatorio, (
                        f"{ej.programa.clave}/{tp.clave}/{clave_campo}: "
                        f"form.required={form.fields[clave_campo].required} != obligatorio={obligatorio}"
                    )
                else:
                    assert id_html not in etiquetas, f"{ej.programa.clave}/{tp.clave}: {id_html} no debe verse"
                    assert form.fields[clave_campo].required is False

            # Campos estructurales (sección 1 y 4): asterisco == required en servidor
            campos_estructurales = ["ejercicio", "tipo_persona", "municipio", "nombre_predio", "localidad"]
            if form.fields["modalidad"].queryset.exists():
                campos_estructurales.append("modalidad")
            if form.config_programa.get("usa_superficie"):
                campos_estructurales.append("superficie_solicitada_ha")
            for c_est in campos_estructurales:
                id_html = f"id_{c_est}"
                assert id_html in etiquetas, f"{ej.programa.clave}/{tp.clave}: falta {id_html}"
                assert ("*" in etiquetas[id_html]) is form.fields[c_est].required, (
                    f"{ej.programa.clave}/{tp.clave}/{c_est}: asterisco != required"
                )

            # Validación en servidor: enviar vacío rechaza exactamente los obligatorios y no los opcionales
            datos_vacios = {
                "ejercicio": str(ej.pk),
                "tipo_persona": str(tp.pk),
            }
            form_post = RegistroSolicitudForm(datos_vacios)
            assert not form_post.is_valid()
            for clave_campo, meta in cfg_s2.items():
                if clave_campo.startswith("beneficiaria_") and not form_post.beneficiaria:
                    continue
                visible = bool(meta.get("visible", True))
                obligatorio = bool(visible and meta.get("obligatorio", False))
                if obligatorio:
                    assert clave_campo in form_post.errors, (
                        f"{ej.programa.clave}/{tp.clave}: servidor no exigió {clave_campo}"
                    )
                else:
                    assert clave_campo not in form_post.errors, (
                        f"{ej.programa.clave}/{tp.clave}: servidor exigió campo opcional/oculto {clave_campo}"
                    )


def test_hu_1_1_peg_y_nucleo_agrario_ocultan_curp_y_representante(client, usuarios, catalogos):
    """En PEG y en todo núcleo agrario: sin CURP solicitante ni Representante, etiqueta de ejido y correo * en PEG."""
    client.force_login(usuarios["del_amecameca"])
    ejercicios = Ejercicio.objects.filter(
        vigente=True, reglas_cargadas__isnull=False, programa__activo=True,
    ).select_related("programa")

    probados_nucleo = 0
    for ej in ejercicios:
        tp_na = ej.tipos_persona.filter(clave="nucleo_agrario").first()
        if tp_na is None:
            continue
        probados_nucleo += 1
        resp = client.post("/recepcion/registrar/campos/", {
            "ejercicio": str(ej.pk),
            "tipo_persona": str(tp_na.pk),
        })
        assert resp.status_code == 200
        html = resp.content.decode()
        etiquetas = _etiquetas_html(html)

        assert "id_curp" not in etiquetas, f"{ej.programa.clave} núcleo agrario no debe mostrar CURP"
        assert "id_representante" not in etiquetas, f"{ej.programa.clave} núcleo agrario no debe mostrar Representante"
        assert etiquetas["id_solicitante_nombre"] == "Nombre del ejido o comunidad *"
        if ej.programa.clave == "PEG":
            assert "*" in etiquetas["id_correo"]
            assert "*" in etiquetas["id_beneficiaria_nombre"]
            assert "*" in etiquetas["id_beneficiaria_curp"]
            assert "*" not in etiquetas["id_beneficiaria_telefono"]
        else:
            assert "*" not in etiquetas["id_correo"]

    assert probados_nucleo == 6


def test_hu_1_1_sin_casillas_no_tiene_y_fo_pb_502_pdf_igual(client, cc, usuarios, pdf):
    """Las tres casillas «No tiene…» desaparecen, el registro pasa sin esos tres datos y el PDF sale igual."""
    client.force_login(usuarios["del_amecameca"])
    resp_get = client.get(f"/recepcion/registrar/?ejercicio={cc.pk}")
    assert resp_get.status_code == 200
    html = resp_get.content.decode()
    for prohibido in (
        "f502_sin_segundo_apellido",
        "f502_sin_telefono_fijo",
        "f502_sin_red_social",
        "No tiene segundo apellido",
        "No tiene teléfono fijo",
        "No tiene red social",
    ):
        assert prohibido not in html

    etiquetas = _etiquetas_html(html)
    assert "*" not in etiquetas["id_f502_segundo_apellido"]
    assert "*" not in etiquetas["id_f502_telefono_fijo"]
    assert "*" not in etiquetas["id_f502_red_social"]

    tp = cc.tipos_persona.get(clave="fisica")
    mod = cc.modalidades.get(clave="reforestacion")
    hoy_iso = timezone.localdate().isoformat()
    datos = {
        "ejercicio": str(cc.pk),
        "tipo_persona": str(tp.pk),
        "modalidad": str(mod.pk),
        "municipio": str(Municipio.objects.get(nombre="Ayapango").pk),
        "nombre_predio": "Predio Sin Opcionales",
        "localidad": "Ayapango Centro",
        "superficie_solicitada_ha": "5",
        "solicitante_nombre": "Persona SinOpc",
        "curp": "PESO850415HMCRRN01",
        "telefono": "5979781020",
        "correo": "sin.opc@example.com",
        "calidad_juridica": "propietario",
        "grupos_prioritarios": "ninguno",
        "_grupos_enviados": "1",
        "seg_ben_nombre": "Elena",
        "seg_ben_primer_apellido": "SinOpc",
        "f502_nombres": "Persona",
        "f502_primer_apellido": "SinOpc",
        "f502_segundo_apellido": "",
        "f502_fecha_nacimiento": "1985-04-15",
        "f502_sexo": "H",
        "f502_estado_civil": "soltero",
        "f502_grado_estudios": "bachillerato",
        "f502_entidad_nacimiento": "MC",
        "f502_nacionalidad": "Mexicana",
        "f502_tipo_identificacion": "INE",
        "f502_folio_identificacion": "INE998877",
        "f502_telefono_fijo": "",
        "f502_telefono_celular": "5979781020",
        "f502_correo": "sin.opc@example.com",
        "f502_red_social": "",
        "f502_dom_calle": "Juárez",
        "f502_dom_num_ext": "12",
        "f502_dom_num_int": "",
        "f502_dom_entre_calle": "Hidalgo",
        "f502_dom_y_calle": "Morelos",
        "f502_dom_referencia": "Frente a la plaza",
        "f502_dom_colonia": "Centro",
        "f502_dom_localidad": "Ayapango",
        "f502_dom_municipio": "Ayapango",
        "f502_dom_entidad": "Estado de México",
        "f502_dom_cp": "56900",
        "f502_aviso_privacidad": "on",
        "din_pmf_vigente": "no",
        "din_predio_certificado": "no",
        "din_sup_reforestacion_ha": "5",
        "din_anio_establecimiento": "2020",
        "declaratoria_aceptada": "on",
    }
    dv = formularios_dinamicos.digito_verificador_curp("PESO850415HMCRRN0")
    datos["curp"] = f"PESO850415HMCRRN0{dv}"
    for req in servicios.requisitos_aplicables(cc, tp, mod):
        if req.es_condicional:
            datos[f"doc_estado_{req.clave}"] = "no_aplica"
        else:
            datos[f"doc_estado_{req.clave}"] = "entregado"
            datos[f"doc_archivo_{req.clave}"] = pdf(f"{req.clave}.pdf")
            if formularios_dinamicos.requisito_tiene_vigencia(cc, req):
                datos[f"doc_fecha_{req.clave}"] = hoy_iso

    resp = client.post("/recepcion/registrar/", datos)
    assert resp.status_code == 302, resp.content.decode()[:1500]
    exp = Expediente.objects.get(predio__nombre="Predio Sin Opcionales")

    # El PDF del FO-PB-502 se genera y su HTML es idéntico al que resultaba con las casillas marcadas
    resp_pdf = client.get(f"/recepcion/expediente/{exp.folio}/fo-pb-502/")
    assert resp_pdf.status_code == 200
    assert resp_pdf["Content-Type"] == "application/pdf"
    assert resp_pdf.content.startswith(b"%PDF-")

    f502_sin_casillas = exp.datos_solicitud["fo_pb_502"]
    f502_con_casillas = {
        **f502_sin_casillas,
        "sin_segundo_apellido": True,
        "sin_telefono_fijo": True,
        "sin_red_social": True,
    }
    fecha_local = timezone.localtime(exp.fecha_recepcion)
    html_nuevo = render_to_string("recepcion/pdf/fo_pb_502.html", {
        "exp": exp, "f502": f502_sin_casillas, "numero_interior": "S/N", "fecha_local": fecha_local,
    })
    html_antes = render_to_string("recepcion/pdf/fo_pb_502.html", {
        "exp": exp, "f502": f502_con_casillas, "numero_interior": "S/N", "fecha_local": fecha_local,
    })
    assert html_nuevo == html_antes
