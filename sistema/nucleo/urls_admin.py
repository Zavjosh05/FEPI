from django.urls import path

from . import views_admin

app_name = "administracion"

urlpatterns = [
    path("", views_admin.inicio_admin, name="inicio"),
    path("usuarios/", views_admin.lista_usuarios, name="usuarios"),
    path("usuarios/nuevo/", views_admin.nuevo_usuario, name="usuario_nuevo"),
    path("usuarios/<int:pk>/editar/", views_admin.editar_usuario, name="usuario_editar"),
    path("usuarios/<int:pk>/desactivar/", views_admin.desactivar_usuario, name="usuario_desactivar"),
    path("usuarios/<int:pk>/eliminar/", views_admin.eliminar_usuario_vista, name="usuario_eliminar"),
    path("usuarios/<int:pk>/restablecer/", views_admin.restablecer_contrasena, name="usuario_restablecer"),
    path("departamentos/", views_admin.lista_departamentos, name="departamentos"),
    path("departamentos/nuevo/", views_admin.nuevo_departamento, name="departamento_nuevo"),
    path("departamentos/<int:pk>/editar/", views_admin.editar_departamento, name="departamento_editar"),
]
