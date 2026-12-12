from getpass import getpass

from usuarios.models import Usuario as User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from warehouse.usernames import normalize_username


class Command(BaseCommand):
    help = "Crea el primer administrador si aún no hay uno activo."

    def handle(self, **options):
        if User.objects.filter(is_superuser=True, is_active=True).exists():
            self.stdout.write("Administrador existente. Se conservan los datos de MySQL.")
            return
        try:
            username = normalize_username(input("Nombre de administrador: "))
            if User.objects.filter(username=username).exists():
                raise CommandError("Ese nombre ya existe. Elige otro para el administrador.")
            password = getpass("Contraseña: ")
            if password != getpass("Repite la contraseña: "):
                raise CommandError("Las contraseñas no coinciden.")
            validate_password(password, User(username=username))
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error
        User.objects.create_superuser(username, password=password)
        self.stdout.write(self.style.SUCCESS("Administrador creado."))
