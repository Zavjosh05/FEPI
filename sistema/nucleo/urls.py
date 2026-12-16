from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "nucleo"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("entrar/", views.Entrar.as_view(), name="entrar"),
    path("salir/", auth_views.LogoutView.as_view(), name="salir"),
    path("cambiar-contrasena/", views.cambiar_contrasena, name="cambiar_contrasena"),
    path("campo/", views.vista_campo_tecnico, name="campo_inicio"),
    path("campo/visita/<int:pk>/", views.vista_campo_visita, name="campo_visita"),
    path("campo/visita/<int:pk>/tomar/", views.campo_tomar_visita, name="campo_tomar"),
    path("campo/visita/<int:pk>/liberar/", views.campo_liberar_visita, name="campo_liberar"),
    path("campo/disponibilidad/", views.campo_disponibilidad, name="campo_disponibilidad"),
    path("campo/visita/<int:pk>/poligonos.json", views.campo_poligonos_json, name="campo_poligonos"),
    path("campo/visita/<int:pk>/terreno.json", views.campo_terreno_json, name="campo_terreno"),
    path("campo/visita/<int:pk>/importar/", views.campo_importar_vertices, name="campo_importar"),
    path("expediente/<str:folio>/visita/programar/", views.programar_visita_vista, name="programar_visita"),
    path("verificacion/", views.vista_verificador, name="verificacion_inicio"),
    path("verificacion/<str:folio>/tomar/", views.tomar_verificacion_vista, name="verificacion_tomar"),
    path("verificacion/<str:folio>/", views.vista_verificador_detalle, name="verificacion_detalle"),
    path("bandeja/", views.ver_bandeja, name="bandeja"),
    path("bandeja/asignar/<str:folio>/", views.asignar_expediente, name="asignar_expediente"),
    path("bandeja/tomar/<str:folio>/", views.tomar_expediente, name="tomar_expediente"),
    path("expediente/<str:folio>/digital/", views.expediente_digital_vista, name="expediente_digital"),
    path("expediente/<str:folio>/digital/zip/", views.expediente_digital_zip, name="expediente_digital_zip"),
    path("expediente/<str:folio>/digital/documento/<int:pk>/identificacion/", views.documento_identificacion_pdf, name="documento_identificacion"),
    path("expediente/<str:folio>/digital/formato/<str:clave>/", views.formato_estandar_pdf, name="formato_estandar_pdf"),
    path("expediente/<str:folio>/digital/satelital/", views.revision_satelital_pdf, name="revision_satelital_pdf"),
    path("expediente/<str:folio>/correccion/solicitar/", views.solicitar_correccion_vista, name="solicitar_correccion"),
    path("expediente/<str:folio>/correccion/reconfirmar/", views.reconfirmar_paso_vista, name="reconfirmar_paso"),
    path("correcciones/<int:pk>/resolver/", views.resolver_correccion_vista, name="resolver_correccion"),
    path("documentos/<int:pk>/", views.descargar_documento, name="documento"),
    path("acuses/verificar/<str:folio>/", views.verificar_acuse, name="acuse_verificar"),
    path("acuses/<str:folio>/imprimir/", views.imprimir_acuse, name="acuse_imprimir"),
    path("acuses/<str:folio>/", views.descargar_acuse, name="acuse"),
    path("salud/", views.salud, name="salud"),
]
