import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import OperationalError, connection
from django.db.migrations.executor import MigrationExecutor

from catalogo.models import Categoria, Producto, Proveedor
from inventario.models import DetalleSolicitud, Movimiento, Solicitud, Sucursal
from usuarios.models import Usuario


class Command(BaseCommand):
    help = 'Comprueba la conexión a la base de datos y el estado de las migraciones.'
    requires_system_checks = []

    def add_arguments(self, parser):
        parser.add_argument('--salida', type=Path)
        parser.add_argument('--conexion', action='store_true', help='Comprueba MySQL antes de migrar.')

    def handle(self, *args, **options):
        db = connection.settings_dict
        destino = f"{db['HOST'] or 'localhost'}:{db['PORT'] or '3306'} / {db['NAME']}"
        try:
            connection.ensure_connection()
        except OperationalError as error:
            code = error.args[0] if error.args else 'desconocido'
            detail = {
                2002: 'Inicia la instancia MySQL de ese puerto. Revisa MYSQL_HOST y MYSQL_PORT en .env.',
                2003: 'Inicia la instancia MySQL de ese puerto. Revisa MYSQL_HOST y MYSQL_PORT en .env.',
                1045: 'Revisa MYSQL_USER y MYSQL_PASSWORD en .env.',
                1044: 'Confirma el nombre del esquema y que MYSQL_USER tenga permisos sobre él.',
                1049: 'Crea el esquema en MySQL o corrige MYSQL_DATABASE en .env.',
            }.get(code, 'Revisa la configuración de MySQL en .env y el registro del servidor.')
            raise CommandError(f'MySQL ({code}) en {destino}. {detail}') from error
        if options['conexion']:
            self.stdout.write(self.style.SUCCESS(f'Conexión correcta: {destino}'))
            return

        executor = MigrationExecutor(connection)
        pendientes = executor.migration_plan(executor.loader.graph.leaf_nodes())
        datos = {'motor': connection.vendor, 'base': str(db['NAME']), 'migraciones_pendientes': len(pendientes)}
        with connection.cursor() as cursor:
            cursor.execute('SELECT VERSION()')
            datos['version_mysql'] = cursor.fetchone()[0]
        if not pendientes:
            datos['registros'] = {
                'usuarios': Usuario.objects.count(), 'categorias': Categoria.objects.count(),
                'proveedores': Proveedor.objects.count(), 'productos': Producto.objects.count(),
                'sucursales': Sucursal.objects.count(), 'solicitudes': Solicitud.objects.count(),
                'detalles_solicitud': DetalleSolicitud.objects.count(), 'movimientos': Movimiento.objects.count(),
            }
        resultado = json.dumps(datos, indent=2, ensure_ascii=False)
        if options['salida']:
            options['salida'].parent.mkdir(parents=True, exist_ok=True)
            options['salida'].write_text(resultado, encoding='utf-8')
        self.stdout.write(resultado)
        if pendientes:
            raise CommandError('Ejecuta manage.py migrate o iniciar.bat para aplicar las migraciones.')
