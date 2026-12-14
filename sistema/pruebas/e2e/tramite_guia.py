"""Pasos del trámite por pantalla, uno por método, para los recorridos completos de CC (U41) y MFS (U42).

Cada método entra con la cuenta que atiende ese paso, llega al expediente desde su bandeja y deja el folio listo para el
siguiente. Los datos salen de ``datos(paso)``: la sección ``operacion`` de la guía del programa o un diccionario de la prueba.
Ningún paso cambia el estado por servicios ni entra por una dirección escrita a mano.
"""
import re
from datetime import timedelta

from django.utils import timezone
from playwright.sync_api import expect

from nucleo.demo import CONTRASENA_DEMO
from nucleo.models import Expediente, Tecnico

from ..ayudantes_campo import responder_en_pagina
from ..ayudantes_comite import llenar_acta
from . import _guia
from ._pasos_registro import _llenar_paso, _perfil, preparar_envio
from .conftest import ir_a
from .test_recorrido_sprint_2_completo import Recorrido


def fecha(valor):
    hoy = timezone.localdate()
    return {"{hoy}": hoy, "{manana}": hoy + timedelta(days=1)}.get(valor, valor)


def elegir_texto(select, texto):
    """Elige la opción cuyo texto contiene ``texto`` (la guía dice lo que se ve en la lista)."""
    valor = select.evaluate("(s, t) => { const o = [...s.options].find(o => o.text.includes(t)); return o ? o.value : null; }",
                            texto)
    assert valor is not None, f"No hay una opción con «{texto}»"
    select.select_option(valor)


def solicitar(r, page, direc, folio, n):
    r.relevo(direc)
    _guia.abrir_visible(r, folio)
    r.siguiente_paso(f"Solicitar la ministración {n}")
    with page.expect_navigation():
        page.click(f"[data-prueba=form-envio-m{n}] button")
    expect(page.locator(f"[data-prueba=form-envio-m{n}], [data-prueba=envio-solicitud], [data-prueba=solicitud-m{n}]").first
           ).to_contain_text("Enviada")


def pagar(r, page, folio, n, v):
    r.relevo("finanzas")
    _guia.abrir_visible(r, folio)
    r.siguiente_paso(f"Revisar la solicitud de pago de la ministración {n}")
    page.click(f"[data-prueba=form-revision-m{n}] button:has-text('Aceptar')")
    pago = page.locator(f"[data-prueba=form-pago-m{n}]")
    pago.locator("input[name=referencia]").fill(v["referencia"])
    pago.locator("input[name=fecha_pago]").fill(fecha(v["fecha_pago"]).isoformat())
    pago.locator("button:has-text('Registrar el pago')").click()
    expect(page.locator(f"[data-prueba=pago-m{n}]")).to_contain_text("Pagada")


