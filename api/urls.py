from django.urls import include, path
from rest_framework.routers import SimpleRouter

from . import integration, views

router = SimpleRouter()
router.register('products', views.ProductsViewSet, basename='api-product')
router.register('productos', views.ProductsViewSet, basename='api-product-es')

auth = [
    path('auth/login/', views.LoginView.as_view()),
    path('auth/refresh/', views.RefreshView.as_view()),
]
urlpatterns = [
    path('v0/', include(auth + [
        path('auth/me/', views.me),
        path('auth/logout/', views.TokenBlacklistView.as_view()),
        path('integracion/reposiciones/', integration.replenishments),
        path('integracion/stock-critico/', integration.critical_stock),
        path('integracion/despachos/', integration.dispatch),
    ] + router.urls)),
    path('v1/', include(auth + [
        path('productos/', views.catalog),
        path('productos/stock/', views.stock),
        path('solicitudes-productos/', views.replenish),
        path('solicitudes-productos/<int:pk>/', views.replenishment_detail),
    ])),
]
