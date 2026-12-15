# Revisión de la pauta E4

Se usaron las 20 filas numeradas de la escala, aunque su encabezado general dice «10». Cada indicador tiene tres niveles y la calificación corresponde al docente.

| Nº | Evidencia de la entrega |
|---|---|
| 1 | DRF registrado en settings y requirements |
| 2 | Rutas v0 internas y v1 para Sucursal en `api/urls.py` |
| 3 | Serializers, vistas y modelos ORM probados contra MySQL |
| 4 | React obtiene access y refresh con el usuario de Django |
| 5 | React envía JWT Bearer y aplica roles; la API verifica permisos |
| 6 | Grupo Sucursal API y solicitudes limitadas a su propietario |
| 7 | Ambos clientes envían JWT Bearer y distinguen 401 y 403. Se verificaron los permisos de ambas API |
| 8 | CRUD completo en JSON, con PUT y PATCH verificados |
| 9 | Catálogo y stock v1 consultan la base |
| 10 | Solicitud POST v1 validada, persistida y devuelta con ID |
| 11 | Se probaron 200, 201, 204, 400, 401, 403 y 404 |
| 12 | React lista y consulta inventario real |
| 13 | React crea, modifica y da de baja mediante v0. Persistencia comprobada vía ORM/API |
| 14 | Estados de guardado, errores de campo, permisos y renovación de sesión en interfaz |
| 15 | Cuatro servicios v1 disponibles para la contraparte |
| 16 | GET desde MySQL y POST con efecto real de negocio |
| 17 | Tres servicios consumidos por HTTP con JWT desde SoundStock hacia la copia adaptada del proyecto MusicPro adjunto y viceversa |
| 18 | Catálogo, stock y solicitudes probados en las dos aplicaciones conectadas a esquemas MySQL separados; cada referencia quedó registrada una vez |
| 19 | Backend, frontend, Excel, evidencia HTTP y registro de IA incluidos para la entrega individual en la rama [e4-mysql](https://github.com/PabloDoussang/SoundStock/tree/e4-mysql) |
| 20 | Guía y entorno de demostración preparados. La defensa la realiza el estudiante |

[Guía de conexión entre SoundStock y MusicPro](CONEXION_MUSICPRO_E4.md) · [Evidencia de la prueba con los dos proyectos](EVIDENCIA_MUSICPRO_E4.json) · [Planilla de endpoints y pruebas](SoundStock-E4-MusicPro.xlsx)

El documento de endpoints registra los resultados observados con respuestas de ejemplo. El plazo del AAI verificado en Chrome es el 14 de diciembre de 2026 a las 13:50.
