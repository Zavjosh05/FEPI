"""HU-6.3 y HU-8.2 · W-70 B2 y B3: cifras del cierre por personas e historial, y vista interna de análisis con fecha de corte,
tasas con numerador y denominador, adeudos conciliados y CSV con sus definiciones."""
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest
from django.urls import reverse
from django.utils import timezone

from convocatorias.estadisticas import actualizar_resultado_ejercicio_al_cierre
from nucleo.models import Expediente
from seguimiento import analisis, incumplimientos

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403
from .fixtures_m4 import *  # noqa: F401,F403
from .fixtures_m5 import *  # noqa: F401,F403
from .test_hu_4_2 import _archivo
from .test_hu_6_2 import _cuenta
from .test_hu_6_3 import _cancelada_y_reintegrada

pytestmark = pytest.mark.django_db


def _exp(curp="", rfc="", programa="CC"):
    persona = SimpleNamespace(curp=curp, rfc=rfc)
    return SimpleNamespace(solicitante=persona, beneficiaria=persona,
                           ejercicio=SimpleNamespace(programa=SimpleNamespace(clave=programa)))


def test_w70_identidad_y_tasas_sin_denominador():
    curp = "MEIR830709MMCDBS08"
    assert analisis.identidad(_exp(curp)) == analisis.identidad(_exp(curp.lower())) == f"CURP:{curp}"
    assert analisis.identidad(_exp(rfc="FLE010101AB1")) == "RFC:FLE010101AB1"
    assert analisis.identidad(_exp()) is None                       # sin resolver: no se une con otros folios
    assert analisis.tasa(0, 0)["texto"] == "No aplica"
    t = analisis.tasa(6, 10)
    assert (t["numerador"], t["denominador"], t["texto"]) == (6, 10, "6/10 · 60.0 %")


def test_w70_analisis_concilia_incumplimiento_adeudo_y_deposito(pagada, usuarios, nueva_solicitud, client):
    exp = _cancelada_y_reintegrada(pagada, usuarios)                # pagada, cancelada por omisión: requerimiento por emitir
    otra = nueva_solicitud(nombre="Predio sin dictaminar")
    ej = exp.ejercicio
    d = analisis.calcular(ej)
    assert d["demanda"]["recibidos"] == Expediente.objects.filter(ejercicio=ej).count() >= 2
    assert d["demanda"]["solicitantes"] + d["demanda"]["sin_resolver"] <= d["demanda"]["recibidos"]
    assert d["demanda"]["firmados"] == 1 and d["demanda"]["pagados"] == 1
    assert exp.pk != otra.pk and d["demanda"]["aprobados"] >= 1      # la cancelación no borra la aprobación
    aprob = d["tasas"]["aprobacion"]
    assert (aprob["numerador"], aprob["denominador"]) == (d["demanda"]["aprobados"], d["demanda"]["recibidos"])
    assert d["tasas"]["formalizacion"]["numerador"] == 1
    assert d["resultados"]["incumplimientos"] == 1
    assert d["adeudos"]["por_emitir"] == 1 and d["adeudos"]["saldo"] == 0 and d["adeudos"]["personas"] == 0

    _cuenta(usuarios)
    req = exp.requerimientos.get()
    incumplimientos.emitir_requerimiento(usuarios["juridica"], req)
    req.refresh_from_db()
    d = analisis.calcular(ej)
    assert d["adeudos"]["emitido"] == 1 and d["adeudos"]["saldo"] == req.monto_total > 0
    assert (d["adeudos"]["personas"], d["adeudos"]["folios"]) == (1, 1)

    incumplimientos.comprobar_deposito(usuarios["finanzas"], req, timezone.localdate(), req.monto_total, "DEP-W70",
                                       _archivo("deposito.pdf"))
    d = analisis.calcular(ej)
    assert d["adeudos"]["saldo"] == 0 and d["adeudos"]["depositado"] == 1
    assert d["resultados"]["incumplimientos"] == 1                   # el antecedente persiste tras el depósito
    assert d["recursos"]["reintegrado"] == req.monto_total

    # Un corte anterior al registro no tiene folios: las tasas no aplican.
    vacio = analisis.calcular(ej, date(2025, 1, 1))
    assert vacio["demanda"]["recibidos"] == 0
    assert {t["texto"] for t in vacio["tasas"].values()} == {"No aplica"}
    assert vacio["superficie"]["solicitada"] is None                 # se muestra «Sin dato»

    # B2: el resultado del ejercicio cuenta personas y el incumplimiento documentado, no el estado final.
    res = actualizar_resultado_ejercicio_al_cierre(ej, usuarios["dir_drff"])
    assert res.personas_solicitantes == d["demanda"]["solicitantes"] + d["demanda"]["sin_resolver"]
    assert res.personas_beneficiarias == 1 and res.incumplidas == 1
    assert res.reintegros_monto == Decimal(req.monto_total)
    assert "CURP o RFC" in res.notas

    # B3: pantalla y CSV del área responsable, con el corte y las definiciones.
    client.force_login(usuarios["dir_drff"])
    detalle = client.get(reverse("seguimiento:cierre_detalle", args=[ej.pk])).content.decode()
    assert 'data-prueba="abrir-analisis"' in detalle
    html = client.get(reverse("seguimiento:analisis", args=[ej.pk]), {"corte": timezone.localdate().isoformat()})
    assert html.status_code == 200
    texto = html.content.decode()
    assert "Análisis del ejercicio" in texto and aprob["texto"] in texto and "Sin dato" in texto
    assert exp.folio not in texto                                    # solo agregados
    archivo = client.get(reverse("seguimiento:analisis_csv", args=[ej.pk]))
    contenido = archivo.content.decode("utf-8-sig")
    assert archivo.status_code == 200 and "Corte" in contenido and "tasa_" not in contenido.split("\n")[0]
    assert analisis.DEFINICIONES["saldo_exigible"] in contenido
    client.force_login(usuarios["del_amecameca"])
    assert client.get(reverse("seguimiento:analisis", args=[ej.pk])).status_code == 403
