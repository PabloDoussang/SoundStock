from django.shortcuts import get_object_or_404
from django.urls import path
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import BasePermission
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from api.views import LoginView
from .models import Demand, Notice


class BodegaOnly(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.groups.filter(name='Bodega API').exists()


@api_view(['GET'])
@permission_classes([BodegaOnly])
def requests_list(request):
    return Response([{'id': row.pk, 'sku': row.sku, 'cantidad': row.quantity}
                     for row in Demand.objects.order_by('pk')])


@api_view(['GET'])
@permission_classes([BodegaOnly])
def critical(request):
    return Response([{'sku': row.sku, 'stock': row.stock, 'minimo': row.minimum}
                     for row in Demand.objects.order_by('pk') if row.stock <= row.minimum])


class NoticeInput(serializers.Serializer):
    solicitud = serializers.IntegerField(min_value=1)
    sku = serializers.CharField(max_length=30)
    cantidad = serializers.IntegerField(min_value=1, max_value=1_000_000)
    referencia = serializers.RegexField(r'^[A-Za-z0-9_-]+$', max_length=80)


@api_view(['POST'])
@permission_classes([BodegaOnly])
def dispatch(request):
    serializer = NoticeInput(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    demand = get_object_or_404(Demand, pk=data['solicitud'], sku=data['sku'])
    row, created = Notice.objects.get_or_create(reference=data['referencia'],
        defaults={'demand': demand, 'quantity': data['cantidad']})
    if row.demand_id != demand.pk or row.quantity != data['cantidad']:
        raise ValidationError({'referencia': 'El aviso ya está registrado con otros datos.'})
    return Response({'id': row.pk, 'referencia': row.reference, 'estado': 'registrado'},
                    status=201 if created else 200)


urlpatterns = [
    path('api/v1/auth/login/', LoginView.as_view()),
    path('api/v1/solicitudes-reposicion/', requests_list),
    path('api/v1/productos/stock-critico/', critical),
    path('api/v1/avisos-despacho/', dispatch),
]
