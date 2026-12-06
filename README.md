# Bolsa de Empleos para Graduados UTEQ — Sistema Distribuido (PFC)

Proyecto Fin de Curso — Entregas 1 y 2 (`TA-PFC-E1` / `TA-PFC-E2`), asignatura **Aplicaciones Distribuidas (`ISR-701`)**, Universidad Técnica Estatal de Quevedo (UTEQ), SPA 2026-2027.

## Entregables del Taller `GA-TL-03` — Diseño y Documentación del API REST con OpenAPI 3

Conforme a la indicación docente para la modalidad individual en el SGA dentro del repositorio del PFC, cada integrante del equipo **EJPZ** mantiene su entrega completa en su propia carpeta bajo `GA-TL-03/` (respetando internamente `docs/api/` y `docs/`):

| Integrante | Usuario GitHub | Carpeta asignada | Contenido principal |
| :--- | :--- | :--- | :--- |
| Luis Jeremy Jaramillo Acosta | `@JeremyJaramillo72` | [`GA-TL-03/Jaramillo-Jeremy/`](GA-TL-03/Jaramillo-Jeremy/) | `docs/api/openapi.yaml`, colección y entorno Postman, captura Swagger Editor e `informe.pdf` |
| Kenny Isaías España Vera | `@kespanav` | [`GA-TL-03/Espana-Kenny/`](GA-TL-03/Espana-Kenny/) | Entrega individual de `GA-TL-03` (`docs/api/`, evidencia Swagger Editor e informe) |
| Heiner Ariel Zambrano Ronquillo | `@Heiner-ZZZ` | [`GA-TL-03/Zambrano-Heiner/`](GA-TL-03/Zambrano-Heiner/) | Entrega individual de `GA-TL-03` (`docs/api/`, evidencia Swagger Editor e informe) |
| Luis Alberto Paca Pilataza | `@Luis-paca` | [`GA-TL-03/Paca-Luis/`](GA-TL-03/Paca-Luis/) | Entrega individual de `GA-TL-03` (`docs/api/`, evidencia Swagger Editor e informe) |

---

## Descripción del proyecto
Plataforma distribuida basada en microservicios para gestionar la inserción laboral de los graduados de la UTEQ, integrando validación administrativa de vacantes publicadas por empresas colaboradoras, importación periódica de ofertas externas mediante *web scraping* y alertas personalizadas.

## Integrantes y roles
| Integrante | Rol en el proyecto  |
| :--- | :--- |
| Luis Jeremy Jaramillo Acosta | Arquitecto |
| Kenny Isaías España Vera | Líder de Desarrollo |
| Heiner Ariel Zambrano Ronquillo | Responsable de Calidad |
| Luis Alberto Paca Pilataza | Responsable de Documentación |

> **Nota de autoría en GitHub:** la cuenta principal de **Luis Alberto Paca Pilataza** es `@Luis-paca`. El commit `395b1ad` (19/11/2026, Issue `#16`) también corresponde a su autoría y se registró puntualmente bajo su cuenta personal secundaria `@Luispaca2002` debido a una configuración previa en el `.gitconfig` local, corregida posteriormente a `@Luis-paca`.

## Videos de presentación

### Entrega 2 (`TA-PFC-E2`) — Arquitectura de microservicios, API REST y Docker
Video de presentación del equipo **EJPZ** (5–7 min) demostrando la arquitectura de siete microservicios, Kong API Gateway, el contrato OpenAPI 3 y la prueba de concepto con `docker compose up`.

- **Enlace (YouTube):** https://youtu.be/HctNI_bXYZE
- **Fecha de grabación:** 5 de diciembre de 2026.

### Entrega 1 (`TA-PFC-E1`) — Propuesta, análisis distribuido y esqueleto gRPC
Video de presentación del proyecto (5–7 min) correspondiente a la entrega `TA-PFC-E1` de **Aplicaciones Distribuidas (`ISR-701`)**.

- **Enlace (YouTube):** https://youtu.be/5rmrwwglcD4
- **Fecha de grabación:** 21 de noviembre de 2026.

## Levantamiento real de información (Evidencia 1)
Las transcripciones fieles con marcas de tiempo, los enlaces públicos verificados a las grabaciones originales en Google Drive y la matriz de trazabilidad hacia los 10 RF y 6 RNF se encuentran en [`evidencias/levantamiento/`](evidencias/levantamiento/README.md) *(los archivos de audio/video se mantienen alojados externamente en Drive por privacidad y control de acceso)*:

