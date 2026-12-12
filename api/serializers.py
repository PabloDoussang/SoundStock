import re
from decimal import Decimal
from uuid import uuid4

from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from catalogo.models import Categoria, Producto as Product, Proveedor
from warehouse.models import Replenishment
from inventario.services import registrar_movimiento


class LoginSerializer(TokenObtainPairSerializer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].max_length = 150
        self.fields['password'].max_length = 1024


class ProductSerializer(serializers.ModelSerializer):
    sku = serializers.CharField(source='codigo', max_length=30)
    nombre = serializers.CharField(max_length=120)
    precio = serializers.DecimalField(max_digits=12, decimal_places=2,
                                      min_value=Decimal(0), coerce_to_string=False)
    stock = serializers.IntegerField(min_value=0, max_value=1_000_000)
    categoria = serializers.SlugRelatedField(slug_field='nombre', queryset=Categoria.objects.all(), required=False)
    proveedor = serializers.PrimaryKeyRelatedField(queryset=Proveedor.objects.filter(activo=True), required=False, allow_null=True)
    ubicacion = serializers.CharField(max_length=60, required=False)
    minimo = serializers.IntegerField(source='stock_minimo', min_value=0, max_value=1_000_000, required=False)

    class Meta:
        model = Product
        fields = ('id', 'sku', 'nombre', 'precio', 'stock', 'categoria', 'ubicacion', 'minimo', 'proveedor')

    def validate_sku(self, value):
        value = value.upper()
        if not re.fullmatch(r'[A-Z0-9-]{3,30}', value):
            raise serializers.ValidationError('Usa de 3 a 30 letras, números o guiones.')
        matches = Product.objects.filter(codigo=value)
        if self.instance is not None:
            matches = matches.exclude(pk=self.instance.pk)
        if matches.exists():
            raise serializers.ValidationError('Ya existe un producto con este SKU.')
        return value

    @transaction.atomic
    def create(self, data):
        stock = data.pop('stock')
        if 'categoria' not in data:
            data['categoria'] = Categoria.objects.get_or_create(nombre='Accesorios')[0]
        data.setdefault('ubicacion', 'Por asignar')
        product = Product.objects.create(**data)
        self.set_stock(product, stock)
        return product

    def update(self, product, data):
        stock = data.pop('stock', product.stock)
        product = super().update(product, data)
        self.set_stock(product, stock)
        return product

    def set_stock(self, product, stock):
        if stock == product.stock:
            return
        registrar_movimiento(producto_id=product.pk, tipo='ajuste', cantidad=stock,
                            motivo='Actualización de inventario desde API v0',
                            usuario=self.context['request'].user, token=uuid4())
        product.stock = stock


class CatalogSerializer(serializers.ModelSerializer):
    sku = serializers.CharField(source='codigo')
    nombre = serializers.CharField()
    precio = serializers.DecimalField(max_digits=12, decimal_places=2, coerce_to_string=False)

    class Meta:
        model = Product
        fields = ('sku', 'nombre', 'precio', 'stock')


class ReplenishmentSerializer(serializers.ModelSerializer):
    sku = serializers.SlugRelatedField(source='product', slug_field='codigo',
                                       queryset=Product.objects.filter(activo=True))
    referencia = serializers.RegexField(r'^[A-Za-z0-9_-]+$', source='reference', max_length=80)
    cantidad = serializers.IntegerField(source='quantity', min_value=1, max_value=1_000_000)
    estado = serializers.ReadOnlyField(default='registrada')

    class Meta:
        model = Replenishment
        fields = ('id', 'sku', 'referencia', 'cantidad', 'estado')
