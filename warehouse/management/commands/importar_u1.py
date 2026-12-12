"""Traspasa los datos del prototipo U1 conservando IDs y hashes."""
import json
from datetime import datetime
from pathlib import Path
from uuid import UUID

from usuarios.models import Usuario as User
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, transaction

from catalogo.models import Categoria, Producto as Product
from inventario.models import Movimiento as Movement


class Command(BaseCommand):
    help = "Importa una copia de runtime/bodega.json en una base vacía."

    def add_arguments(self, parser):
        parser.add_argument("archivo", type=Path)

    @transaction.atomic
    def handle(self, archivo, **options):
        if User.objects.exists() or Product.objects.exists() or Movement.objects.exists():
            raise CommandError("La base ya tiene datos. Importa únicamente a una instalación nueva.")
        try:
            data = json.loads(archivo.read_text(encoding="utf-8"))
            for row in data["users"]:
                fields = ("id", "username", "first_name", "last_name", "email", "password", "is_active")
                User.objects.create(**{key: row[key] for key in fields}, rol=row['role'])
            for row in data["products"]:
                categoria = Categoria.objects.get_or_create(nombre=row['category'])[0]
                Product.objects.create(id=row['id'], codigo=row['code'], nombre=row['name'], categoria=categoria,
                    ubicacion=row['location'], stock=row['stock'], stock_minimo=row['minimum'], activo=row['active'])
            for row in data["movements"]:
                Movement.objects.create(id=row['id'], tipo=row['kind'], variacion=row['delta'], anterior=row['before'],
                    posterior=row['after'], motivo=row['reason'], destino=row['destination'],
                    producto_id=row['product'], usuario_id=row['user'], token=UUID(row['token']),
                    fecha=datetime.fromisoformat(row['created_at']))
        except (OSError, ValueError, TypeError, KeyError, DatabaseError) as error:
            raise CommandError("Importación revertida. Comprueba el archivo U1 y la conexión MySQL.") from error
        self.stdout.write(self.style.SUCCESS(
            f"Importados {len(data['users'])} usuarios, {len(data['products'])} productos y {len(data['movements'])} movimientos."
        ))
