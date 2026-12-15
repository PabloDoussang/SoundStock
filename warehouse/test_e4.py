from contextlib import closing
from datetime import timedelta
from pathlib import Path
import sqlite3
import tempfile

from django.apps import apps
from django.core.management import call_command
from unittest.mock import Mock, patch

from usuarios.models import Usuario as User
from django.db import connection
from django.test import override_settings
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from catalogo.models import Producto as Product
from inventario.models import Movimiento as Movement
from warehouse.models import Replenishment


class Evaluation4Tests(APITestCase):
    login = '/api/v0/auth/login/'
    collection = '/api/v0/products/'
    catalog = '/api/v1/productos/'
    password = 'Fixture-Demo-123!'
    sample = {'sku': 'MP-TEST', 'nombre': 'Guitarra de prueba', 'precio': 50000, 'stock': 20}

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser('Admin Prueba', password=cls.password)
        cls.reader = User.objects.create_user('consulta', password=cls.password)
        cls.branch = User.objects.create_user('sucursal', password=cls.password, rol='Sucursal API')
        cls.other = User.objects.create_user('otra-sucursal', password=cls.password, rol='Sucursal API')

    def auth(self, user=None):
        response = self.client.post(self.login, {'username': (user or self.admin).username,
                                                'password': self.password}, format='json')
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + response.data['access'])
        return response.data

    def create(self):
        response = self.client.post(self.collection, self.sample, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        return response.data['id']

    def test_mysql_login_list_me_and_access_required(self):
        self.assertEqual(connection.vendor, 'mysql')
        self.assertEqual(self.client.get(self.collection).status_code, 401)
        self.assertEqual(self.client.post(self.login, {'username': 'Admin Prueba',
                         'password': 'incorrecta'}, format='json').status_code, 401)
        self.auth()
        self.assertEqual(self.client.get(self.collection).json(), [])
        self.assertEqual(self.client.get('/api/v0/auth/me/').json()['rol'], 'Administrador')
        self.assertEqual(self.client.get(self.collection + '999999/').status_code, 404)

    def test_expiration_rotation_and_logout(self):
        tokens = self.auth()
        expired = AccessToken.for_user(self.admin)
        expired.set_exp(lifetime=timedelta(seconds=-5))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {expired}')
        self.assertEqual(self.client.get(self.collection).status_code, 401)
        endpoint = '/api/v0/auth/refresh/'
        rotation = self.client.post(endpoint, {'refresh': tokens['refresh']}, format='json')
        self.assertEqual(rotation.status_code, 200)
        self.assertEqual(self.client.post(endpoint, {'refresh': tokens['refresh']}, format='json').status_code, 401)
        self.assertEqual(self.client.post('/api/v0/auth/logout/',
            {'refresh': rotation.data['refresh']}, format='json').status_code, 200)
        self.assertEqual(self.client.post(endpoint, {'refresh': rotation.data['refresh']}, format='json').status_code, 401)

    def test_crud_persists_with_audit_and_consumer_permissions(self):
        self.auth()
        pk = self.create()
        detail = f'{self.collection}{pk}/'
        self.assertEqual(self.client.get(detail).json()['precio'], 50000)
        put = {**self.sample, 'nombre': 'Guitarra editada', 'stock': 18}
        self.assertEqual(self.client.put(detail, put, format='json').status_code, 200)
        self.assertEqual(self.client.patch(detail, {'stock': 12}, format='json').json()['stock'], 12)
        row = Product.objects.get(pk=pk)
        self.assertEqual((row.nombre, row.stock), ('Guitarra editada', 12))
        self.assertEqual(list(row.movimientos.order_by('pk').values_list('posterior', flat=True)), [20, 18, 12])
        self.auth(self.reader)
        self.assertEqual(self.client.delete(detail).status_code, 403)
        self.assertEqual(self.client.patch(detail, {'stock': 15}, format='json').status_code, 403)
        self.auth()
        self.assertEqual(self.client.delete(detail).status_code, 204)
        self.assertEqual(self.client.get(detail).status_code, 404)
        row.refresh_from_db()
        self.assertFalse(row.activo)
        self.assertEqual(row.stock, 0)
        self.assertEqual(row.movimientos.count(), 4)

    def test_create_validation(self):
        self.auth()
        self.create()
        for patch_data in ({'precio': -1}, {'precio': 1.221}, {'stock': -1}, {'sku': 'mp-test'}):
            with self.subTest(fields=patch_data):
                reply = self.client.post(self.collection, {**self.sample, **patch_data}, format='json')
                self.assertEqual(reply.status_code, 400, reply.data)
        self.assertEqual(Product.objects.count(), 1)
        self.assertEqual(Movement.objects.count(), 1)

    def test_branch_catalog_stock_and_isolated_requests(self):
        self.auth()
        self.create()
        self.assertEqual(self.client.get(self.catalog).status_code, 403)
        self.auth(self.branch)
        self.assertEqual(self.client.get(self.collection).status_code, 403)
        self.assertEqual(self.client.get(self.catalog).json()[0]['sku'], 'MP-TEST')
        self.assertEqual(self.client.get(self.catalog + 'stock/', {'sku': 'MP-TEST'}).json()['stock'], 20)
        endpoint = '/api/v1/solicitudes-productos/'
        body = {'sku': 'MP-TEST', 'cantidad': 2, 'referencia': 'SUC-01'}
        self.assertEqual(self.client.post(endpoint, {**body, 'cantidad': 0}, format='json').status_code, 400)
        reply = self.client.post(endpoint, body, format='json')
        self.assertEqual(reply.status_code, 201, reply.data)
        self.assertEqual(self.client.post(endpoint, body, format='json').status_code, 200)
        own = self.client.get(f'{endpoint}{reply.data["id"]}/')
        self.assertEqual(own.status_code, 200)
        self.assertEqual(own.json()['cantidad'], 2)
        self.assertEqual(Replenishment.objects.count(), 1)
        self.assertEqual(Product.objects.get().stock, 20)
        self.auth(self.other)
        self.assertEqual(self.client.get(f'{endpoint}{reply.data["id"]}/').status_code, 404)

    @override_settings(PARTNER_BASE_URL='https://sucursal.example', PARTNER_USERNAME='client',
                       PARTNER_PASSWORD='fixture')
    @patch('api.integration.requests.request')
    @patch('api.integration.requests.post')
    def test_partner_401_403_and_bad_json(self, login, request):
        self.auth()
        login.return_value = Mock(status_code=200, ok=True)
        login.return_value.json.return_value = {'access': 'upstream-demo-token'}
        endpoint = '/api/v0/integracion/reposiciones/'
        for code in (401, 403):
            request.return_value = Mock(status_code=code)
            self.assertEqual(self.client.get(endpoint).status_code, code)
        self.assertEqual(request.call_args.kwargs['headers']['Authorization'], 'Bearer upstream-demo-token')
        self.assertEqual(login.call_count, 3)  # 401 doble invalida ambos tokens; 403 deja el tercero en caché.
        request.return_value = Mock(status_code=200)
        request.return_value.json.return_value = {'unexpected': []}
        self.assertEqual(self.client.get(endpoint).status_code, 502)
        self.assertEqual(login.call_count, 3)  # La última consulta utilizó el token en caché.

    def test_template_pages_use_mysql_inventory(self):
        self.client.force_login(self.admin)
        for path in ('/', '/app/', '/bodega-externa/', '/productos/', '/reportes/', '/productos/proveedores/', '/solicitudes/', '/sucursales/', '/movimientos/', '/ubicaciones/', '/usuarios/'):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)

    def test_import_v31_preserves_ids_prices_and_credentials(self):
        User.objects.all().delete()
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'db.sqlite3'
            models = [apps.get_model(label) for label in (
                'usuarios.Usuario', 'catalogo.Categoria', 'catalogo.Proveedor', 'catalogo.Producto',
                'inventario.Sucursal', 'inventario.Solicitud', 'inventario.DetalleSolicitud', 'inventario.Movimiento',
            )]
            with closing(sqlite3.connect(source)) as db, db:
                for model in models:
                    names = ', '.join('"' + field.column + '"' for field in model._meta.local_concrete_fields)
                    db.execute(f'CREATE TABLE "{model._meta.db_table}" ({names})')
                db.execute('INSERT INTO usuarios_usuario (id,password,is_superuser,username,first_name,last_name,email,is_staff,is_active,date_joined,rol) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                           (9, self.admin.password, 1, 'Administrador importado', '', '', '', 1, 1, '2026-01-01 10:00:00', 'Administrador'))
                db.execute("INSERT INTO catalogo_categoria (id,nombre,descripcion) VALUES (2,'Audio','')")
                db.execute("INSERT INTO catalogo_producto (id,codigo,nombre,categoria_id,precio,ubicacion,stock,stock_minimo,activo,descripcion) VALUES (5,'IMP-001','Micrófono',2,'1250.50','A1',4,0,1,'')")
            call_command('importar_v31', source)
        restored = Product.objects.get(pk=5)
        self.assertEqual((restored.codigo, str(restored.precio), restored.categoria_id), ('IMP-001','1250.50',2))
        self.assertTrue(User.objects.get(pk=9).check_password(self.password))