class Tramite:
    """Un folio de principio a fin. ``guia`` es la carpeta de ``datos_prueba_programas`` de la que salen los archivos."""

    def __init__(self, page, live_server, entrar, captura, tmp_path, guia, datos, *, delegacion=None, direccion="dir_drff"):
        self.page, self.entrar, self.guia, self.datos = page, entrar, guia, datos
        self.programa = guia.split("_")[0]
        self.deleg = delegacion or _guia.captura(guia)["usuario_ventanilla"]
        self.direc = direccion
        self.r = Recorrido(page, live_server, entrar, captura, tmp_path)
        self.folio = None

    @property
    def exp(self):
        return Expediente.objects.get(folio=self.folio)

    def abrir(self, usuario, pestana=None):
        self.r.relevo(usuario)
        _guia.abrir_visible(self.r, self.folio, pestana)

    def registrar_dictamen(self, cual):
        """Guarda el dictamen y, si la pantalla lo rechaza, la falla dice los errores que se ven."""
        page = self.page
        with page.expect_navigation():
            page.click(f"button:has-text('Registrar dictamen {cual}')")
        errores = page.locator(".alert-danger:visible, .invalid-feedback:visible, .text-danger:visible").all_inner_texts()
        assert "pestana=dictamenes" in page.url, f"No se registró el dictamen {cual}: {errores}"

    def archivo(self, ruta):
        return _guia.archivo(self.guia, ruta)

    # ------------------------------------------------------------------------------------------------ Registro
    def registrar(self, envio=None, *, faltantes=0):
        """Registro en cinco pasos. Con ``faltantes`` espera el aviso en lugar del acuse."""
        page = self.page
        envio = envio or preparar_envio(self.guia)
        antes = set(Expediente.objects.values_list("pk", flat=True))
        self.r.relevo(self.deleg)
        page.get_by_role("link", name="+ Registrar solicitud").click()
        expect(page.locator("[data-prueba=pasos-registro]")).to_be_visible()
        if page.locator("[data-prueba=paso-siguiente]").is_hidden():
            page.click("[data-prueba=cambiar-vista]")
        expect(page.locator("[data-prueba=paso-siguiente]")).to_be_visible()
        _perfil(page, envio)
        for n in range(1, 6):
            _llenar_paso(page, envio)
            if n < 5:
                page.click("[data-prueba=paso-siguiente]")
        expect(page.locator("[data-prueba=resultado-esperado]")).to_contain_text(
            f"aviso de documentación faltante ({faltantes})" if faltantes else "folio y acuse")
        with page.expect_navigation():
            page.click("[data-prueba=boton-registrar-solicitud]")
        self.folio = page.locator(".folio-titulo").inner_text()
        exp = Expediente.objects.exclude(pk__in=antes).get()
        assert exp.folio == self.folio and exp.programa.clave == self.programa
        self.comprobar_acuses(recepcion=0 if faltantes else 1, aviso_faltantes_ventanilla=1 if faltantes else 0)
        return exp

    def comprobar_acuses(self, **tipos):
        hay = {t: self.exp.acuses.filter(tipo=t).count() for t in tipos}
        assert hay == tipos, hay

    def revisar_requisito(self, clave, estado, ruta=None, *, abierto=False):
        """En «Requisitos»: guarda la decisión de un renglón. Devuelve el renglón para comprobar lo que dice."""
        fila = self.page.locator(f"tbody.req-fila[data-clave='{clave}']")
        if not abierto:
            fila.get_by_role("button", name="Revisar").click()
        formulario = fila.locator("form")
        expect(formulario).to_be_visible()
        formulario.locator("select[name=estado]").select_option(estado)
        if ruta:
            formulario.locator("input[type=file]").set_input_files(ruta)
        with self.page.expect_response(lambda x: x.request.method == "POST" and "/requisito" in x.url):
            formulario.get_by_role("button", name="Guardar").click()
        self.page.wait_for_function("() => !document.querySelector('.htmx-request, .htmx-swapping, .htmx-settling')")
        return fila

    # ------------------------------------------------------------------------------------------------ Visita
    def asignar_visita(self):
        v, page = self.datos("visita_asignar"), self.page
        self.abrir(self.deleg, "ubicacion")
        if v.get("terreno"):   # no lo pidió el registro y este programa lo necesita antes de programar (A3)
            expect(page.locator("[data-prueba=sin-terreno]")).to_contain_text("Falta")
            adjunto = page.locator("[data-prueba=form-subir-terreno]")
            adjunto.locator("input[type=file]").set_input_files(self.archivo(v["terreno"]))
            with page.expect_navigation():
                adjunto.get_by_role("button", name="Adjuntar").click()
            expect(page.locator("[data-prueba=tarjeta-visita-campo]")).to_contain_text("Cargado en Documentos")
        form = page.locator("[data-prueba=form-asignar-visita]")
        form.locator("label:has-text('Elegir a un técnico')").click()
        elegir_texto(form.locator("select[name=tecnico]"), v["tecnico"])
        form.locator("input[name=fecha_programada]").fill(fecha(v["fecha_programada"]).isoformat())
        form.locator("input[name=lugar_reunion]").fill(v["lugar_reunion"])
        with page.expect_navigation():
            form.locator("button[type=submit]").click()
        expect(page.locator("[data-prueba=estado-visita]")).to_contain_text(v["tecnico"].replace("Ing. ", ""))

    def entrar_en_campo(self, usuario, destino):
        """Cuentas de campo: su inicio es /campo/ o /verificacion/, no la bandeja."""
        page = self.page
        page.click("button:has-text('Salir')")
        page.fill("#id_username", usuario)
        page.fill("#id_password", CONTRASENA_DEMO)
        page.click("button[type=submit]")
        page.wait_for_url(f"**/{destino}/**")

    def levantar_poligono(self, usuario="tec_amecameca", vertices=4):
        v, page = self.datos("visita_campo"), self.page
        self.entrar_en_campo(usuario, "campo")
        tarjeta = page.locator("[data-prueba=lista-visitas-campo] .card", has_text=self.folio)
        expect(tarjeta).to_have_count(1)
        tarjeta.locator("a:has-text('Abrir visita y levantar polígono')").click()
        page.wait_for_selector("#mapa-campo[data-listo='1']")
        page.set_input_files("[data-prueba=input-importar-poligono]", self.archivo(v["importar"]))
        expect(page.locator("[data-prueba='tabla-vertices-campo'] tbody tr")).to_have_count(vertices)
        responder_en_pagina(page)
        page.select_option("select[name=resultado]", label=v["resultado"])
        page.click("[data-prueba=btn-cerrar-visita]")
        expect(page.locator("[data-prueba=visita-cerrada]")).to_be_visible()
        visita = self.exp.visitas_campo.get()
        assert visita.tecnico == Tecnico.objects.get(usuario__username=usuario) and visita.verificada

    # ------------------------------------------------------------------------------------------------ Dirección y dictámenes
    def enviar_a_direccion(self):
        self.abrir(self.deleg, "requisitos")
        self.page.click("[data-prueba=boton-enviar]")
        self.page.wait_for_url("**pestana=documentos")
        self.r.estado("En revisión de la Dirección")

    def abrir_validacion(self):
        self.r.relevo(self.direc)
        self.r.abrir(self.folio, "En revisión de la Dirección")
        self.page.click("a:has-text('Validar expediente')")
        self.page.wait_for_url("**/validar/")

    def validar(self):
        self.abrir_validacion()
        self.page.click("button:has-text('Validar expediente')")
        self.page.wait_for_url("**pestana=validacion")
        self.r.estado("Validado · en dictamen")

    def dictaminar(self):
        page, v = self.page, self.datos("dictamen_tecnico")
        self.abrir(self.direc, "dictamenes")
        page.click("a:has-text('Elaborar dictamen técnico')")
        page.wait_for_url("**/dictamen/tecnico/**")
        for criterio in page.locator("#tabla-verificacion tr[data-criterio]").all():
            si = criterio.locator("label[for$='-si']")
            if si.count() and si.is_visible():
                si.click()
        page.check("input[name=resultado][value=factible]")
        if v.get("superficie_factible_ha"):
            page.fill("#id_superficie_factible_ha", v["superficie_factible_ha"])
        page.fill("#id_motivo", v["motivo"])
        self.registrar_dictamen("técnico")
        expect(page.locator("[data-prueba=resumen-tecnico]")).to_contain_text("Factible")

        v = self.datos("dictamen_juridico")
        self.abrir("juridica", "dictamenes")
        page.click("a:has-text('Elaborar dictamen jurídico')")
        page.wait_for_url("**/dictamen/juridico/**")
        expect(page.locator("[data-prueba=cotejo]")).to_contain_text("Sin coincidencias")
        for si in page.locator("label[for^=doc-][for$='-si']").all():
            si.click()
        elegir_texto(page.locator("#id_tipo_documento"), v["tipo_documento"])
        page.check("#id_titular_coincide_0")
        page.fill("#id_superficie_documento_ha", v["superficie_documento_ha"])
        expect(page.locator("#id_hay_conflicto")).not_to_be_checked()
        page.check("#id_resultado_0")
        page.fill("#id_motivo", v["motivo"])
        self.registrar_dictamen("jurídico")
        expect(page.locator("[data-prueba=resumen-juridico]")).to_contain_text("Procedente")
        self.r.estado("Dictaminada")

    # ------------------------------------------------------------------------------------------------ Comité y publicación
    def aprobar(self):
        page, v = self.page, self.datos("comite_sesion")
        self.r.relevo("comite")
        ir_a(page, "Sesiones del Comité")
        page.click("a:has-text('Nueva sesión de aprobación')")
        page.wait_for_url("**/sesiones/nueva/**")
        page.select_option("#id_ejercicio", label=v["ejercicio"])
        page.select_option("#id_caracter", label=v["caracter"])
        page.check("#id_inmediata")
        page.fill("#id_presupuesto", v["presupuesto"])
        page.fill("#id_lugar", v["lugar"])
        page.fill("#id_orden_del_dia", v["orden_del_dia"].replace("\\n", "\n"))
        page.click("button:has-text('Crear sesión')")
        expect(page.locator("body")).to_contain_text("Sesión demostrativa")
        expect(page.locator("[data-listado=beneficiaria]")).to_contain_text(self.folio)
        llenar_acta(page)
        page.check("#id_autoriza_publicacion")
        page.click("button:has-text('Registrar acta')")
        expect(page.locator("[data-prueba=acta]")).to_contain_text("Acta registrada")
        assert self.exp.estado.clave == "aprobada"

    def publicar_y_notificar(self):
        page = self.page
        self.r.relevo(self.direc)
        self.r.bandeja()
        page.locator("[data-prueba=panel-por-publicar] li", has_text=f"{self.programa} 2026").locator("a").first.click()
        page.wait_for_url("**/contrato/publicacion/**")
        page.click("button:has-text('Publicar los listados')")
        expect(page.locator("[data-prueba=publicada]")).to_contain_text("AC-")

        v = self.datos("notificacion")
        self.abrir(self.deleg)
        self.r.siguiente_paso("Notificar a la persona beneficiaria")
        page.wait_for_url("**/contrato/notificaciones/**")
        fila = page.locator("tr[data-tipo=resultados]", has_text=self.folio)
        expect(fila).to_have_count(1)
        if fila.locator("summary").count():
            fila.locator("summary").click()
        elegir_texto(fila.locator("select"), v["medio"])
        fila.locator("textarea").fill(v["observaciones"])
        fila.locator("button:has-text('Registrar notificación')").click()
        expect(page.locator("#mensajes .alert-success")).to_contain_text("Notificación registrada")

    # ------------------------------------------------------------------------------------------------ Contrato y firma
    def contratar(self):
        page, r, v = self.page, self.r, self.datos("modelo_contrato")
        self.abrir(self.direc)
        r.siguiente_paso("Elaborar el contrato")
        if page.locator("[data-prueba=sin-modelo-validado]").count():
            from contrato import contratos

            page.click("[data-prueba=sin-modelo-validado] a:has-text('Modelos de contrato')")
            fila = page.locator("[data-prueba=lista-modelos] tr[data-modelo]", has_text=v["programa"])
            if not fila.count():
                page.select_option("#base_ejercicio", label=v["base_ejercicio"])
                page.click("button:has-text('Crear plantilla base')")
            else:
                fila.first.locator("a").click()
            texto = page.locator("#id_texto").input_value() or page.locator("[data-prueba=texto-modelo]").inner_text()
            page.fill("#id_texto", texto.replace(contratos.MARCA_BORRADOR, "").strip())
            _guia.guardar_version_y_relevar(page, r)
            page.check("#id_decision_0")
            page.fill("#id_observaciones", v["observaciones"])
            page.click("button:has-text('Registrar la revisión')")
            expect(page.locator("[data-prueba=estado-version]")).to_contain_text("Validada")
            self.abrir(self.direc)
            r.siguiente_paso("Elaborar el contrato")
        page.click("button:has-text('Elaborar el contrato')")
        expect(page.locator("[data-prueba=estado-contrato]")).to_contain_text("Elaborado")
        page.click("button:has-text('Enviar a la Delegación')")
        expect(page.locator("[data-prueba=envio-contrato]")).to_contain_text("AC-")

    def firmar(self):
        page, v = self.page, self.datos("firma")
        self.abrir(self.deleg)
        self.r.siguiente_paso("Registrar la firma del contrato")
        page.fill("#id_firmante_nombre", v["firmante_nombre"])
        for caja in page.locator("#form-firma input[type=checkbox][id^=id_v_]").all():
            caja.check()
        page.set_input_files("#id_archivo", self.archivo(v["archivo"]))
        # Formalización propia del programa (en MFS, contrato de servicios técnicos y carta compromiso del prestador).
        for elemento, (ruta, dato) in v.get("elementos", {}).items():
            page.set_input_files(f"#id_e_{elemento}_archivo", self.archivo(ruta))
            if dato:
                page.fill(f"#id_e_{elemento}_dato", dato)
        page.click("button:has-text('Registrar la firma')")
        expect(page.locator("[data-prueba=firma-contrato]")).to_contain_text("Contrato firmado")

    # ------------------------------------------------------------------------------------------------ Pagos y cierre
    def entregar_cuenta(self):
        page, v = self.page, self.datos("oficio_cuenta")
        self.r.relevo(self.deleg)
        self.r.bandeja()
        page.click(f"[data-prueba=panel-oficios-por-emitir] a:has-text('{self.folio}')")
        page.click("[data-prueba=oficio-pago] button:has-text('Emitir el oficio')")
        expect(page.locator("[data-prueba=oficio-pago]")).to_contain_text(f"OFP-{self.programa}-2026-")
        page.set_input_files("#form-comprobante input[type=file]", self.archivo(v["comprobante"]))
        page.click("#form-comprobante button[type=submit]")
        expect(page.locator("[data-prueba=comprobante-cuenta]")).to_contain_text("Recibido el")

    def ministrar(self, n):
        solicitar(self.r, self.page, self.direc, self.folio, n)
        pagar(self.r, self.page, self.folio, n, self.datos(f"pago_m{n}"))

    def del_registro_a_la_ministracion_1(self):
        """Desde la visita asignada por la Delegación hasta el primer pago."""
        self.asignar_visita()
        self.levantar_poligono()
        self.enviar_a_direccion()
        self.validar()
        self.dictaminar()
        self.del_comite_a_la_ministracion_1()

    def del_comite_a_la_ministracion_1(self):
        self.aprobar()
        self.publicar_y_notificar()
        self.contratar()
        self.firmar()
        self.entregar_cuenta()
        self.ministrar(1)

    def cerrar(self):
        page = self.page
        self.abrir(self.direc, "seguimiento")
        page.click("[data-prueba=cerrar-expediente]")
        expect(page.locator("[data-prueba=expediente-cerrado]")).to_be_visible()
        self.r.estado("Ejercicio cerrado")
        assert self.exp.estado.clave == "ejercicio_cerrado"

    def comprobar_pagos(self, importes):
        """Los importes de «Pagos» son los de la base y no queda saldo."""
        page = self.page
        pagos = list(self.exp.solicitudes_pago.order_by("ministracion").values_list("ministracion", "importe", "pago__importe"))
        assert pagos == [(n, i, i) for n, i in enumerate(importes, 1)], pagos
        total = sum(importes)
        self.r.pestana("pagos")
        expect(page.locator("[data-prueba=saldo-pago] dd")).to_have_text([f"${total:,.2f}", f"${total:,.2f}", "$0.00"])

    def etiqueta_estado(self, texto):
        expect(self.page.locator("[data-prueba=estado]")).to_contain_text(re.compile(texto))