- **Índice y matriz de trazabilidad:** [`evidencias/levantamiento/README.md`](evidencias/levantamiento/README.md)
- **Carpeta pública de entrevistas (grabaciones originales en Drive):** https://drive.google.com/drive/folders/1Tuj7LALrMUyvxrVDbiNIE_z8ARsqIixv?usp=sharing
- **Carpeta pública de verificación de requisitos con PO (Drive):** https://drive.google.com/drive/folders/1f9duhgVlw0f6uexOz3nxi4n83_o8gerG?usp=sharing

## Estructura del repositorio
```text
├── api/
│   └── openapi.yaml        # Contrato REST único publicado por el API Gateway (OpenAPI 3.0.3)
├── proto/                  # Contratos de interfaz Protocol Buffers (.proto)
├── gateway/                # Kong Gateway OSS 3.7 en modo declarativo (rutas, JWT y límites)
├── src/
│   ├── generated/          # Stubs gRPC generados desde proto/bolsa_uteq.proto
│   └── servicio_*/         # Un directorio y un Dockerfile por microservicio
├── docs/
│   ├── adr/                # Registros de decisiones de arquitectura (ADR)
│   ├── diagramas/          # Diagramas editables (.drawio)
│   ├── eventos/            # Esquemas JSON de los eventos publicados en RabbitMQ
│   ├── figuras/            # Exportaciones gráficas para el informe
│   ├── main.tex            # Documento LaTeX principal
│   ├── referencias.bib     # Bibliografía en formato IEEE
│   └── main.pdf            # Informe técnico compilado
├── scripts/                # Utilidades (stubs gRPC, auditoría de contratos y prueba del Gateway)
├── tests/                  # Pruebas unitarias, de contrato e integración
├── evidencias/             # Actas/encuestas, fotografías de diseño y capturas
│   └── levantamiento/      # Transcripciones, enlaces a grabaciones y trazabilidad (Evidencia 1)
├── GA-TL-03/               # Entregas individuales del taller GA-TL-03
├── docker-compose.yml      # Orquestación de la prueba de concepto (E2)
├── .env.example            # Plantilla de variables de entorno (se copia como .env)
├── requirements.txt        # Dependencias de Python
├── BITACORA.md             # Registro cronológico de sesiones del equipo
└── README.md               # Guía general, de ejecución y de compilación
```

## Ejecución del esqueleto gRPC (E1)
El esqueleto está formado por dos procesos que se comunican mediante gRPC según el contrato `proto/bolsa_uteq.proto` (ver `docs/adr/ADR-002-mecanismo-comunicacion.md`):

| Proceso | Archivo | Rol gRPC |
| :--- | :--- | :--- |
| `servicio-perfiles` | `src/servicio_perfiles/servidor_perfiles.py` | Servidor de `PerfilService` en el puerto `50051` |
| `servicio-postulaciones` | `src/servicio_postulaciones/cliente_postulaciones.py` | Cliente que invoca `VerificarElegibilidad` y registra postulaciones |

> **Datos de prueba:** el padrón en memoria usa solo identificadores ficticios (`GRAD-TEST-001`, `GRAD-TEST-002`, `GRAD-TEST-003`). El servidor rechaza con `INVALID_ARGUMENT` cualquier ID vacío o que no siga el formato `GRAD-XXXX-NNN`; nunca se usan números de cédula reales.

### 1. Clonar el repositorio
```bash
git clone https://github.com/JeremyJaramillo72/TA-PFC-E1-PFC-Entrega-1-Propuesta-y-An-lisis-del-Sistema-Distribuido.git
cd TA-PFC-E1-PFC-Entrega-1-Propuesta-y-An-lisis-del-Sistema-Distribuido
```

### 2. Instalar dependencias
Requiere Python 3.10 o superior.
```bash
pip install -r requirements.txt
```

### 3. Compilar `proto/bolsa_uteq.proto` hacia `src/generated/`
Los stubs ya están versionados en `src/generated/`; este paso es obligatorio solo si se modifica el `.proto`.
```bash
python scripts/generar_stubs.py
```
Comando equivalente sin el script:
```bash
python -m grpc_tools.protoc -I proto --python_out=src/generated --grpc_python_out=src/generated proto/bolsa_uteq.proto
```

