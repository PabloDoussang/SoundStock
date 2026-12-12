# Integración de Bodega con Sucursal

## Bodega como proveedor

Autentica la cuenta del grupo «Sucursal API» con `POST /api/v1/auth/login/` y usa `Authorization: Bearer <access>`. Un administrador crea esta cuenta desde Usuarios y roles. Cada contraparte recibe una cuenta propia.

| Método | Ruta | Solicitud | Ejemplo de respuesta |
|---|---|---|---|
| GET | `/api/v1/productos/` | Sin cuerpo | `[{"sku":"MP-STR-012","nombre":"Set de cuerdas calibre 010","precio":0,"stock":64}]` |
| GET | `/api/v1/productos/stock/?sku=MP-STR-012` | SKU obligatorio | `{"sku":"MP-STR-012","nombre":"Set de cuerdas calibre 010","stock":64}` |
| POST | `/api/v1/solicitudes-productos/` | `{"sku":"MP-STR-012","cantidad":10,"referencia":"SUC-01"}` | `{"id":1,"sku":"MP-STR-012","cantidad":10,"referencia":"SUC-01","estado":"registrada"}` |
| GET | `/api/v1/solicitudes-productos/1/` | ID | JSON de la solicitud, disponible para su propietario |

Una solicitud nueva devuelve 201. Repetir exactamente su referencia y datos devuelve 200; cambiar el contenido de una referencia usada devuelve 400. Los GET responden 200; un elemento inexistente o de otro cliente devuelve 404. Un acceso inválido devuelve 401, y un rol fuera de Sucursal API recibe 403.

## Bodega como cliente

Si tu contraparte también es una bodega con el contrato anterior, usa **Bodega externa** en `/bodega-externa/`. Configura la URL y cuenta del compañero en `.env` y reinicia Django. Carga el catálogo, compara el stock por SKU y envía una solicitud con referencia única. La bodega receptora muestra esa referencia en **Últimas solicitudes recibidas**. Para una prueba local en un solo equipo, usa puertos Django diferentes y esquemas MySQL separados. Repite en ambos sentidos.

Para una contraparte de tipo Sucursal, usa la sección **Integraciones** de React.

El proyecto de Sucursal debe emitir `{"access":"..."}` mediante `POST /api/v1/auth/login/` con `username` y `password`. El cliente Django llama con JWT a las siguientes rutas:

| Método | Ruta del compañero | JSON acordado |
|---|---|---|
| GET | `/api/v1/solicitudes-reposicion/` | Respuesta `[{"id":2,"sku":"MP-STR-012","cantidad":10}]` |
| GET | `/api/v1/productos/stock-critico/` | Respuesta `[{"sku":"MP-STR-012","stock":2,"minimo":8}]` |
| POST | `/api/v1/avisos-despacho/` | Envío `{"solicitud":2,"sku":"MP-STR-012","cantidad":10,"referencia":"SOUNDSTOCK-MOV-24"}`. Respuesta `{"id":1,"referencia":"SOUNDSTOCK-MOV-24","estado":"registrado"}` |

En el POST la sucursal debe tratar la referencia como clave idempotente y devolver el mismo ID ante reintento con el mismo contenido. Bodega registra en MySQL el ID devuelto y el movimiento local asociado. Los 401/403 del proveedor se presentan en React como problema de autenticación o permiso en Sucursal. Errores de formato y conexión devuelven 502 y la ausencia de configuración devuelve 503. React llama a su backend, que guarda las credenciales en `.env`.

## Ejecutar Sucursal de demostración

1. Crea el esquema `soundstock_sucursal_demo` con `utf8mb4` y concede al usuario MySQL del proyecto acceso a ese esquema.
2. Agrega a `.env` una `DEMO_JWT_KEY` aleatoria de al menos 32 caracteres, `PARTNER_BASE_URL=http://127.0.0.1:8001`, un `PARTNER_USERNAME` para Bodega y una `PARTNER_PASSWORD` elegida para esa cuenta de demostración.
3. Ejecuta `.venv\Scripts\python.exe manage.py migrate --settings=integracion_demo.settings` y luego `.venv\Scripts\python.exe manage.py preparar_sucursal_demo --settings=integracion_demo.settings`.
4. Ejecuta `.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001 --settings=integracion_demo.settings --noreload` en otra consola.
5. Ingresa en React con tu administrador y abre Integraciones. Consulta reposiciones y stock crítico. Para avisar un despacho, usa un movimiento registrado de tipo salida cuyo SKU coincide con la solicitud elegida. La demo trae solicitudes de `MP-GTR-001` y `MP-STR-012`.
6. Para evidenciar el sentido contrario, crea en Bodega una cuenta Sucursal API, obtén su JWT en v1, consulta catálogo y stock, registra una solicitud y verifica que aparezca en las solicitudes recibidas en React.

La demostración local verificó HTTP real entre los puertos 8000 y 8001. Los acuerdos y la demostración conjunta con el proyecto del compañero se completan al contar con su sistema.
