"""Pruebas de seguimiento de años anteriores para los seis programas (Paso 07, Punto 2)."""
from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from dictamen.models import PersonaIncumplida
from nucleo.demo import cuadro_en_municipio
from nucleo.models import Ejercicio, Municipio, Programa
from recepcion import antecedentes, demo_antecedentes, servicios


@pytest.fixture
def con_antecedentes(catalogos):
    demo_antecedentes.cargar_antecedentes_demo()


@pytest.mark.django_db
def test_hu_1_1_refrendo_cc_procede(con_antecedentes, cc):
    ants = antecedentes.buscar_antecedentes(cc.programa, curp="MOPE850412MMCRLN01", anio_actual=2026)
    assert len(ants) == 1
    ev = antecedentes.evaluar_seguimiento(cc, ants, fecha_referencia=date(2026, 3, 1))
    assert ev["procede"] is True
    assert "8.1.1.1" in ev["motivo"] or "10.1" in ev["motivo"]
    assert ev["docs_en_probosque"]  # documentación legal de 2024 (< 3 años) se marca automáticamente


@pytest.mark.django_db
def test_hu_1_1_refrendo_cc_no_procede(con_antecedentes, cc):
    # Caso 1: beneficiaria 2025 con incumplimiento (cancelada)
    ants_inc = antecedentes.buscar_antecedentes(cc.programa, curp="OICR780315HMCRTS02", anio_actual=2026)
    ev_inc = antecedentes.evaluar_seguimiento(cc, ants_inc, fecha_referencia=date(2026, 3, 1))
    assert ev_inc["procede"] is False
    assert "8.1.1.1" in ev_inc["motivo"]

    # Caso 2: documentación legal de 2022 (> 3 años)
    ants_vieja = antecedentes.buscar_antecedentes(cc.programa, curp="HEDS800220MMCRRD03", anio_actual=2026)
    ev_vieja = antecedentes.evaluar_seguimiento(cc, ants_vieja, fecha_referencia=date(2026, 3, 1))
    assert ev_vieja["procede"] is False
    assert "3 años" in ev_vieja["motivo"]

    # Caso 3: en Listado de Incumplidas
    PersonaIncumplida.objects.create(nombre="Elena Morales Pérez", curp="MOPE850412MMCRLN01", motivo="Incumplimiento", activa=True)
    ants_ok = antecedentes.buscar_antecedentes(cc.programa, curp="MOPE850412MMCRLN01", anio_actual=2026)
    ev_bloq = antecedentes.evaluar_seguimiento(cc, ants_ok, curp="MOPE850412MMCRLN01", fecha_referencia=date(2026, 3, 1))
    assert ev_bloq["procede"] is False
    assert ev_bloq["bloquea_solicitud"] is True


@pytest.mark.django_db
def test_hu_1_1_refrendo_psa_procede(con_antecedentes):
    psa = Ejercicio.objects.get(programa__clave="PSA", anio=2026)
    ants = antecedentes.buscar_antecedentes(psa.programa, curp="MONA750101HMCALT04", anio_actual=2026)
    mismo_pol = ants[0]["poligono_geom"]
    ev = antecedentes.evaluar_seguimiento(psa, ants, poligono_geom=mismo_pol, fecha_referencia=date(2026, 3, 1))
    assert ev["procede"] is True
    assert "8.1.1.1" in ev["motivo"]

    # Fondos concurrentes CONAFOR con año de convenio
    ev_fc = antecedentes.evaluar_seguimiento(psa, [], fondos_concurrentes=True, anio_convenio=2025)
    assert ev_fc["procede"] is True
    assert "CONAFOR" in ev_fc["motivo"]


@pytest.mark.django_db
def test_hu_1_1_refrendo_psa_no_procede(con_antecedentes):
    psa = Ejercicio.objects.get(programa__clave="PSA", anio=2026)
    ants = antecedentes.buscar_antecedentes(psa.programa, curp="MONA750101HMCALT04", anio_actual=2026)
    valle = Municipio.objects.get(nombre="Valle de Bravo")
    otro_pol = cuadro_en_municipio(valle, 50, desplazamiento_m=(2500, 2500))
    ev = antecedentes.evaluar_seguimiento(psa, ants, poligono_geom=otro_pol, fecha_referencia=date(2026, 3, 1))
    assert ev["procede"] is False
    assert "polígono es distinto" in ev["motivo"]


@pytest.mark.django_db
def test_hu_1_1_refrendo_rhf_procede(con_antecedentes):
    rhf = Ejercicio.objects.get(programa__clave="RHF", anio=2026)
    ants = antecedentes.buscar_antecedentes(rhf.programa, curp="CUAC700808HMCCHT05", anio_actual=2026)
    ev = antecedentes.evaluar_seguimiento(rhf, ants, superficie_ha=Decimal("8"), ptrfi_sin_cambios=True)
    assert ev["procede"] is True
    assert "8.1.1.1" in ev["motivo"]


