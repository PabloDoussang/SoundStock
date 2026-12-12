from django.contrib import admin
from django.conf import settings
from django.urls import include, path
from django.views.generic import TemplateView

from api.bodega_cliente import bodega_externa
from usuarios import views

urlpatterns = [
    path('ingresar/', views.ingresar, name='login'),
    path('salir/', views.salir, name='logout'),
    path('app/', TemplateView.as_view(template_name='react/index.html'), name='react_inventory'),
    path('api/', include('api.urls')),
    path('bodega-externa/', bodega_externa, name='bodega_externa'),
    path('productos/', include('catalogo.urls')),
    path('usuarios/', include('usuarios.urls')),
    path('', include('inventario.urls')),
]

if settings.HABILITAR_DJANGO_ADMIN:
    urlpatterns += [path('admin/', admin.site.urls)]
