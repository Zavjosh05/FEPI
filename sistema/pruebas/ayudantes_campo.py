"""B-06 (W-51) · Respuestas de la sección «3. Confirmaciones de campo» de /campo/ para las pruebas que cierran visitas."""


def respuestas_campo(exp, respuesta="si"):
    """Datos POST con la misma respuesta para cada criterio a confirmar y mediciones plausibles."""
    from recepcion import campo

    datos = {f"conf-{c['clave']}": respuesta for c in campo.criterios_de_campo(exp)}
    if datos:
        datos.update({"densidad_pct": "72.5", "edad_estimada_anios": "6", "tipo_cobertura": "plantacion_maderable"})
    return datos


def responder_en_pagina(page, respuesta="si"):
    """Recorridos de navegador: marca la misma respuesta en cada confirmación de campo y llena las mediciones."""
    page.evaluate(
        """(r) => {
          const radios = document.querySelectorAll('input[type=radio][name^="conf-"][value="' + r + '"]');
          radios.forEach((x) => { x.checked = true; });
          if (!radios.length) return;
          const poner = (sel, v) => { const el = document.querySelector(sel); if (el) el.value = v; };
          poner('#id_densidad_pct', '72.5');
          poner('#id_edad_estimada_anios', '6');
          poner('#id_tipo_cobertura', 'plantacion_maderable');
        }""",
        respuesta,
    )
