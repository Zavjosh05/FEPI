"""Pruebas de HU-8.4 · Usuarios, departamentos, roles y permisos (Paso 01)."""
from datetime import date

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from nucleo import permisos, views_admin
from nucleo.models import ClaveRol, RolUsuario, Tecnico, TipoTecnico, TipoUnidad, Unidad, Usuario, expedientes_visibles
from nucleo.trazabilidad import renglones
from recepcion import servicios as rec_servicios

from .fixtures_m2 import *  # noqa: F401,F403
from .fixtures_m3 import *  # noqa: F401,F403


@pytest.mark.django_db
def test_hu_8_4_alta_tecnico_y_verificador_entran_a_su_vista_propia(client, usuarios, contrasena):
    ame = Unidad.objects.get(clave="AMECAMECA")
    client.force_login(usuarios["admin"])

    resp = client.post(reverse("administracion:usuario_nuevo"), {
        "username": "tec_nuevo_prueba",
        "first_name": "Mario",
        "last_name": "Campos",
        "email": "mario.campos@example.com",
        "unidad": ame.pk,
        "cargo": "Técnico de campo",
        "roles": [ClaveRol.TECNICO_CAMPO],
        "password": "ClaveSegura2026",
    })
    assert resp.status_code == 302
    tec_u = Usuario.objects.get(username="tec_nuevo_prueba")
    assert tec_u.tiene_rol(ClaveRol.TECNICO_CAMPO)
    assert tec_u.es_solo_tecnico
    assert tec_u.perfiles_tecnico.exists()

    resp2 = client.post(reverse("administracion:usuario_nuevo"), {
        "username": "ver_nuevo_prueba",
        "first_name": "Lucía",
        "last_name": "Vargas",
        "email": "lucia.vargas@example.com",
        "unidad": ame.pk,
        "cargo": "Verificadora",
        "roles": [ClaveRol.VERIFICADOR],
        "password": "ClaveSegura2026",
    })
    assert resp2.status_code == 302
    ver_u = Usuario.objects.get(username="ver_nuevo_prueba")
    assert ver_u.es_solo_verificador

    # El técnico entra y es dirigido a /campo/
    client.logout()
    login_tec = client.post(reverse("nucleo:entrar"), {"username": "tec_nuevo_prueba", "password": "ClaveSegura2026"})
    assert login_tec.status_code == 302
    assert login_tec.url == reverse("nucleo:campo_inicio")
    assert client.get(reverse("nucleo:campo_inicio")).status_code == 200

    # El verificador entra y es dirigido a /verificacion/
    client.logout()
    login_ver = client.post(reverse("nucleo:entrar"), {"username": "ver_nuevo_prueba", "password": "ClaveSegura2026"})
    assert login_ver.status_code == 302
    assert login_ver.url == reverse("nucleo:verificacion_inicio")
    assert client.get(reverse("nucleo:verificacion_inicio")).status_code == 200


@pytest.mark.django_db
def test_hu_8_4_sin_rol_administrador_recibe_403(client, usuarios):
    for nombre in ("del_amecameca", "dir_drff", "tec_amecameca", "ver_amecameca", "tit_amecameca"):
        client.force_login(usuarios[nombre])
        assert client.get(reverse("administracion:usuarios")).status_code == 403
        assert client.get(reverse("administracion:departamentos")).status_code == 403
        assert client.get(reverse("administracion:usuario_nuevo")).status_code == 403


