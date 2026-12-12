from contextlib import closing
import sqlite3

from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, transaction
from pathlib import Path
from datetime import datetime, timezone


def value(field, raw):
    converted = field.to_python(raw)
    if isinstance(converted, datetime) and converted.tzinfo is None:
        return converted.replace(tzinfo=timezone.utc)
    return converted


class Command(BaseCommand):
    help = 'Importa a MySQL una copia SQLite de SoundStock v3.1 actualizada hasta E3.'

    def add_arguments(self, parser):
        parser.add_argument('archivo', type=Path)

    @transaction.atomic
    def handle(self, archivo, **options):
        models = [apps.get_model(label) for label in (
            'usuarios.Usuario', 'catalogo.Categoria', 'catalogo.Proveedor', 'catalogo.Producto',
            'inventario.Sucursal', 'inventario.Solicitud', 'inventario.DetalleSolicitud', 'inventario.Movimiento',
        )]
        if any(model.objects.exists() for model in models):
            raise CommandError('El destino debe estar vacío. Usa un esquema nuevo.')
        counts = []
        try:
            with closing(sqlite3.connect(archivo.resolve().as_uri() + '?mode=ro', uri=True)) as origin:
                origin.row_factory = sqlite3.Row
                for model in models:
                    fields = model._meta.local_concrete_fields
                    table = model._meta.db_table
                    columns = ', '.join('"' + field.column + '"' for field in fields)
                    rows = list(origin.execute(f'SELECT {columns} FROM "{table}"'))
                    objects = [
                        model(**{field.attname: value(field, row[field.column]) for field in fields})
                        for row in rows
                    ]
                    model.objects.bulk_create(objects, batch_size=500)
                    counts.append(f'{model.__name__}: {len(rows)}')
        except (OSError, ValueError, sqlite3.Error, DatabaseError) as error:
            raise CommandError('Importación revertida. Usa una copia de SQLite v3.1 con sus migraciones E3.') from error
        self.stdout.write(self.style.SUCCESS('Importación a MySQL completada. ' + ', '.join(counts)))
