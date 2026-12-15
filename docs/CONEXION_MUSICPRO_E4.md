# Integración E4 entre SoundStock y MusicPro

Cada persona abre su propio ZIP en VS Code. Cada Django usa su configuración, sus usuarios y su base MySQL. Solo se comunican por API. Para una prueba en el mismo computador, SoundStock usa `127.0.0.1:8000` y MusicPro usa `127.0.0.1:8002`.

## 1. Arranca cada proyecto y crea una cuenta técnica

**SoundStock.** Con MySQL encendido, configura `.env` según el README. Ejecuta `iniciar.bat` si estás instalando desde cero. Entra al [panel Django de SoundStock](http://127.0.0.1:8000/) como administrador. En **Usuarios**, crea `musicpro_api` con rol **Sucursal API** y estado activo. Dale la contraseña de esa cuenta a tu compañero para su archivo `.env`.

**MusicPro.** Usa su propia base MySQL. Si es nueva, un administrador de MySQL puede crearla así, con una contraseña elegida por él:

```sql
CREATE DATABASE IF NOT EXISTS musicpro_e4 CHARACTER SET utf8mb4;
CREATE USER 'musicpro_e4'@'localhost' IDENTIFIED BY 'CAMBIA_ESTA_CLAVE';
GRANT ALL PRIVILEGES ON musicpro_e4.* TO 'musicpro_e4'@'localhost';
```

En la carpeta que contiene el `manage.py` de MusicPro, ejecuta lo siguiente en PowerShell. Antes de migrar, completa en `.env` los campos `MUSICPRO_DB_*` con el nombre, las credenciales y el puerto de MusicPro. Conserva tu `.env` si ya existe.

```powershell
if (-not (Test-Path '.env')) { Copy-Item '.env.example' '.env' }
if (-not (Test-Path '.venv/Scripts/python.exe')) { py -3.12 -m venv .venv }
& '.venv/Scripts/python.exe' -m pip install -r requirements-integracion.txt
& '.venv/Scripts/python.exe' manage.py migrate
& '.venv/Scripts/python.exe' manage.py createsuperuser
& '.venv/Scripts/python.exe' manage.py preparar_soundstock soundstock_api
```

Omite `createsuperuser` si ya tienes uno. `preparar_soundstock` crea la cuenta técnica con permiso para consultar productos y recibir solicitudes. También deja activa la relación con el código de sucursal `SOUNDSTOCK` si es nueva. El dueño de MusicPro le da a Pablo la contraseña de `soundstock_api`.

## 2. Completa tres variables por proyecto

En **SoundStock/.env** guarda la cuenta creada en **MusicPro**:

```dotenv
PARTNER_BASE_URL=http://127.0.0.1:8002
PARTNER_USERNAME=soundstock_api
PARTNER_PASSWORD="CLAVE_CREADA_EN_MUSICPRO"
```

En **MusicPro/.env** guarda la cuenta creada en **SoundStock**:

```dotenv
API_COMPANERO_URL=http://127.0.0.1:8000
API_COMPANERO_USUARIO=musicpro_api
API_COMPANERO_PASSWORD="CLAVE_CREADA_EN_SOUNDSTOCK"
```

En dos computadores, cada URL debe apuntar al servidor Django del otro equipo mediante una dirección HTTPS accesible desde ambos. `127.0.0.1` apunta siempre al propio computador. Si en el laboratorio solo tienen acceso local, usen la configuración del mismo PC para la demostración. Usen credenciales de integración distintas de las cuentas de administrador y mantengan sus archivos `.env` privados.

## 3. Inicia y prueba

Si SoundStock estaba abierto mientras cambiaste `.env`, reinícialo. Ejecuta un comando en la carpeta de cada proyecto, en dos terminales distintas.

```powershell
# Terminal de SoundStock
& '.venv/Scripts/python.exe' manage.py runserver 127.0.0.1:8000
```

```powershell
# Terminal de MusicPro
& '.venv/Scripts/python.exe' manage.py runserver 127.0.0.1:8002
```

1. Abre [Bodega externa de SoundStock](http://127.0.0.1:8000/bodega-externa/) e ingresa con tu cuenta de la página. Pulsa **Cargar catálogo**, elige un SKU que aparezca y pulsa **Consultar stock**. Para ver dos filas con existencias, crea el mismo SKU en ambas bodegas usando sus pantallas habituales.
2. Envía una solicitud desde SoundStock con una referencia como `A-B-001`. En [Solicitudes de MusicPro](http://127.0.0.1:8002/solicitudes/) abre el ID recibido y busca la referencia en **Observaciones**.
3. Abre [Bodega externa de MusicPro](http://127.0.0.1:8002/bodega-externa/) y repite el catálogo, la consulta y el envío con `B-A-001`. En SoundStock busca la referencia en **Últimas solicitudes recibidas**.
4. Repite un envío con los mismos datos para mostrar que se conserva el ID. Si la referencia ya existe con otra cantidad o SKU, la API devuelve 400. La solicitud queda pendiente de gestión y el stock se conserva.

| Código | Qué revisar |
|---|---|
| 401 | Usuario y clave de integración en el `.env` del cliente |
| 403 | Permisos de esa cuenta en el Django proveedor |
| 404 | SKU inexistente o ruta incorrecta |
| 400 | SKU, cantidad o referencia inválidos |
| 502 | Servidor remoto apagado, URL incorrecta o respuesta inesperada |
| 503 | Faltan variables de la conexión en `.env` |

Cada archivo ZIP incluye [el informe de integración](INFORME_INTEGRACION_E4.md), la planilla de endpoints y [la evidencia HTTP](EVIDENCIA_MUSICPRO_E4.json).