@pytest.mark.django_db
def test_hu_8_4_desactivacion_y_no_se_puede_borrar_usuario_con_historial(client, usuarios):
    ame = Unidad.objects.get(clave="AMECAMECA")
    creado = views_admin.crear_usuario(
        usuarios["admin"],
        username="op_temporal",
        first_name="Pedro",
        last_name="Nava",
        unidad=ame,
        roles=[ClaveRol.OPERADOR],
        password="ClaveSegura2026",
    )
    assert creado.history.exists()

    # Intento de borrado por servicio y por vista: bloqueado
    with pytest.raises(ValidationError):
        views_admin.eliminar_usuario(usuarios["admin"], creado)

    client.force_login(usuarios["admin"])
    resp_del = client.post(reverse("administracion:usuario_eliminar", args=[creado.pk]))
    assert resp_del.status_code == 400
    assert Usuario.objects.filter(pk=creado.pk).exists()

    # Desactivación sí procede y queda en historial
    resp_des = client.post(reverse("administracion:usuario_desactivar", args=[creado.pk]), {"motivo": "Baja temporal"})
    assert resp_des.status_code == 302
    creado.refresh_from_db()
    assert creado.is_active is False


@pytest.mark.django_db
def test_hu_8_4_cambio_unidad_exige_motivo_y_deja_trazabilidad(usuarios):
    ame = Unidad.objects.get(clave="AMECAMECA")
    tol = Unidad.objects.get(clave="TOLUCA")
    u = views_admin.crear_usuario(
        usuarios["admin"],
        username="op_traza",
        first_name="Ana",
        last_name="Solís",
        unidad=ame,
        cargo="Ventanilla",
        roles=[ClaveRol.OPERADOR],
        password="ClaveSegura2026",
    )

    # Cambiar unidad sin motivo falla
    with pytest.raises(ValidationError, match="motivo"):
        views_admin.actualizar_usuario(
            usuarios["admin"], u,
            first_name="Ana", last_name="Solís", unidad=tol, motivo_cambio_unidad="",
            cargo="Ventanilla", roles=[ClaveRol.OPERADOR],
        )

    # Con motivo guarda y registra valores anteriores y nuevos
    views_admin.actualizar_usuario(
        usuarios["admin"], u,
        first_name="Ana María", last_name="Solís", unidad=tol,
        motivo_cambio_unidad="Rotación anual de personal",
        cargo="Titular adjunta", roles=[ClaveRol.OPERADOR, ClaveRol.TITULAR],
    )
    u.refresh_from_db()
    assert u.unidad == tol
    assert u.tiene_rol(ClaveRol.TITULAR)

    filas = renglones("Usuario", u.history.all())
    assert len(filas) >= 2
    ultimo = filas[-1]
    assert ultimo["usuario"] == usuarios["admin"]
    assert ultimo["fecha_hora"] is not None
    cambios_por_campo = {c["campo"]: (c["antes"], c["despues"]) for c in ultimo["cambios"]}
    assert any(ame.nombre in antes and tol.nombre in despues for antes, despues in cambios_por_campo.values())


@pytest.mark.django_db
def test_hu_8_4_restablecer_contrasena_temporal_obliga_cambio(client, usuarios):
    ame = Unidad.objects.get(clave="AMECAMECA")
    u = views_admin.crear_usuario(
        usuarios["admin"],
        username="op_reset",
        first_name="Luis",
        last_name="Paz",
        unidad=ame,
        roles=[ClaveRol.OPERADOR],
        password="ClaveInicial2026",
    )

    client.force_login(usuarios["admin"])
    resp = client.post(reverse("administracion:usuario_restablecer", args=[u.pk]), follow=True)
    assert resp.status_code == 200
    u.refresh_from_db()
    assert u.debe_cambiar_contrasena is True
    temporal = resp.context["contrasena_temporal"]
    assert len(temporal) == 12

    # Al entrar con la contraseña temporal, cualquier ruta redirige a cambiar contraseña
    client.logout()
    r_login = client.post(reverse("nucleo:entrar"), {"username": "op_reset", "password": temporal})
    assert r_login.status_code == 302
    assert r_login.url == reverse("nucleo:cambiar_contrasena")

    r_bandeja = client.get(reverse("nucleo:bandeja"))
    assert r_bandeja.status_code == 302
    assert r_bandeja.url == reverse("nucleo:cambiar_contrasena")

    # Al cambiar contraseña se desbloquea el acceso
    r_cambio = client.post(reverse("nucleo:cambiar_contrasena"), {
        "nueva": "MiNuevaClave2026",
        "confirmar": "MiNuevaClave2026",
    })
    assert r_cambio.status_code == 302
    u.refresh_from_db()
    assert u.debe_cambiar_contrasena is False
    assert client.get(reverse("nucleo:bandeja")).status_code == 200


