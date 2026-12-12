from datetime import datetime, time, timedelta

from django.utils import timezone


def inicio_dia(day):
    return timezone.make_aware(datetime.combine(day, time.min))


def rango(desde, hasta, campo='fecha'):
    return {campo + '__gte': inicio_dia(desde), campo + '__lt': inicio_dia(hasta + timedelta(days=1))}
