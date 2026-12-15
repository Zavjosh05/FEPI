from django.urls import path

from .vistas import aprobacion, juridico, listados, programacion, seguimiento, sesiones, tecnico

app_name = "dictamen"

urlpatterns = [
    # HU-2.1
    path("tecnico/<str:folio>/", tecnico.dictaminar, name="tecnico"),
    path("tecnico/<str:folio>/mapa.json", tecnico.mapa, name="tecnico_mapa"),
    path("listado/", tecnico.listado, name="listado"),
    # Candidatos y beneficiarios (dos vistas)
    path("candidatos/", listados.candidatos, name="candidatos"),
    path("beneficiarios/", listados.beneficiarios, name="beneficiarios"),
    # HU-2.2
    path("juridico/<str:folio>/", juridico.dictaminar, name="juridico"),
    path("incumplidas/", juridico.incumplidas, name="incumplidas"),
    path("incumplidas/<str:catalogo>/<int:pk>/baja/", juridico.baja, name="incumplida_baja"),
    # Sesiones (comunes a HU-2.3, HU-2.4 y HU-8.10)
    path("sesiones/", sesiones.lista, name="sesiones"),
    path("sesiones/programacion/", programacion.cola, name="programacion_sesiones"),
    path("sesiones/programacion/ejecutar/", programacion.ejecutar_programacion, name="programacion_ejecutar"),
    path("sesiones/programacion/<int:pk>/mover/", programacion.mover_programacion, name="programacion_mover"),
    path("sesiones/nueva/", sesiones.nueva, name="sesion_nueva"),
    path("sesiones/<int:pk>/", sesiones.detalle, name="sesion"),
    path("sesiones/<int:pk>/documento/", sesiones.documento, name="sesion_documento"),
    path("sesiones/<int:pk>/documento/<int:doc>/", sesiones.descargar_documento, name="sesion_documento_archivo"),
    path("sesiones/<int:pk>/convocar/", sesiones.convocar, name="sesion_convocar"),
    path("sesiones/<int:pk>/generar-documentos/", sesiones.generar_documentos, name="sesion_generar_documentos"),
    # Sesiones de demostración: deshacer el acta, eliminarla y autorizar la publicación sin otra sesión (14-dic-2026)
    path("sesiones/<int:pk>/deshacer-acta/", sesiones.deshacer_acta, name="sesion_deshacer_acta"),
    path("sesiones/<int:pk>/eliminar/", sesiones.eliminar, name="sesion_eliminar"),
    path("sesiones/<int:pk>/autorizar-publicacion/", sesiones.autorizar_publicacion, name="sesion_autorizar_publicacion"),
    # HU-2.3
    path("sesiones/<int:pk>/proponer/", aprobacion.proponer, name="sesion_proponer"),
    path("sesiones/<int:pk>/ajustar/<int:resolucion>/", aprobacion.ajustar, name="sesion_ajustar"),
    path("sesiones/<int:pk>/acta/", aprobacion.acta, name="sesion_acta"),
    # HU-2.4 · Reasignaciones e incidentes
    path("sesiones/<int:pk>/acuerdo/", seguimiento.acuerdo, name="sesion_acuerdo"),
    path("sesiones/<int:pk>/cerrar/", seguimiento.cerrar, name="sesion_cerrar"),
    path("acuerdos/<int:pk>/cumplir/", seguimiento.cumplir, name="acuerdo_cumplir"),
]
