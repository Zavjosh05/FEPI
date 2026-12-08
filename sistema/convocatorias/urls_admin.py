from django.urls import path

from . import views_admin

app_name = "admin_convocatorias"

urlpatterns = [
    path("programas/", views_admin.lista_programas, name="programas"),
    path("programas/nuevo/", views_admin.nuevo_programa, name="programa_nuevo"),
    path("programas/<int:pk>/editar/", views_admin.editar_programa, name="programa_editar"),
    path("programas/<int:pk>/eliminar/", views_admin.eliminar_programa, name="programa_eliminar"),
    path("convocatorias/", views_admin.lista_convocatorias, name="convocatorias"),
    path("convocatorias/nueva/", views_admin.nueva_convocatoria, name="convocatoria_nueva"),
    path("convocatorias/<int:pk>/editar/", views_admin.editar_convocatoria, name="convocatoria_editar"),
    path("convocatorias/<int:pk>/estado/<str:nuevo_estado>/", views_admin.cambiar_estado, name="convocatoria_estado"),
    path("convocatorias/<int:pk>/eliminar/", views_admin.eliminar_convocatoria, name="convocatoria_eliminar"),
    path("convocatorias/<int:pk>/duplicar/", views_admin.duplicar_convocatoria, name="convocatoria_duplicar"),
    path("convocatorias/<int:pk>/vista-previa/", views_admin.vista_previa_convocatoria, name="convocatoria_vista_previa"),
]