### 4. Terminal 1: iniciar `servicio-perfiles`
```bash
python src/servicio_perfiles/servidor_perfiles.py
```
Salida esperada: `[servicio-perfiles] Escuchando gRPC en puerto 50051 | Equipo=... | PID=...`. Dejar esta terminal abierta.

### 5. Terminal 2: ejecutar `servicio-postulaciones`
```bash
python src/servicio_postulaciones/cliente_postulaciones.py
```
El cliente ejecuta estos casos y muestra un resumen al final:

| Caso | ID enviado | Resultado esperado |
| :--- | :--- | :--- |
| (a) Postulación válida | `GRAD-TEST-002` → `OF-2026-001` | `ACEPTADA` |
| (b) Reintento duplicado (RNF-05) | `GRAD-TEST-002` → `OF-2026-001` | `DUPLICADA` (no se registra dos veces) |
| (c) ID mal formado | `ID-INVALIDO` | `RECHAZADA` por `INVALID_ARGUMENT` |
| (c) ID vacío | `""` | `RECHAZADA` por `INVALID_ARGUMENT` |
| (d) ID válido no registrado | `GRAD-TEST-999` | `RECHAZADA` (`NO ELEGIBLE`) |

Cada llamada usa un *deadline* de 2 s. Los errores `UNAVAILABLE` (servidor apagado), `DEADLINE_EXCEEDED` (servidor lento) e `INVALID_ARGUMENT` se informan por consola sin detener el script.

Para apuntar a `servicio-perfiles` en otro equipo de la red, definir `PERFILES_ADDR` antes de ejecutar el cliente:
- Bash: `export PERFILES_ADDR=<ip>:50051`
- PowerShell: `$env:PERFILES_ADDR="<ip>:50051"`

### 6. Pruebas de contrato e integración
```bash
python -m unittest discover -s tests -v
```

## Ejecución de la prueba de concepto con Docker Compose (E2)
La prueba de concepto levanta los contenedores de la plataforma en una sola red de Docker. Todo el tráfico
externo entra por **Kong API Gateway** en `http://localhost:8000`, que valida el JWT `RS256` antes de
reenviar la petición al microservicio (ver `docs/adr/ADR-005-estrategia-contenerizacion.md` y
`docs/adr/ADR-006-api-gateway-y-seguridad-jwt.md`).

### Requisitos
| Herramienta | Versión probada | Uso |
| :--- | :--- | :--- |
| Docker Desktop (Windows/macOS) o Docker Engine (Linux) | 29.x con Compose v2 | Construir y ejecutar los contenedores |
| Git | 2.40 o superior | Clonar el repositorio |
| PowerShell 5.1+ o una terminal con `curl` | — | Probar los endpoints a través del Gateway |

- **Recursos mínimos asignados a Docker:** 2 CPU y 3 GB de RAM.
- **Puertos libres en el equipo:** `8000` (Kong), `5672` y `15672` (RabbitMQ). Las bases de datos y los
  microservicios no publican puertos: solo son accesibles dentro de las redes internas de Docker.

### 1. Configurar las variables de entorno
`docker compose` lee las credenciales desde un archivo `.env` en la raíz. Ese archivo está en `.gitignore`
y **nunca se versiona**; se crea copiando la plantilla:

- PowerShell: `Copy-Item .env.example .env`
- Bash: `cp .env.example .env`

Con `APP_ENV=development` los valores `CHANGE_ME_*` de la plantilla sirven para una ejecución local. En
cualquier otro entorno el servicio se niega a arrancar si conserva alguno, por lo que deben reemplazarse por
claves propias. Variables principales:

| Variable | Propósito |
| :--- | :--- |
| `APP_ENV` | `development` habilita las cuentas de demostración y acepta los valores de ejemplo |
| `KONG_HTTP_PORT` | Puerto público del API Gateway (por defecto `8000`) |
| `JWT_ISSUER`, `JWT_AUDIENCE` | Emisor y audiencia que Kong y los servicios exigen en cada token |
| `*_DB_NAME`, `*_DB_USER`, `*_DB_PASSWORD` | Credenciales de la base exclusiva de cada microservicio (ADR-003) |
| `RABBITMQ_DEFAULT_USER`, `RABBITMQ_DEFAULT_PASS` | Credenciales del bróker de eventos `bolsa.eventos` |
| `DEMO_GRAD_EMAIL`, `DEMO_GRAD_INITIAL_SECRET` | Cuenta ficticia de graduado que se crea solo en desarrollo |

