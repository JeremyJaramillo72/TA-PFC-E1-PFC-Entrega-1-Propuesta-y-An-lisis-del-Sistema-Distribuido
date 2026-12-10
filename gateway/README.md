# API Gateway — Kong Gateway OSS 3.7 (Modo Declarativo)

Punto único de entrada HTTP/REST (`:8000`) para la plataforma **Bolsa de Empleos para Graduados UTEQ** (`ADR-006`).

## Tabla de rutas expuestas (`/api/v1`)

| Ruta externa | Servicio destino interno | Métodos | Autenticación JWT | Límite de solicitudes |
| :--- | :--- | :--- | :---: | :--- |
| `/api/v1/auth/login` | `http://servicio-identidad:8001` | `POST` | Pública | `10 req/min` por IP (Redis) |
| `/api/v1/auth/registro`, `/api/v1/auth/refresh`, `/.well-known/jwks.json` | `http://servicio-identidad:8001` | `POST`, `GET` | Pública | `30 req/min` por IP (Redis) |
| `/api/v1/perfiles` (`/me`, `/me/cv`, `/me/favoritos`, `/{graduadoId}`) | `http://servicio-perfiles:8002` | `GET`, `PUT`, `DELETE` | `Bearer JWT RS256` | `100 req/min` por token (Redis) |
| `/api/v1/ofertas` (`/{ofertaId}`, `/{ofertaId}/revisiones`) | `http://upstream-ofertas:8003` → `servicio-ofertas:8003` (turno rotativo) | `GET`, `POST`, `PUT`, `DELETE` | `Bearer JWT RS256` | `100 req/min` por token (Redis) |
| `/api/v1/postulaciones` (`/{postulacionId}`, `/{postulacionId}/estado`) | `http://servicio-postulaciones:8004` | `GET`, `POST`, `PUT` | `Bearer JWT RS256` | `100 req/min` por token (Redis) |
| `/api/v1/reportes` (`/empleabilidad`, `/auditoria`) | `http://servicio-reportes:8005` | `GET` | `Bearer JWT RS256` | `100 req/min` por token (Redis) |

> Los endpoints internos `/health` de los microservicios y los contenedores `servicio-ingesta` y `servicio-notificaciones` no se exponen a través del Gateway.

## Seguridad, trazabilidad y manejo de fallos
- **Verificación JWT `RS256` sin estado:** en arranque, `entrypoint.sh` lee únicamente la clave pública RSA desde `JWT_PUBLIC_KEY_PATH` (volumen de solo lectura compartido por `servicio-identidad`). Ninguna clave privada entra en la imagen ni en Git. El *plugin* `jwt` verifica la firma y el *claim* `exp`; el control fino de roles (`x-roles` y propiedad del recurso) se aplica en cada microservicio.
- **Límites de solicitudes tolerantes a fallos:** los contadores se almacenan en `redis-gateway` (instancia exclusiva del Gateway) con `fault_tolerant: true`; si Redis falla, el tráfico continúa fluyendo y se registra alerta.
- **Trazabilidad (`RNF-06`):** el *plugin* `correlation-id` genera un UUID en `X-Correlation-ID` si el cliente no lo envía y lo devuelve siempre en la respuesta.
- **Errores uniformes ante servicios caídos:** los tiempos límite (`connect_timeout: 2 s`, `read_timeout: 3–5 s`, `retries: 0`) evitan bloqueos y duplicados. El *plugin* `bolsa-error-formatter` traduce los códigos originados en Kong (`401`, `403`, `429`, `502`, `503`, `504`) al esquema exacto `ErrorResponse` definido en `/api/openapi.yaml`, agregando `Retry-After: 30` en `429` y `503`.
- **Balanceo horizontal para `servicio-ofertas` (`GA-SUM-03 / PE-U2`):** `kong.yml` define el grupo `upstream-ofertas` con algoritmo de turno rotativo (`round-robin`) apuntando al nombre interno `servicio-ofertas:8003`, y `gateway/Dockerfile` fija `kong:3.7.1` con prioridad de registros DNS `A` (`KONG_DNS_ORDER="LAST,A,CNAME,SRV"`). Al escalar con `docker compose up -d --scale servicio-ofertas=3`, Kong resuelve las direcciones IP de todas las réplicas y reparte las solicitudes entre ellas. Para pruebas de carga de 500 o más solicitudes (experimento B3), se ajusta temporalmente `RATE_LIMIT_AUTH_PER_MIN` en el `.env` local y se recrea `kong-gateway`.
