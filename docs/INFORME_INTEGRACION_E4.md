# Informe de integración E4 · SoundStock y MusicPro

## Material y alcance

En la Unidad 3 de Programación Back End del AAI se verificaron la guía para consumir API REST desde Django con `requests`, el ejemplo cliente/proveedor y los tres archivos de Evaluación 4. El PDF de la E4, págs. 14–16 y 23–24, define la integración de dos sistemas independientes con un mínimo de tres servicios publicados y tres consumidos por proyecto. El Excel de documentación separa el CRUD interno `/api/v0/` del contrato externo `/api/v1/`. [Unidad 3 en INACAP](https://aai.inacap.cl/course/section.php?id=218076) · [Evaluación 4 en INACAP](https://aai.inacap.cl/mod/assign/view.php?id=2516189)

Las vistas Django actúan como cliente HTTP con `requests`, envían GET y POST y leen JSON. La guía complementaria de seguridad enseña el control de permisos mediante un ejemplo de token de DRF. En la entrega E4 se usa JWT Bearer porque es el mecanismo que exige el enunciado. [Guía de consumo REST](https://cafeycodigo.org/course/django/consumiendo-api-rest/) · [Guía de seguridad](https://cafeycodigo.org/course/django/api-seguridad-token/)

La adaptación abarca la conexión entre las dos bodegas. La autenticación reutiliza un token durante un período corto y las solicitudes se identifican con una referencia para evitar duplicados. Son decisiones de implementación para esta conexión. Los datos de MySQL y los proyectos se administran por separado. Cada estudiante demuestra su código.

## Contrato acordado

Cada proyecto expone las mismas rutas desde su propio servidor. El Django cliente usa el JWT emitido por el Django proveedor.

| Método | Ruta de la contraparte | Qué hace en Bodega externa |
|---|---|---|
| GET | `/api/v1/productos/` | Muestra el catálogo remoto y permite elegir el SKU |
| GET | `/api/v1/productos/stock/?sku=MP-E4-001` | Muestra el nombre y las existencias de las dos bodegas |
| POST | `/api/v1/solicitudes-productos/` | Envía el SKU, la cantidad y la referencia. El proveedor los valida, guarda la solicitud con ORM y devuelve el ID |

El cliente obtiene el JWT en `POST /api/v1/auth/login/`. El encabezado de los tres servicios es `Authorization: Bearer <access>`. El inicio de sesión queda fuera del conteo. Los nombres de rutas siguen los ejemplos de catálogo, stock y solicitud del PDF. El escenario elegido conecta dos bodegas, para lo que el mismo PDF también propone inventario y transferencias como ejemplos.

## Comprobación contra la rúbrica

| Indicadores | Evidencia |
|---|---|
| 2, 6 y 7 | Rutas externas v1 con JWT, permisos por cuenta y manejo de 401/403 en ambos clientes |
| 9, 10 y 11 | Dos consultas desde MySQL. POST validado y persistido. Resultados observados 200, 201, 400, 401, 403 y 404 |
| 15 a 18 | Tres servicios publicados y tres consumidos por cada Django. Se probaron catálogo, comparación por SKU y envío desde la aplicación en ambos sentidos |
| 19 | Excel con proveedor, cliente, versión, método, ruta, propósito, autenticación y ejemplos JSON. Se acompaña de la evidencia y el registro de IA. La publicación de esta revisión corresponde a la entrega individual |
| 20 | Cada estudiante debe ejecutar y explicar su proyecto en la defensa |

La [evidencia HTTP](EVIDENCIA_MUSICPRO_E4.json) registra los resultados de la prueba con dos esquemas MySQL y datos ficticios. El equipo debe acordar sus cuentas, SKU y referencia para la demostración.

## Registro de uso de IA

Se usó IA para contrastar el PDF con la pauta, identificar las diferencias entre las API, implementar el contrato común y probar ambos sentidos. Se reutilizaron las vistas, los permisos y la persistencia de cada proyecto. Para explicar el flujo, abre **Bodega externa**, identifica la acción GET o POST, muestra el token Bearer y ubica el registro en el sistema receptor.
