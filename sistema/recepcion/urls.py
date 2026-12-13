from django.urls import path

from . import views

app_name = "recepcion"

urlpatterns = [
    path("registrar/", views.registrar, name="registrar"),
    path("registrar/campos/", views.campos_registro, name="campos_registro"),
    path("registrar/colonias/", views.colonias_por_cp_view, name="colonias_cp"),
    path("registrar/antecedentes/", views.antecedentes_registro, name="antecedentes_registro"),
    path("registrar/antecedentes/vista/", views.antecedente_vista, name="antecedente_vista"),
    path("registrar/delegacion/", views.delegacion_de_municipio, name="delegacion_municipio"),
    path("registrar/buscar-delegacion/", views.buscar_delegacion_municipio, name="buscar_delegacion_municipio"),
    path("registrar/municipio/<int:pk>/geojson/", views.municipio_geojson, name="municipio_geojson"),
    path("registrar/poligono-vista-previa/", views.poligono_vista_previa_registro, name="poligono_vista_previa_registro"),
    path("expediente/<str:folio>/", views.expediente, name="expediente"),
    path("expediente/<str:folio>/fo-pb-502/", views.fo_pb_502_pdf, name="fo_pb_502_pdf"),
    path("expediente/<str:folio>/solicitud-generada/", views.solicitud_generada_pdf, name="solicitud_generada_pdf"),
    path("expediente/<str:folio>/requisito/<int:pk>/", views.revisar_requisito, name="revisar_requisito"),
    path("expediente/<str:folio>/envio/", views.panel_envio, name="panel_envio"),
    path("expediente/<str:folio>/enviar/", views.enviar, name="enviar"),
    path("expediente/<str:folio>/estado/", views.cambiar_con_motivo, name="cambiar_estado"),
    path("expediente/<str:folio>/poligono/", views.registrar_poligono, name="poligono"),
    path("expediente/<str:folio>/poligonos.json", views.poligonos_geojson, name="poligonos_geojson"),
    path("expediente/<str:folio>/poligono/vista-previa/", views.vista_previa_poligono, name="poligono_vista_previa"),
    path("expediente/<str:folio>/poligono/<int:pk>/archivo/", views.archivo_poligono, name="archivo_poligono"),
    path("expediente/<str:folio>/terreno/", views.subir_terreno, name="subir_terreno"),
    path("expediente/<str:folio>/visita/asignar/", views.asignar_visita, name="asignar_visita"),
    path("expediente/<str:folio>/visita/<int:pk>/reasignar/", views.reasignar_visita, name="reasignar_visita"),
    path("expediente/<str:folio>/visita/<int:pk>/resultado/", views.registrar_resultado_visita, name="resultado_visita"),
    path("expediente/<str:folio>/visita/<int:pk>/minuta/", views.minuta_visita, name="minuta_visita"),
    path("expediente/<str:folio>/validar/", views.validar, name="validar"),
    path("expediente/<str:folio>/antecedente/", views.resolver_antecedente, name="resolver_antecedente"),
    path("expediente/<str:folio>/notificar/", views.notificar, name="notificar"),
]
