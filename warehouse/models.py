from django.conf import settings
from django.db import models
from django.db.models import Q
from catalogo.models import Producto
from inventario.models import Movimiento

class Replenishment(models.Model):
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    product = models.ForeignKey(Producto, on_delete=models.PROTECT, related_name='replenishments')
    reference = models.CharField(max_length=80)
    quantity = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['client', 'reference'], name='unique_replenishment_reference'),
            models.CheckConstraint(condition=Q(quantity__gte=1, quantity__lte=1_000_000),
                                   name='replenishment_quantity_valid'),
        ]


class DispatchNotice(models.Model):
    reference = models.CharField(max_length=80, unique=True)
    request_id = models.PositiveIntegerField()
    movement = models.OneToOneField(Movimiento, on_delete=models.PROTECT)
    remote_id = models.PositiveBigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