@pytest.mark.django_db
def test_hu_1_1_refrendo_rhf_no_procede(con_antecedentes):
    rhf = Ejercicio.objects.get(programa__clave="RHF", anio=2026)
    ants = antecedentes.buscar_antecedentes(rhf.programa, curp="CUAC700808HMCCHT05", anio_actual=2026)
    ev = antecedentes.evaluar_seguimiento(rhf, ants, superficie_ha=Decimal("12"), ptrfi_sin_cambios=True)
    assert ev["procede"] is False
    assert "8.1.1.1" in ev["motivo"]


@pytest.mark.django_db
def test_hu_1_1_refrendo_ps_procede(con_antecedentes):
    ps = Ejercicio.objects.get(programa__clave="PS", anio=2026)
    ants = antecedentes.buscar_antecedentes(ps.programa, curp="FOMA820711HMCLRM06", anio_actual=2026)
    ev = antecedentes.evaluar_seguimiento(ps, ants)
    assert ev["procede"] is True
    assert "7.2" in ev["motivo"]


@pytest.mark.django_db
def test_hu_1_1_refrendo_ps_no_procede(con_antecedentes):
    ps = Ejercicio.objects.get(programa__clave="PS", anio=2026)
    ants = antecedentes.buscar_antecedentes(ps.programa, curp="GOTB790909MMCMZT07", anio_actual=2026)
    ev = antecedentes.evaluar_seguimiento(ps, ants)
    assert ev["procede"] is False
    assert "3 años" in ev["motivo"] and "7.2" in ev["motivo"]


@pytest.mark.django_db
def test_hu_1_1_refrendo_mfs_procede_mantenimiento_fsc_y_no_procede_mismo_concepto(con_antecedentes, usuarios):
    mfs = Ejercicio.objects.get(programa__clave="MFS", anio=2026)
    ants = antecedentes.buscar_antecedentes(mfs.programa, curp="VOLA720505HMCVLC08", anio_actual=2026)
    mod_etf = mfs.modalidades.filter(clave=ants[0]["modalidad_clave"]).first() or mfs.modalidades.first()

    # Mismo concepto en MFS queda inelegible (8.1.1.3 c)
    ev_no = antecedentes.evaluar_seguimiento(mfs, ants, modalidad=mod_etf)
    assert ev_no["procede"] is False
    assert ev_no["bloquea_solicitud"] is True
    assert "8.1.1.3 c)" in ev_no["motivo"]

    # También bloquea en registrar_solicitud
    with pytest.raises(ValidationError, match="8.1.1.3 c"):
        datos = servicios.DatosSolicitud(
            ejercicio=mfs, municipio=Municipio.objects.get(nombre="Amecameca"),
            nombre_predio="Antecedente MFS Volcanes 2025",
            tipo_persona=mfs.tipos_persona.get(clave="nucleo_agrario"),
            modalidad=mod_etf,
            solicitante_nombre="Ejido Volcanes Antecedente",
            solicitante_tipo="nucleo_agrario",
            curp="VOLA720505HMCVLC08",
            superficie_solicitada_ha=Decimal("120"),
        )
        servicios.registrar_solicitud(usuarios["del_amecameca"], datos)

    # Mantenimiento a la certificación FSC con certificado previo sí procede
    ev_si = antecedentes.evaluar_seguimiento(
        mfs, [], modalidad="mantenimiento_fsc_grupal", tiene_certificado_fsc_previo=True,
    )
    assert ev_si["procede"] is True


@pytest.mark.django_db
def test_hu_1_1_refrendo_peg_procede_y_no_procede(con_antecedentes, client, usuarios):
    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    ants = antecedentes.buscar_antecedentes(peg.programa, curp="SJUJ760606HMCSJN09", anio_actual=2026)

    ev_ok = antecedentes.evaluar_seguimiento(peg, ants, organo_vigente=True, organo_cambio=False)
    assert ev_ok["procede"] is True
    assert "8.1.2" in ev_ok["motivo"]

    ev_cambio = antecedentes.evaluar_seguimiento(peg, ants, organo_vigente=True, organo_cambio=True)
    assert ev_cambio["procede"] is False
    assert "8.2" in ev_cambio["motivo"]

    ev_venc = antecedentes.evaluar_seguimiento(peg, ants, organo_vigente=False, organo_cambio=False)
    assert ev_venc["procede"] is False
    assert ev_venc["bloquea_solicitud"] is True
    assert "8.1.1.2" in ev_venc["motivo"]

    # Fragmento HTMX /recepcion/registrar/antecedentes/ responde con el antecedente
    client.force_login(usuarios["del_amecameca"])
    html = client.post(reverse("recepcion:antecedentes_registro"), {
        "ejercicio": peg.pk, "buscar_antecedente": "SJUJ760606HMCSJN09",
    }).content.decode()
    assert 'data-prueba="bloque-antecedentes"' in html
    assert ants[0]["folio"] in html


