# GA-TL-03 — Contrato OpenAPI de `servicio-postulaciones`

**Estudiante:** Kenny Isaías España Vera (`@kespanav`) · **Asignatura:** Aplicaciones Distribuidas (ISR-701)

Contrato REST del microservicio que atiende el proceso central de la Bolsa de Empleos UTEQ: la
postulación de un graduado a una vacante y la revisión de postulantes por parte de la empresa.

## Archivos

| Archivo | Contenido |
| :--- | :--- |
| `openapi.yaml` | Contrato OpenAPI 3.0.3 (5 endpoints, esquema único `ErrorResponse`, seguridad `bearerAuth`) |
| `redocly.yaml` | Reglas usadas por `@redocly/cli lint` |
| `BolsaEmpleosUTEQ.postman_collection.json` | Colección Postman v2.1 con las mismas solicitudes y ejemplos del contrato |
| `BolsaEmpleosUTEQ.postman_environment.json` | Entorno Postman con las variables `baseUrl` y `token` |
| `evidencias/validacion-swagger-editor.png` | Validación en Swagger Editor con fecha y hora del sistema |

## Endpoints

| Método | Ruta | Rol | RF |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/postulaciones` | GRADUADO, EMPRESA, ADMIN | RF-06, RF-08 |
| `POST` | `/api/v1/postulaciones` | GRADUADO | RF-05 |
| `GET` | `/api/v1/postulaciones/{postulacionId}` | GRADUADO, EMPRESA, ADMIN | RF-06, RF-08 |
| `PATCH` | `/api/v1/postulaciones/{postulacionId}` | EMPRESA | RF-08 |
| `GET` | `/api/v1/postulaciones/{postulacionId}/historial` | GRADUADO, EMPRESA, ADMIN | RF-06 |

## Validar el contrato

Desde esta carpeta (requiere Node.js):

```bash
npx @redocly/cli lint openapi.yaml
```

Resultado esperado: `Woohoo! Your API description is valid.`

También se puede abrir [editor.swagger.io](https://editor.swagger.io), elegir **File → Import file** y cargar
`openapi.yaml`; el editor no debe mostrar errores.

## Probar con Postman

1. En Postman elegir **Import** y cargar los dos archivos `.json` de esta carpeta.
2. Seleccionar el entorno **Bolsa de Empleos UTEQ - Local** (esquina superior derecha).
3. En el entorno, reemplazar `token` por un JWT real obtenido con `POST /api/v1/auth/login`.
4. Cada solicitud trae respuestas guardadas (200/201, 400, 401, 403, 404, 409, 500 y 503 según el caso)
   que se ven en la pestaña **Examples**.

| Variable | Valor |
| :--- | :--- |
| `baseUrl` | `http://localhost:8000/api/v1` (Kong API Gateway) |
| `token` | JWT de ejemplo; se reemplaza por uno real al probar |

> Las respuestas guardadas en Postman son ejemplos documentados del contrato y no resultados de ejecución
> contra un servicio implementado. Con el servicio apagado, Postman muestra un error de conexión.
