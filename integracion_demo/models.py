from django.db import models


class Demand(models.Model):
    sku = models.CharField(max_length=30)
    stock = models.PositiveIntegerField()
    minimum = models.PositiveIntegerField()
    quantity = models.PositiveIntegerField()


class Notice(models.Model):
    demand = models.ForeignKey(Demand, on_delete=models.PROTECT)
    reference = models.CharField(max_length=80, unique=True)
    quantity = models.PositiveIntegerField()