@pytest.mark.django_db
@pytest.mark.usefixtures("recepcion_en_marzo")   # fechas fijas de marzo (W-69 parte 2)
def test_hu_8_4_tecnico_solo_ve_sus_visitas(client, usuarios, nueva_solicitud, pdf):
    exp1 = nueva_solicitud(nombre="Predio Visita Uno")
    exp2 = nueva_solicitud(nombre="Predio Visita Dos")

    rec_servicios.subir_terreno_declarado(usuarios["del_amecameca"], exp1, pdf("terreno1.pdf"), descripcion="Croquis 1")
    rec_servicios.subir_terreno_declarado(usuarios["del_amecameca"], exp2, pdf("terreno2.pdf"), descripcion="Croquis 2")

    tec1 = Tecnico.objects.get(clave="TEC-AME-01")
    tec2 = Tecnico.objects.get(clave="TEC-AME-02")
    assert tec1.usuario == usuarios["tec_amecameca"]

    rec_servicios.asignar_tecnico(usuarios["del_amecameca"], exp1, tec1, date(2026, 3, 10), "Cabecera Amecameca")
    rec_servicios.asignar_tecnico(usuarios["del_amecameca"], exp2, tec2, date(2026, 3, 11), "San Pedro Nexapa")

    visibles = list(expedientes_visibles(usuarios["tec_amecameca"]).values_list("pk", flat=True))
    assert visibles == [exp1.pk]
    assert permisos.puede(usuarios["tec_amecameca"], "ejecutar_visita_campo", exp1) is True
    assert permisos.puede(usuarios["tec_amecameca"], "ejecutar_visita_campo", exp2) is False

    client.force_login(usuarios["tec_amecameca"])
    html = client.get(reverse("nucleo:campo_inicio")).content.decode()
    assert exp1.folio in html
    assert exp2.folio not in html


@pytest.mark.django_db
def test_hu_8_4_departamentos_y_tabla_permisos(client, usuarios):
    client.force_login(usuarios["admin"])
    resp = client.post(reverse("administracion:departamento_nuevo"), {
        "clave": "SUB_PRUEBA",
        "nombre": "Subdirección de Prueba",
        "tipo": TipoUnidad.OTRA,
        "sede": "Metepec",
        "telefono": "7221234567",
        "activa": "1",
    })
    assert resp.status_code == 302
    u = Unidad.objects.get(clave="SUB_PRUEBA")
    assert u.history.exists()

    assert permisos.puede(usuarios["admin"], "administrar_usuarios") is True
    assert permisos.puede(usuarios["tit_amecameca"], "autorizar_correccion") is True
    assert permisos.puede(usuarios["del_amecameca"], "autorizar_correccion") is False
    assert permisos.puede(usuarios["ver_amecameca"], "ejecutar_verificacion_campo") is True
    assert permisos.puede(usuarios["tec_amecameca"], "ejecutar_verificacion_campo") is False


# ----------------------------------------------------------------------------- acciones ofrecidas (RU-04, U14.a)
@pytest.mark.django_db
def test_hu_8_4_preparar_sesiones_solo_se_ofrece_a_la_secretaria_tecnica(client, usuarios, cc):
    """Lo que la pantalla ofrece coincide con lo que la vista permite, también en la denegación directa."""
    nueva = reverse("dictamen:sesion_nueva")
    for nombre in ("comite", "dir_drff", "dir_dpf", "juridica", "admin"):
        client.force_login(usuarios[nombre])
        permitido = nombre == "comite"
        assert client.get(nueva).status_code == (200 if permitido else 403), nombre
        for ruta in ("dictamen:sesiones", "dictamen:programacion_sesiones"):
            resp = client.get(reverse(ruta), {"ejercicio": cc.pk})
            assert resp.status_code == 200
            html = resp.content.decode()
            assert (nueva in html) is permitido, (nombre, ruta)
            assert ("La Secretaría Técnica prepara las sesiones" in html) is not permitido, (nombre, ruta)


