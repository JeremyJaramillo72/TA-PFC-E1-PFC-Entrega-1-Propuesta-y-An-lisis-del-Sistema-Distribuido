"""API REST de servicio-postulaciones, publicador de eventos y consumidor de la saga.

Ejecución desde la raíz, con las variables de .env.example definidas en el entorno:
    python -m uvicorn servicio_postulaciones.app:crear_app --factory --app-dir src --port 8004
"""
import logging
import uuid
from contextlib import asynccontextmanager
from typing import Annotated, Optional

from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.responses import JSONResponse

from . import base_datos
from .clientes_grpc import ClientesGrpc
from .config import Configuracion, cargar_configuracion
from .consumidor import Consumidor
from .errores import SolicitudInvalida, registrar_manejadores, respuesta_error
from .esquemas import CambioEstadoRequest, EstadoPostulacion, PostulacionRequest
from .eventos import Publicador
from .seguridad import ClavePublica, Usuario, dependencia_usuario
from .servicio import ServicioPostulaciones

logger = logging.getLogger("servicio_postulaciones")
CABECERA_CORRELACION = "X-Correlation-ID"
RUTA = "/api/v1/postulaciones"


def _correlation_id(valor) -> str:
    try:
        return str(uuid.UUID(valor))
    except (ValueError, TypeError):
        return str(uuid.uuid4())


def clave_idempotencia(valor: Optional[str]) -> uuid.UUID:
    try:
        return uuid.UUID(valor)
    except (ValueError, TypeError, AttributeError):
        mensaje = "El campo es obligatorio." if not valor else "Debe ser un UUID."
        raise SolicitudInvalida([{"campo": "Idempotency-Key", "mensaje": mensaje}]) from None


def crear_app(config: Configuracion | None = None, *, procesos_fondo: bool = True,
              clientes=None) -> FastAPI:
    """procesos_fondo=False omite RabbitMQ; clientes permite inyectar dobles de gRPC en pruebas."""
    config = config or cargar_configuracion()
    pool = base_datos.crear_pool(config)
    publicador = Publicador(config, pool)
    clientes = clientes or ClientesGrpc(config)
    servicio = ServicioPostulaciones(pool, clientes, publicador.avisar)
    consumidor = Consumidor(config, {"oferta.cerrada": servicio.cerrar_por_oferta})
    usuario_actual = dependencia_usuario(config, ClavePublica(config.ruta_clave_publica))
    UsuarioActual = Annotated[Usuario, Depends(usuario_actual)]

    @asynccontextmanager
    async def ciclo_de_vida(_app):
        pool.open(wait=True, timeout=15)
        try:
            base_datos.preparar(pool)
            if procesos_fondo:
                publicador.iniciar()
                consumidor.iniciar()
            yield
        finally:
            consumidor.detener()
            publicador.detener()
            if hasattr(clientes, "cerrar"):
                clientes.cerrar()
            pool.close()

    # El contrato oficial es api/openapi.yaml; no se publica uno generado.
    app = FastAPI(title="servicio-postulaciones", lifespan=ciclo_de_vida, openapi_url=None)
    registrar_manejadores(app)

    @app.middleware("http")
    async def correlacion(request: Request, call_next):
        request.state.correlation_id = _correlation_id(request.headers.get(CABECERA_CORRELACION))
        try:
            respuesta = await call_next(request)
        except Exception:
            logger.exception("Error no controlado correlation_id=%s", request.state.correlation_id)
            respuesta = respuesta_error(request, 500)
        respuesta.headers[CABECERA_CORRELACION] = request.state.correlation_id
        return respuesta

    @app.get(RUTA)
    def listar_postulaciones(
        usuario: UsuarioActual,
        page: Annotated[int, Query(ge=1)] = 1,
        size: Annotated[int, Query(ge=1, le=100)] = 20,
        ofertaId: Optional[uuid.UUID] = None,
        estado: Optional[EstadoPostulacion] = None,
    ) -> dict:
        return servicio.listar(usuario, {"ofertaId": ofertaId, "estado": estado}, page, size)

    @app.post(RUTA)
    def crear_postulacion(
        usuario: UsuarioActual,
        datos: PostulacionRequest,
        request: Request,
        idempotency_key: Annotated[Optional[str], Header(alias="Idempotency-Key")] = None,
    ) -> JSONResponse:
        clave = clave_idempotencia(idempotency_key)
        postulacion, creada = servicio.postular(
            usuario, datos.ofertaId, clave, request.state.correlation_id
        )
        if not creada:
            return JSONResponse(postulacion, status_code=200)
        return JSONResponse(
            postulacion, status_code=201, headers={"Location": f"{RUTA}/{postulacion['id']}"}
        )

    @app.get(RUTA + "/{postulacionId}")
    def obtener_postulacion(usuario: UsuarioActual, postulacionId: uuid.UUID) -> dict:
        return servicio.obtener(usuario, postulacionId)

    @app.put(RUTA + "/{postulacionId}/estado")
    def cambiar_estado(
        usuario: UsuarioActual, postulacionId: uuid.UUID, datos: CambioEstadoRequest, request: Request
    ) -> dict:
        return servicio.cambiar_estado(usuario, postulacionId, datos.estado, request.state.correlation_id)

    @app.get("/health")
    def health() -> dict:
        base_datos.comprobar(pool)
        return {"status": "UP", "servicio": "servicio-postulaciones", "baseDatos": "UP"}

    return app
