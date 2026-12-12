from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import BasePermission, SAFE_METHODS
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenBlacklistView

from warehouse.access import role
from catalogo.models import Producto as Product
from inventario.services import registrar_movimiento
from warehouse.models import Replenishment
from .serializers import CatalogSerializer, LoginSerializer, ProductSerializer, ReplenishmentSerializer


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'token'


class RefreshView(TokenRefreshView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'token'


class ExternalAccount(BasePermission):
    message = 'Esta API requiere una cuenta del sistema Sucursal.'
    def has_permission(self, request, view):
        return request.user.is_authenticated and role(request.user) == 'Sucursal API'


class WarehouseAccount(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and role(request.user) != 'Sucursal API'


class InventoryPermissions(WarehouseAccount):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.method == 'DELETE':
            return request.user.is_superuser
        return request.method in SAFE_METHODS or role(request.user) in ('Operador', 'Administrador')


class ProductsViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.filter(activo=True).order_by('nombre', 'id')
    serializer_class = ProductSerializer
    permission_classes = [InventoryPermissions]

    def get_queryset(self):
        queryset = super().get_queryset()
        if getattr(self, 'action', None) in ('update', 'partial_update', 'destroy'):
            return queryset.select_for_update()
        return queryset

    def perform_create(self, serializer):
        try:
            serializer.save()
        except IntegrityError as error:
            raise ValidationError({'sku': 'El SKU ya existe.'}) from error

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    def perform_update(self, serializer):
        try:
            with transaction.atomic():
                serializer.save()
        except IntegrityError as error:
            raise ValidationError({'sku': 'El SKU ya existe.'}) from error

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        product = self.get_object()
        # Conserva las referencias del historial y las solicitudes B2B.
        if product.stock or product.movimientos.exists() or product.replenishments.exists():
            if product.stock:
                registrar_movimiento(producto_id=product.pk, usuario=request.user, tipo='ajuste',
                                     cantidad=0, motivo='Baja de inventario desde API v0')
                product.stock = 0
            product.activo = False
            product.save(update_fields=['activo', 'stock'])
        else:
            try:
                product.delete()
            except ProtectedError:
                product.activo = False
                product.save(update_fields=['activo'])
        return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
def me(request):
    return Response({'id': request.user.pk, 'username': request.user.get_username(), 'rol': role(request.user)})


@api_view(['GET'])
@permission_classes([ExternalAccount])
def catalog(request):
    products = Product.objects.filter(activo=True, stock__gt=0).order_by('codigo')
    return Response(CatalogSerializer(products, many=True).data)


@api_view(['GET'])
@permission_classes([ExternalAccount])
def stock(request):
    sku = request.query_params.get('sku', '').strip().upper()
    if not sku:
        raise ValidationError({'sku': 'Indica el SKU.'})
    product = get_object_or_404(Product, codigo=sku, activo=True)
    return Response({'sku': product.codigo, 'nombre': product.nombre, 'stock': product.stock})


@api_view(['POST'])
@permission_classes([ExternalAccount])
def replenish(request):
    serializer = ReplenishmentSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    fields = serializer.validated_data
    entry, created = Replenishment.objects.get_or_create(
        client=request.user, reference=fields['reference'],
        defaults={'product': fields['product'], 'quantity': fields['quantity']},
    )
    if entry.product_id != fields['product'].pk or entry.quantity != fields['quantity']:
        raise ValidationError({'referencia': 'La referencia ya está asociada a otra solicitud.'})
    return Response(ReplenishmentSerializer(entry).data, status=201 if created else 200)


@api_view(['GET'])
@permission_classes([ExternalAccount])
def replenishment_detail(request, pk):
    entry = get_object_or_404(Replenishment, pk=pk, client=request.user)
    return Response(ReplenishmentSerializer(entry).data)