@pytest.mark.django_db
def test_hu_8_4_elaborar_el_contrato_solo_se_ofrece_al_area_responsable(client, usuarios, notificadas):
    _, (exp,) = notificadas("PS")
    elaborar = reverse("contrato:elaborar", args=[exp.folio])
    for nombre in ("dir_drff", "juridica", "admin"):
        client.force_login(usuarios[nombre])
        permitido = nombre == "dir_drff"
        assert client.get(elaborar).status_code == (200 if permitido else 403), nombre
        html = client.get(reverse("contrato:contratos")).content.decode()
        assert (elaborar in html) is permitido, nombre
        if nombre == "admin":  # consulta el expediente en lugar de recibir un botón que termina en «Prohibido»
            destino = reverse("recepcion:expediente", args=[exp.folio])
            assert destino in html and client.get(destino).status_code == 200


@pytest.mark.django_db
def test_hu_8_4_finanzas_no_recibe_un_enlace_al_catalogo_que_no_puede_abrir(client, usuarios):
    catalogo = reverse("dictamen:incumplidas")
    for nombre, permitido in (("juridica", True), ("finanzas", False)):
        client.force_login(usuarios[nombre])
        assert client.get(catalogo).status_code == (200 if permitido else 403)
        contenido = client.get(reverse("seguimiento:incumplimientos")).content.decode().split("<main", 1)[1]
        assert (f'href="{catalogo}"' in contenido) is permitido
        assert "Listado de Personas Beneficiarias Incumplidas" in contenido


# ----------------------------------------------------------------------------- menú por puesto y programa (RU-15, U28.a)
def _menu(client, usuario):
    client.force_login(usuario)
    enlaces = []
    for m in client.get(reverse("nucleo:bandeja")).context["menu_extra"]:
        enlaces += m["hijos"] if m.get("grupo") else [m]
    return enlaces


@pytest.mark.django_db
def test_hu_8_4_el_menu_distingue_los_pagos_y_oculta_los_vales_donde_no_aplican(client, usuarios):
    esperado = {  # usuario: (entradas de pagos, ve Vales, ve Firmas)
        # Un solo enlace de pagos conserva el nombre corto; con varios, cada uno dice qué hace.
        "admin": (["Solicitudes de pago", "Revisión de pagos"], True, True),
        "dir_drff": (["Pagos"], True, True),
        "dir_dpf": (["Pagos"], False, True),      # solo PEG: firma sí, planta no
        "del_amecameca": (["Solicitudes de pago"], True, True),
        "juridica": (["Pagos"], False, False),
        "finanzas": (["Revisión de pagos"], False, False),
    }
    for nombre, (pagos, vales, firmas) in esperado.items():
        enlaces = _menu(client, usuarios[nombre])
        nombres = [e["nombre"] for e in enlaces]
        assert len(nombres) == len(set(nombres)), (nombre, nombres)
        assert [n for n in nombres if "pago" in n.lower()] == pagos, nombre
        assert ("Vales" in nombres, "Firmas" in nombres) == (vales, firmas), nombre
        for e in enlaces:
            assert client.get(e["url"]).status_code == 200, (nombre, e["nombre"])


@pytest.mark.django_db
def test_hu_8_4_secciones_del_menu_segun_puesto(client, usuarios):
    for cuenta, seccion in (("comite", "Trabajo"), ("dir_dpf", "Consultas"), ("juridica", "Consultas")):
        enlaces = _menu(client, usuarios[cuenta])
        sesiones = next(e for e in enlaces if e["url"] == reverse("dictamen:sesiones"))
        assert sesiones["seccion"] == seccion
        assert all(e["seccion"] in {"Trabajo", "Consultas"} for e in enlaces)
