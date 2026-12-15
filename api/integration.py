"""Cliente de Sucursal. El destino y las credenciales los configura el operador del servidor."""
from hashlib import sha256
from urllib.parse import urlsplit

import requests
from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError
from rest_framework.response import Response

from warehouse.access import role
from catalogo.models import Producto as Product
from inventario.models import Movimiento as Movement
from warehouse.models import DispatchNotice, Replenishment
from .views import WarehouseAccount


class PartnerUnavailable(APIException):
    status_code = 502
    default_detail = 'Sucursal no respondió con el formato acordado.'


class PartnerNotConfigured(APIException):
    status_code = 503
    default_detail = 'Configura la URL y las credenciales de Sucursal en el servidor.'


def _auth_error(status_code):
    error = APIException(
        'La bodega remota rechazó la autenticación.' if status_code == 401
        else 'La bodega remota denegó el permiso para este servicio.'
    )
    error.status_code = status_code
    return error


def partner_request(method, route, payload=None, *, allow_missing=False):
    url = settings.PARTNER_BASE_URL.rstrip('/')
    parsed = urlsplit(url)
    local = settings.DEBUG and parsed.scheme == 'http' and parsed.hostname in ('localhost', '127.0.0.1')
    if (not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment
            or (parsed.scheme != 'https' and not local)
            or not settings.PARTNER_USERNAME or not settings.PARTNER_PASSWORD):
        raise PartnerNotConfigured()
    identity = f"{url}\0{settings.PARTNER_USERNAME}\0{settings.PARTNER_PASSWORD}"
    cache_key = "partner-access:" + sha256(identity.encode()).hexdigest()
    try:
        access = cache.get(cache_key)
        for attempt in range(2):
            if not access:
                login = requests.post(
                    f'{url}/api/v1/auth/login/',
                    json={'username': settings.PARTNER_USERNAME, 'password': settings.PARTNER_PASSWORD},
                    timeout=5, allow_redirects=False,
                )
                if login.status_code in (401, 403):
                    raise _auth_error(login.status_code)
                if login.status_code != 200:
                    raise PartnerUnavailable()
                access = login.json()['access']
                if not isinstance(access, str) or not access:
                    raise PartnerUnavailable()
                cache.set(cache_key, access, timeout=240)
            reply = requests.request(
                method, url + '/api/v1/' + route, json=payload,
                headers={'Authorization': f'Bearer {access}', 'Accept': 'application/json'},
                timeout=5, allow_redirects=False,
            )
            if reply.status_code != 401:
                break
            cache.delete(cache_key)
            if attempt == 1:
                raise _auth_error(401)
            access = None
        if reply.status_code == 403:
            raise _auth_error(403)
        if reply.status_code == 404 and allow_missing:
            body = reply.json()
            if isinstance(body, dict) and isinstance(body.get('detail'), str):
                return None
            raise PartnerUnavailable()
        if reply.status_code in (400, 404):
            raise ValidationError({'detail': 'La bodega remota rechazó los datos. Comprueba el SKU y la solicitud.'})
        if reply.status_code not in (200, 201):
            raise PartnerUnavailable()
        return reply.json()
    except (requests.RequestException, ValueError, KeyError, TypeError) as error:
        raise PartnerUnavailable() from error


class Demand(serializers.Serializer):
    id = serializers.IntegerField(min_value=1)
    sku = serializers.CharField(max_length=30)
    cantidad = serializers.IntegerField(min_value=1, max_value=1_000_000)


class CriticalStock(serializers.Serializer):
    sku = serializers.CharField(max_length=30)
    stock = serializers.IntegerField(min_value=0)
    minimo = serializers.IntegerField(min_value=0, max_value=1_000_000)


class Dispatch(serializers.Serializer):
    solicitud = serializers.IntegerField(min_value=1)
    movimiento = serializers.IntegerField(min_value=1)


def validated_rows(response, serializer):
    parsed = serializer(data=response, many=True)
    if not parsed.is_valid():
        raise PartnerUnavailable()
    stock = dict(Product.objects.filter(activo=True).values_list('codigo', 'stock'))
    return [{**row, 'stock_bodega': stock.get(row['sku'], 0)} for row in parsed.validated_data]


@api_view(['GET'])
@permission_classes([WarehouseAccount])
def replenishments(request):
    external = validated_rows(partner_request('GET', 'solicitudes-reposicion/'), Demand)
    local = Replenishment.objects.select_related('client', 'product').order_by('-id')
    received = [{'id': row.pk, 'sku': row.product.codigo, 'cantidad': row.quantity,
                 'referencia': row.reference, 'sucursal': row.client.username} for row in local]
    return Response({'solicitudes_sucursal': external, 'recibidas_en_bodega': received})


@api_view(['GET'])
@permission_classes([WarehouseAccount])
def critical_stock(request):
    return Response(validated_rows(partner_request('GET', 'productos/stock-critico/'), CriticalStock))


@api_view(['POST'])
@permission_classes([WarehouseAccount])
def dispatch(request):
    if role(request.user) not in ('Operador', 'Administrador'):
        raise PermissionDenied('El aviso requiere rol Operador o Administrador.')
    serializer = Dispatch(data=request.data)
    serializer.is_valid(raise_exception=True)
    demand_id = serializer.validated_data['solicitud']
    movement = get_object_or_404(Movement.objects.select_related('producto'), pk=serializer.validated_data['movimiento'],
                                 tipo='salida')
    reference = f'SOUNDSTOCK-MOV-{movement.pk}'
    existing = DispatchNotice.objects.filter(movement=movement).first()
    if existing:
        if existing.request_id != demand_id:
            raise ValidationError({'movimiento': 'La salida ya está asociada a otra solicitud.'})
        return Response({'id': existing.remote_id, 'referencia': reference, 'estado': 'registrado'})
    payload = {'solicitud': demand_id, 'sku': movement.producto.codigo, 'cantidad': -movement.variacion,
               'referencia': reference}
    result = partner_request('POST', 'avisos-despacho/', payload)
    if (not isinstance(result, dict) or type(result.get('id')) is not int
            or not 0 < result['id'] < 2**63 or result.get('referencia') != reference
            or result.get('estado') != 'registrado'):
        raise PartnerUnavailable()
    with transaction.atomic():
        notice, created = DispatchNotice.objects.get_or_create(movement=movement, defaults={
            'reference': reference, 'request_id': demand_id, 'remote_id': result['id'],
        })
        if notice.request_id != demand_id:
            raise ValidationError({'movimiento': 'La salida ya está asociada a otra solicitud.'})
    return Response({'id': notice.remote_id, 'referencia': reference, 'estado': 'registrado'},
                    status=201 if created else 200)
