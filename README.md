# SoundStock · Evaluación 4

Si extrajiste el ZIP de SoundStock para la integración, abre primero `00-EMPIEZA-AQUI.txt`.

SoundStock v3.1 actualizado para E4 con Django REST Framework, React y MySQL. Conserva las aplicaciones usuarios, catalogo e inventario y sus migraciones. El panel Django conserva el catálogo, proveedores, categorías, sucursales, solicitudes, movimientos, reportes, ubicaciones y usuarios. El inventario React realiza el CRUD evaluado por JWT desde la misma dirección del backend.

| Acceso | Dirección local |
|---|---|
| Inventario React E4 | http://127.0.0.1:8000/app/ |
| Panel Django | http://127.0.0.1:8000/ |
| Bodega externa | http://127.0.0.1:8000/bodega-externa/ |
| Administración Django (habilitar con DJANGO_HABILITAR_ADMIN=1) | http://127.0.0.1:8000/admin/ |
| API interna | http://127.0.0.1:8000/api/v0/products/ |
| API para Sucursal | http://127.0.0.1:8000/api/v1/productos/ |

## Arranque en otro equipo

1. Instala Python 3.12 y MySQL 8.4 LTS o una versión compatible. Esta entrega se verificó con MySQL Community 9.1.0.
2. Desde MySQL, con una cuenta administradora, crea un esquema y un usuario para SoundStock. Sustituye la contraseña de ejemplo y conserva el servidor en ejecución.

   ```sql
   CREATE DATABASE soundstock CHARACTER SET utf8mb4;
   CREATE USER 'soundstock'@'localhost' IDENTIFIED BY 'clave_mysql_elegida_por_ti';
   GRANT ALL PRIVILEGES ON soundstock.* TO 'soundstock'@'localhost';
   ```

3. Copia `.env.example` a `.env` y completa `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_HOST` y `MYSQL_PORT`. En Windows ejecuta `iniciar.bat`. Lee esos valores, valida la conexión, aplica las migraciones y pide crear un administrador si hace falta. Al terminar, Django escucha en el puerto 8000.
4. Abre el inventario React en http://127.0.0.1:8000/app/ e ingresa con esa cuenta. Para la integración con MusicPro, pulsa **Bodega externa**. El panel Django usa la misma cuenta con su propia sesión y puede pedirte ingresar una vez más.
5. Si quieres datos de muestra, tras crear tu cuenta ejecuta `.venv\Scripts\python.exe manage.py seed_bodega` antes de crear productos.

En el equipo original dejé MySQL 9.1.0 escuchando en el puerto 3308, con un directorio local independiente dentro de `runtime/mysql-e4`. El archivo `.env` local ya apunta a esa instancia. Al volver a encender el equipo puedes iniciarla con el ejecutable de Wamp instalado:

```powershell
$mysqlData = (Resolve-Path 'runtime/mysql-e4').Path
& 'C:/wamp64/bin/mysql/mysql9.1.0/bin/mysqld.exe' --no-defaults "--datadir=$mysqlData" --port=3308 --bind-address=127.0.0.1 --mysqlx=0 --console
```

Mantén esa consola abierta y ejecuta `iniciar.bat` en otra. Si reutilizas una instalación, conserva su archivo `.env` y su base MySQL. El ZIP ya trae las migraciones. Si ves el error MySQL 2002 o 2003, revisa que el servidor configurado esté encendido en el puerto de `.env`.

```powershell
& './.venv/Scripts/python.exe' manage.py verificar_bd --conexion
```

### Traspaso de U1

Si tienes una copia de `runtime/bodega.json`, aplica las migraciones y ejecuta en la base vacía:

```powershell
.\.venv\Scripts\python.exe manage.py importar_u1 runtime/bodega.json
```

Ejecuta la importación antes de crear un administrador nuevo o cargar ejemplos. En este equipo se importaron 1 cuenta, 12 productos y 24 movimientos, incluidos IDs, hashes y fechas. Los precios antiguos quedaron en 0 CLP para que el usuario complete el valor real. La aplicación ahora guarda las ediciones en MySQL. El JSON anterior y el respaldo SQLite quedan como archivos privados de recuperación.

### Traspaso de una base SQLite v3.1

Si ya utilizaste v3.1 con SQLite, detén esa instancia y guarda una copia de su base. Tras aplicar las migraciones en un esquema MySQL vacío, ejecuta:

```powershell
.\.venv\Scripts\python.exe manage.py importar_v31 "C:\ruta\db-respaldo.sqlite3"
```

El importador lee la copia y guarda los usuarios (con hashes), categorías, proveedores, productos, sucursales, solicitudes, detalles y movimientos en una sola transacción. Se conservan sus IDs y relaciones. El primer acceso utiliza las cuentas importadas. Solo se puede importar en una base sin datos de la aplicación.

## API interna y JWT

