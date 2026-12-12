from django.conf import settings
from django.contrib.auth.models import Group
from usuarios.models import Usuario as User
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Crea datos de Sucursal demo a partir de la configuración local.'

    def handle(self, **options):
        if settings.ROOT_URLCONF != 'integracion_demo.urls':
            raise CommandError('Ejecuta con --settings=integracion_demo.settings.')
        if not settings.PARTNER_USERNAME or not settings.PARTNER_PASSWORD:
            raise CommandError('Define PARTNER_USERNAME y PARTNER_PASSWORD en .env.')
        from integracion_demo.models import Demand
        account, created = User.objects.get_or_create(username=settings.PARTNER_USERNAME)
        if created:
            account.set_password(settings.PARTNER_PASSWORD)
            account.save()
        elif not account.check_password(settings.PARTNER_PASSWORD):
            raise CommandError('La cuenta demo existente usa otra contraseña.')
        account.groups.add(Group.objects.get_or_create(name='Bodega API')[0])
        for sku, stock, minimum, quantity in [('MP-GTR-001', 1, 4, 4), ('MP-STR-012', 2, 8, 10)]:
            Demand.objects.get_or_create(sku=sku, defaults={'stock': stock, 'minimum': minimum, 'quantity': quantity})
        self.stdout.write(self.style.SUCCESS('Sucursal demo preparada.'))
