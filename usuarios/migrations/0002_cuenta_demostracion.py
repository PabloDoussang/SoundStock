from django.db import migrations


class Migration(migrations.Migration):
    # Conserva la secuencia anterior sin instalar una cuenta preconfigurada.
    dependencies = [('usuarios', '0001_initial')]
    operations = []