> El par de claves RSA para firmar los JWT lo genera `servicio-identidad` al arrancar, dentro de un volumen
> de Docker. Kong y los demás servicios solo montan la clave **pública** en modo lectura.

### 2. Construir y levantar los contenedores
Desde la raíz del repositorio:
```bash
docker compose up -d --build
```
La primera vez descarga las imágenes base y construye los servicios (varios minutos según la conexión).
Se levantan 14 contenedores:

| Capa | Contenedores |
| :--- | :--- |
| Borde | `bolsa-kong-gateway`, `bolsa-redis-gateway` |
| Mensajería | `bolsa-rabbitmq` |
| Microservicios | `bolsa-servicio-identidad`, `bolsa-servicio-perfiles`, `bolsa-servicio-ofertas`, `bolsa-servicio-postulaciones` |
| Datos (PostgreSQL 16) | `bolsa-bd-identidad`, `bolsa-bd-perfiles`, `bolsa-bd-ofertas`, `bolsa-bd-postulaciones`, `bolsa-bd-ingesta`, `bolsa-bd-notificaciones`, `bolsa-bd-reportes` |

Los servicios que aún están en desarrollo (`ingesta`, `notificaciones` y `reportes`) pertenecen al
perfil `completo` y se agregan con `docker compose --profile completo up -d --build`.

### 3. Verificar que todo esté saludable
```bash
docker compose ps
```
Todos los contenedores deben mostrar `Up ... (healthy)`. Kong espera a que `servicio-identidad` publique la
clave pública, así que es el último en quedar listo. Para revisar un servicio en particular:
```bash
docker compose logs -f servicio-ofertas
```

### 4. Probar los endpoints a través del API Gateway
El script [`scripts/probar_gateway.ps1`](scripts/probar_gateway.ps1) muestra `whoami`, `hostname` y la fecha
del equipo antes de cada llamada, para que la salida sirva como evidencia. Lee la cuenta de demostración
desde `.env` y no imprime la contraseña ni el token completo.

**a) Llamada con token JWT válido.** Inicia sesión en `POST /api/v1/auth/login` y usa el `accessToken`
recibido para consultar `GET /api/v1/ofertas`:
```powershell
powershell -ExecutionPolicy Bypass -File scripts\probar_gateway.ps1 -Caso ConToken
```
Resultado esperado: `HTTP 200` con la página de ofertas (`contenido` y `pagina`) y la cabecera
`X-Correlation-ID`.

**b) Llamada sin token.** Consulta el mismo recurso sin la cabecera `Authorization`:
```powershell
powershell -ExecutionPolicy Bypass -File scripts\probar_gateway.ps1 -Caso SinToken
```
Resultado esperado: `HTTP 401` con el cuerpo `ErrorResponse` (`codigo: NO_AUTENTICADO`). La petición la
rechaza Kong y no llega al microservicio.

Las mismas pruebas con `curl` (Bash o Git Bash):
```bash
# Sin token: 401 Unauthorized
curl -i http://localhost:8000/api/v1/ofertas

# Con token: 200 OK
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"correo":"graduado.demo@uteq.edu.ec","contrasena":"<DEMO_GRAD_INITIAL_SECRET de su .env>"}' \
  | python -c "import json,sys; print(json.load(sys.stdin)['accessToken'])")
curl -i http://localhost:8000/api/v1/ofertas -H "Authorization: Bearer $TOKEN"
```

**c) Registro, perfil y postulación.** Todas las rutas pasan por Kong (`http://localhost:8000`) con el
`accessToken` de la cuenta correspondiente; el detalle de cada cuerpo y respuesta está en
[`api/openapi.yaml`](api/openapi.yaml).