@pytest.mark.django_db
def test_hu_1_1_folio_anterior_solo_si_es_refrendo_y_unico_en_peg(con_antecedentes, client, usuarios, cc):
    """A-04 (P-74): sin «Es refrendo» el campo no existe; con «Es refrendo» es obligatorio, único y valida el expediente."""
    from recepcion.forms import RegistroSolicitudForm

    peg = Ejercicio.objects.get(programa__clave="PEG", anio=2026)
    client.force_login(usuarios["del_amecameca"])

    # 1. Sin «Es refrendo», ni CC ni PEG muestran el campo de folio anterior
    for ej in (cc, peg):
        html_sin = client.get(reverse("recepcion:registrar"), {"ejercicio": ej.pk}).content.decode()
        assert 'name="folio_predio"' not in html_sin
        assert 'name="din_folios_refrendo_anteriores"' not in html_sin

    # 2. Con «Es refrendo» marcado, aparece UN solo campo con la etiqueta correcta y asterisco *
    for ej in (cc, peg):
        tp = ej.tipos_persona.first()
        html_con = client.post(reverse("recepcion:campos_registro"), {
            "ejercicio": str(ej.pk),
            "tipo_persona": str(tp.pk),
            "es_refrendo": "on",
        }).content.decode()
        assert html_con.count('name="folio_predio"') == 1
        assert 'name="din_folios_refrendo_anteriores"' not in html_con
        assert "Folio de la solicitud del ejercicio anterior *" in html_con

    # 3. Al desmarcar «Es refrendo», el campo desaparece y su valor se limpia
    tp_peg = peg.tipos_persona.get(clave="nucleo_agrario")
    html_des = client.post(reverse("recepcion:campos_registro"), {
        "ejercicio": str(peg.pk),
        "tipo_persona": str(tp_peg.pk),
        "folio_predio": "PEG-2025-AME-0001",
    }).content.decode()
    assert 'name="folio_predio"' not in html_des

    # 4. Servidor: si no es refrendo ignora folio_predio; si es refrendo lo exige y valida contra el programa
    mun = Municipio.objects.get(nombre="Amecameca")
    tp_cc = cc.tipos_persona.get(clave="fisica")
    mod_cc = cc.modalidades.get(clave="reforestacion")
    base = {
        "ejercicio": str(cc.pk),
        "tipo_persona": str(tp_cc.pk),
        "modalidad": str(mod_cc.pk),
        "municipio": str(mun.pk),
        "nombre_predio": "Predio Refrendo Prueba",
        "localidad": "Amecameca",
        "superficie_solicitada_ha": "5",
        "solicitante_nombre": "Elena Morales Pérez",
        "curp": "MOPE850412MMCRLN01",
    }

    # Sin refrendo: ignora incluso un folio inexistente
    f_sin = RegistroSolicitudForm({**base, "folio_predio": "NO-EXISTE-999"})
    assert f_sin.is_valid(), f_sin.errors
    assert f_sin.cleaned_data["folio_predio"] == ""
    assert f_sin.cleaned_data["predio_existente"] is None

    # Con refrendo y folio vacío: error en folio_predio
    f_vacio = RegistroSolicitudForm({**base, "es_refrendo": "on", "folio_predio": ""})
    assert not f_vacio.is_valid()
    assert "folio_predio" in f_vacio.errors

    # Con refrendo y folio inexistente o de otro programa: error en folio_predio
    ants_peg = antecedentes.buscar_antecedentes(peg.programa, curp="SJUJ760606HMCSJN09", anio_actual=2026)
    f_otro = RegistroSolicitudForm({**base, "es_refrendo": "on", "folio_predio": ants_peg[0]["folio"]})
    assert not f_otro.is_valid()
    assert "folio_predio" in f_otro.errors

    # Con refrendo y folio real del mismo programa (CC): pasa y enlaza predio_existente
    ants_cc = antecedentes.buscar_antecedentes(cc.programa, curp="MOPE850412MMCRLN01", anio_actual=2026)
    f_ok = RegistroSolicitudForm({**base, "es_refrendo": "on", "folio_predio": ants_cc[0]["folio"]})
    assert f_ok.is_valid(), f_ok.errors
    assert f_ok.cleaned_data["folio_predio"] == ants_cc[0]["folio"]
    assert f_ok.cleaned_data["predio_existente"] is not None