- `POST /api/v0/auth/login/` recibe `username` y `password`; devuelve `access` y `refresh`.
- `GET /api/v0/auth/me/` muestra ID, usuario y rol. `POST /api/v0/auth/refresh/` renueva el acceso y rota el refresh. `POST /api/v0/auth/logout/` registra el refresh en la lista de revocación.
- `GET, POST /api/v0/products/` listan y crean. `GET, PUT, PATCH, DELETE /api/v0/products/{id}/` consultan, editan por completo, editan parcialmente y dan de baja. También se admite `/api/v0/productos/`, el nombre del PDF.
- El encabezado es `Authorization: Bearer <access>`. Consulta lee. Operador crea y modifica. Administrador también puede eliminar. Sucursal API tiene acceso al catálogo y solicitudes de v1.
- `sku` es único y se normaliza a mayúsculas. `precio` se expresa en CLP con hasta dos decimales. `stock` y `minimo` están entre 0 y 1.000.000. Los cambios de stock se registran en el historial con el usuario. DELETE devuelve 204 y retira el producto de la API. Si hay referencias que conservar, se archiva el registro y se deja el saldo en cero mediante un movimiento auditado. Un registro sin stock ni referencias se elimina físicamente.
- React conserva los tokens en memoria. Al recargar se pide ingresar de nuevo. Dentro de la sesión intenta renovar el acceso vencido y solicita reingreso si el refresh ya no es válido. Muestra mensajes para formularios inválidos, permisos, recursos inexistentes y problemas de conexión.

## Integración v1

Para conectar **MusicPro E4**, sigue la [guía de conexión](docs/CONEXION_MUSICPRO_E4.md). Incluye las cuentas técnicas, las tres rutas comunes y la demostración con los dos proyectos en MySQL.

Bodega externa está en [`/bodega-externa/`](http://127.0.0.1:8000/bodega-externa/) y en la navegación del Inventario React para administradores y operadores. Escribe parte del código o del nombre, elige una sugerencia y pulsa **Consultar stock** para comparar las existencias de ambas bodegas. Las sugerencias incluyen tus productos activos. **Cargar catálogo** añade los productos disponibles de la bodega asociada. Tu inventario se administra desde **Inventario React**.

Bodega ofrece a la Sucursal autenticada catálogo disponible, stock por SKU, registro de solicitud de reposición y consulta de sus propias solicitudes. Cada solicitud usa una referencia única por cuenta. Registrar una solicitud no descuenta stock hasta que se registra una salida.

Para consumir la API del compañero, configura `PARTNER_BASE_URL`, `PARTNER_USERNAME` y `PARTNER_PASSWORD` en `.env` y reinicia Django. Django usa el JWT emitido por la otra bodega para consultar el catálogo y el stock y registrar solicitudes. La sección **Servicios de Sucursal** de React usa las siguientes rutas cuando la contraparte implementa ese contrato.

| Método | Ruta del proveedor Sucursal | Uso en React |
|---|---|---|
| GET | `/api/v1/solicitudes-reposicion/` | Cruza solicitudes con stock de Bodega y muestra las recibidas |
| GET | `/api/v1/productos/stock-critico/` | Muestra faltantes de Sucursal junto con existencias de Bodega |
| POST | `/api/v1/avisos-despacho/` | Envía una salida registrada y conserva el ID devuelto por Sucursal |

El contrato y las pruebas de esos servicios están en [Integración de Sucursal](docs/INTEGRACION_E4.md). El intercambio con el proyecto MusicPro se verificó por separado en ambos sentidos. Los resultados están en la [evidencia HTTP](docs/EVIDENCIA_MUSICPRO_E4.json).

## Código y comprobaciones

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test --noinput
```

La suite completa pasó 70 pruebas sobre MySQL. Se verificaron 22 operaciones adicionales por HTTP entre dos servidores. La cuenta MySQL necesita acceso al esquema separado `test_soundstock` para la suite. En el ejemplo anterior, ejecuta `GRANT ALL PRIVILEGES ON test_soundstock.* TO 'soundstock'@'localhost';` con tu cuenta administradora MySQL. El ZIP ya contiene React compilado. Para recompilar el código de `frontend/`, usa Node 22.12 o superior y pnpm 11:

```powershell
pnpm --dir frontend install --frozen-lockfile
pnpm --dir frontend run build
Move-Item -LiteralPath static/react/index.html -Destination templates/react/index.html -Force
```

El backend y React comparten origen al iniciar Django. Abre `http://127.0.0.1:8000/app/` desde el navegador. Vite y Live Server no se necesitan para ejecutar el ZIP.

- [Resumen de cambios E4](docs/CAMBIOS_E4.md)
- [Matriz de rúbrica E4](docs/RUBRICA_E4.md)
- [Excel de endpoints y pruebas, con el intercambio MusicPro](docs/SoundStock-E4-MusicPro.xlsx)
- [Informe de la integración y su relación con la pauta E4](docs/INFORME_INTEGRACION_E4.md)
- [Repositorio SoundStock](https://github.com/PabloDoussang/SoundStock/tree/e4-mysql)
- Documentación técnica de [Django con MySQL](https://docs.djangoproject.com/en/5.2/ref/databases/#mysql-notes), [DRF ViewSets](https://www.django-rest-framework.org/api-guide/viewsets/) y [Simple JWT](https://django-rest-framework-simplejwt.readthedocs.io/en/stable/getting_started.html).

La evaluación actual es E4. Los archivos que se indican arriba describen la versión con MySQL y React.