| Paso | Endpoint | Rol | Resultado esperado |
| :--- | :--- | :--- | :--- |
| 1 | `POST /api/v1/auth/registro` | Público | `201` con la cuenta creada; `409` si el correo ya existe |
| 2 | `PUT /api/v1/perfiles/me` | `GRADUADO` | `200`; el nombre y la carrera salen del padrón ficticio de graduados |
| 3 | `PUT /api/v1/perfiles/me/cv` (`application/pdf`, máx. 5 MB) | `GRADUADO` | `204`; `413` si supera el tamaño |
| 4 | `POST /api/v1/postulaciones` con `Idempotency-Key` | `GRADUADO` | `201`; repetir la misma clave devuelve `200` con la misma postulación |
| 5 | `GET /api/v1/perfiles/{graduadoId}` | `EMPRESA` | `200` solo si el graduado postuló a una de sus ofertas; `403` en otro caso |
| 6 | `PUT /api/v1/postulaciones/{id}/estado` | `EMPRESA` | `200`; una transición no permitida responde `409` |
| 7 | `DELETE /api/v1/ofertas/{id}` | `EMPRESA` | `204`; la saga de `oferta.cerrada` pasa a `CERRADA` las postulaciones abiertas |

En el paso 4, `servicio-postulaciones` consulta por gRPC a `servicio-perfiles` (`VerificarElegibilidad`) y a
`servicio-ofertas` (`VerificarVacante`) con plazo de 2 s, reintentos y *circuit breaker*; si alguno no
responde, la API devuelve `503` con `Retry-After`. El evento `postulacion.registrada` es el que habilita a la
empresa para ver el perfil y el CV del postulante (paso 5).

### Evidencias de autenticación en el API Gateway
Capturas tomadas con el entorno levantado con `docker compose up -d --build`; en cada una se ven el usuario
(`whoami`), el equipo (`hostname`) y la fecha y hora del sistema.

| Caso | Resultado | Captura |
| :--- | :--- | :--- |
| Llamada con token JWT válido | `200 OK` | [`evidencias/captura_gateway_con_token.png`](evidencias/captura_gateway_con_token.png) |
| Llamada sin token JWT | `401 Unauthorized` | [`evidencias/captura_gateway_sin_token.png`](evidencias/captura_gateway_sin_token.png) |

### 5. Detener el entorno
```bash
docker compose down        # detiene y elimina los contenedores; conserva los datos
docker compose down -v     # además borra los volúmenes (bases de datos y claves RSA)
```

### Solución de problemas
| Síntoma | Causa probable y solución |
| :--- | :--- |
| `Defina ... en .env` al ejecutar `docker compose` | No existe `.env`: copiar `.env.example` como `.env` |
| `bind: address already in use` en el puerto `8000` | Otro programa usa el puerto: cambiar `KONG_HTTP_PORT` en `.env` |
| `dependency failed to start: container bolsa-rabbitmq is unhealthy` | RabbitMQ tardó más que su chequeo de salud (equipos con poca RAM): esperar a que quede `healthy` y repetir `docker compose up -d` |
| Kong queda en `starting` o se reinicia | `servicio-identidad` aún no generó la clave pública: revisar `docker compose logs servicio-identidad` |
| `401` aun enviando un token | El token venció (15 min) o se generó antes de recrear el volumen de claves: volver a iniciar sesión |
| `502` de Kong justo después de reconstruir un servicio | Kong conserva la dirección del contenedor anterior: ejecutar `docker compose restart kong-gateway` |
| `429 LIMITE_EXCEDIDO` en el login | Se superaron 10 intentos por minuto: esperar el tiempo indicado en `Retry-After` |

## Compilación del informe técnico (LaTeX)
- **Compilador y procesador bibliográfico:** `pdflatex` (TeX Live 2023+ o MiKTeX) y `biber` (para `biblatex` con estilo `ieee`).
- **Archivo principal:** `docs/main.tex` (usa `docs/referencias.bib`, las figuras en `docs/figuras/` y las capturas en `evidencias/`).
- **Dependencias de paquetes LaTeX:** `inputenc`, `fontenc`, `babel` (`spanish`, `es-tabla`), `geometry`, `amsmath`, `graphicx`, `booktabs`, `tabularx`, `xurl`, `hyperref`, `biblatex` y `biber`.

Orden exacto de comandos desde la raíz del repositorio:
```bash
cd docs
pdflatex main.tex
biber main
pdflatex main.tex
pdflatex main.tex
```
Al finalizar se genera `docs/main.pdf` con tabla de contenido, referencias cruzadas y bibliografía IEEE resueltas.
