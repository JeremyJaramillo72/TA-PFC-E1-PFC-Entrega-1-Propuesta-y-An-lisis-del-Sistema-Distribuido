"""API REST de servicio-ofertas y arranque del servidor gRPC y del publicador de eventos.

Ejecución desde la raíz, con las variables de .env.example definidas en el entorno:
    python -m uvicorn servicio_ofertas.app:crear_app --factory --app-dir src --port 8003
"""
import logging
import socket
import uuid
from contextlib import asynccontextmanager
from typing import Annotated, Optional

from fastapi import Body, Depends, FastAPI, Query, Request, Response
from fastapi.responses import JSONResponse
from psycopg import OperationalError
from psycopg_pool import PoolClosed, PoolTimeout

from . import base_datos
from .config import Configuracion, cargar_configuracion
from .errores import registrar_manejadores, respuesta_error
from .esquemas import EstadoOferta, Modalidad, OfertaRequest, OrigenOferta, RevisionRequest
from .eventos import Publicador
from .grpc_servidor import crear_servidor
from .seguridad import ClavePublica, Usuario, dependencia_usuario
from .servicio import ServicioOfertas

logger = logging.getLogger("servicio_ofertas")
CABECERA_CORRELACION = "X-Correlation-ID"
CABECERA_REPLICA = "X-Replica-Host"
RUTA = "/api/v1/ofertas"


def _correlation_id(valor) -> str:
    try:
        return str(uuid.UUID(valor))
    except (ValueError, TypeError):
        return str(uuid.uuid4())


def crear_app(config: Configuracion | None = None, *, procesos_fondo: bool = True) -> FastAPI:
    """procesos_fondo=False omite gRPC y RabbitMQ; lo usan las pruebas de la API REST."""
    config = config or cargar_configuracion()
    pool = base_datos.crear_pool(config)
    publicador = Publicador(config, pool)
    servicio = ServicioOfertas(pool, publicador.avisar)
    usuario_actual = dependencia_usuario(config, ClavePublica(config.ruta_clave_publica))
    UsuarioActual = Annotated[Usuario, Depends(usuario_actual)]
    nombre_replica = socket.gethostname()

    @asynccontextmanager
    async def ciclo_de_vida(_app):
        pool.open(wait=True, timeout=15)
        servidor_grpc = None
        try:
            base_datos.preparar(pool)
            if procesos_fondo:
                servidor_grpc, puerto = crear_servidor(servicio, config.grpc_puerto)
                servidor_grpc.start()
                logger.info("OfertaService gRPC escuchando en el puerto %s", puerto)
                publicador.iniciar()
            yield
        finally:
            if servidor_grpc is not None:
                servidor_grpc.stop(grace=3).wait()
            publicador.detener()
            pool.close()

    # El contrato oficial es api/openapi.yaml (sincronizado en docs/api/openapi.yaml).
    app = FastAPI(title="servicio-ofertas", lifespan=ciclo_de_vida, openapi_url=None)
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
        respuesta.headers[CABECERA_REPLICA] = nombre_replica
        return respuesta

    @app.get(RUTA)
    def listar_ofertas(
        usuario: UsuarioActual,
        page: Annotated[int, Query(ge=1)] = 1,
        size: Annotated[int, Query(ge=1, le=100)] = 20,
        texto: Annotated[Optional[str], Query(max_length=100)] = None,
        carrera: Annotated[Optional[str], Query(max_length=100)] = None,
        ubicacion: Annotated[Optional[str], Query(max_length=100)] = None,
        modalidad: Optional[Modalidad] = None,
        origen: Optional[OrigenOferta] = None,
        estado: Optional[EstadoOferta] = None,
    ) -> dict:
        filtros = {"texto": texto, "carrera": carrera, "ubicacion": ubicacion,
                   "modalidad": modalidad, "origen": origen, "estado": estado}
        filtros = {k: v.strip() for k, v in filtros.items() if v and v.strip()}
        return servicio.listar(usuario, filtros, page, size)

    @app.post(RUTA, status_code=201)
    def crear_oferta(usuario: UsuarioActual, datos: OfertaRequest) -> JSONResponse:
        oferta = servicio.crear(usuario, datos.model_dump())
        return JSONResponse(oferta, status_code=201, headers={"Location": f"{RUTA}/{oferta['id']}"})

    @app.get(RUTA + "/{ofertaId}")
    def obtener_oferta(usuario: UsuarioActual, ofertaId: uuid.UUID) -> dict:
        return servicio.obtener(usuario, ofertaId)

    @app.put(RUTA + "/{ofertaId}")
    def actualizar_oferta(usuario: UsuarioActual, ofertaId: uuid.UUID, datos: OfertaRequest) -> dict:
        return servicio.actualizar(usuario, ofertaId, datos.model_dump())

    @app.delete(RUTA + "/{ofertaId}", status_code=204)
    def cerrar_oferta(usuario: UsuarioActual, ofertaId: uuid.UUID, request: Request) -> Response:
        servicio.cerrar(usuario, ofertaId, request.state.correlation_id)
        return Response(status_code=204)

    @app.post(RUTA + "/{ofertaId}/revisiones", status_code=201)
    def revisar_oferta(
        usuario: UsuarioActual,
        ofertaId: uuid.UUID,
        datos: Annotated[RevisionRequest, Body()],
        request: Request,
    ) -> JSONResponse:
        revision = servicio.revisar(
            usuario, ofertaId, datos.decision, datos.motivo, request.state.correlation_id
        )
        return JSONResponse(revision, status_code=201)

    @app.get("/health")
    def health() -> JSONResponse:
        try:
            base_datos.comprobar(pool)
        except (OperationalError, PoolTimeout, PoolClosed):
            return JSONResponse(
                {"status": "DOWN", "servicio": "servicio-ofertas", "baseDatos": "DOWN"},
                status_code=503,
            )
        return JSONResponse(
            {"status": "UP", "servicio": "servicio-ofertas", "baseDatos": "UP"},
            status_code=200,
        )

    return app
