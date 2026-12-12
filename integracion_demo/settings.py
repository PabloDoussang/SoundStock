"""Configuración del servidor Sucursal de demostración, con su propia base MySQL."""
import os

from config.settings import *

ROOT_URLCONF = 'integracion_demo.urls'
INSTALLED_APPS = [*INSTALLED_APPS, 'integracion_demo']
DATABASES = {'default': {**DATABASES['default'],
    'NAME': os.getenv('DEMO_MYSQL_DATABASE', 'soundstock_sucursal_demo')}}
SECRET_KEY = os.getenv('DEMO_JWT_KEY')
if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise RuntimeError('Configura DEMO_JWT_KEY con una clave independiente de al menos 32 caracteres.')
SIMPLE_JWT = {**SIMPLE_JWT, 'ISSUER': 'soundstock-sucursal-demo'}
