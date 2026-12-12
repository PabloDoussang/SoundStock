# Cambios de SoundStock para la Evaluación 4

| Área | Cambio |
|---|---|
| Versión base | SoundStock v3.1 de GitHub, con apps usuarios, catalogo e inventario. Se conservaron proveedores, sucursales, solicitudes y los reportes de E3 |
| Persistencia | Django ORM sobre MySQL con `mysqlclient`, `utf8mb4`, migraciones y secreto por entorno |
| Datos anteriores | Importadores para una copia SQLite v3.1 y para el JSON U1. Traspaso local de 1 cuenta, 12 productos y 24 movimientos. Precios en 0 CLP hasta ingresar valores reales |
| Inventario | Precio CLP y validaciones de SKU, ubicación, mínimos y stock. Cambios de saldo auditados dentro de una transacción |
| Panel Django | Ingreso, permisos, inventario, movimientos, gráficas, reportes, exportación y usuarios conectados a la base |
| API v0 | Autenticación y renovación JWT, sesión, CRUD de productos, respuestas JSON y códigos HTTP documentados |
| React | Pantallas de ingreso, inventario, edición, baja, búsqueda e integración. Manejo de errores y expiración |
| API v1 proveedora | Catálogo, stock, solicitud de reposición idempotente y consulta de solicitudes propias |
| API v1 cliente | Dos consultas y un aviso de despacho desde Django; comparación de existencias y registro del ID de recepción en MySQL |
| Pruebas | 70 pruebas automatizadas sobre MySQL y 22 comprobaciones HTTP contra dos servicios con bases separadas |
| Entrega | Iniciador, configuración de ejemplo, README, Excel de APIs, matriz E4, código fuente y React compilado |

Se verificó en Chrome que la actividad Evaluación 4 del AAI contiene el PDF y los dos Excel suministrados. El cierre que muestra la plataforma es el lunes 14 de diciembre de 2026 a las 13:50.

La IA se utilizó para contrastar los archivos, implementar el traspaso a MySQL, preparar las rutas, serializers, permisos, interfaz y pruebas, y documentar decisiones. El estudiante puede defender el flujo siguiendo el README, la evidencia HTTP y el contrato de integración.

El flujo técnico bidireccional se probó mediante una Sucursal de demostración. La validación contra su proyecto y la defensa individual necesitan su URL, contrato, cuenta de integración y participación.

Los resultados están en [evidencia HTTP](EVIDENCIA_HTTP_E4.json) y [Excel de APIs](SoundStock-E4-API.xlsx).

En Chrome se abrió la versión React final, se comprobó el ingreso con la cuenta migrada y se consultó el detalle de un producto. La sección Integraciones mostró solicitudes de Sucursal demo con el saldo de Bodega y la solicitud recibida por Bodega.
