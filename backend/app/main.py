"""FastAPI application and local provider lifecycle."""
import json
import logging
from contextlib import asynccontextmanager
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from .api import commands, reads
from .config import Settings
from .dependencies import ActorDep, Services, ServicesDep
from .errors import Problem, unavailable
from .models.contracts import Health
from .public_limits import PublicRequestGuard, RequestLimits
from .ws import voice

log = logging.getLogger("uvicorn.error.bhashakarya")


def create_app(settings=None, services=None):
    if settings is None:
        settings = Settings.from_env()
    log.setLevel(settings.log_level)

    @asynccontextmanager
    async def lifespan(application):
        runtime = services or Services.open(settings)
        application.state.services = runtime
        try:
            yield
        finally:
            runtime.close()

    api_docs = {} if not settings.public_gateway else {"docs_url": None, "redoc_url": None, "openapi_url": None}
    app = FastAPI(title=settings.name,version="0.5.0",lifespan=lifespan,**api_docs)
    app.state.settings = settings
    if settings.public_gateway:
        app.state.public_limits = RequestLimits()
        app.add_middleware(PublicRequestGuard, limits=app.state.public_limits)
    app.add_middleware(CORSMiddleware,allow_origins=list(settings.origins),allow_methods=["GET","POST","PATCH","OPTIONS"],
                       allow_headers=["Authorization","Content-Type","Idempotency-Key"],
                       expose_headers=["X-Request-ID", "Retry-After"] if settings.public_gateway else ["X-Request-ID"])

    def respond(request, problem):
        request_id = getattr(request.state,"request_id",uuid4().hex)
        headers = {"X-Request-ID":request_id}
        if problem.status == 401:
            headers["WWW-Authenticate"] = "Bearer"
        if problem.status == 429 and settings.public_gateway:
            headers["Retry-After"] = "60"
        return JSONResponse(problem.envelope(request_id),status_code=problem.status,headers=headers)

    @app.middleware("http")
    async def correlations(request: Request, call_next):
        request.state.request_id = uuid4().hex
        started = perf_counter()
        try:
            response = await call_next(request)
        except Exception as error:
            log.error(json.dumps({"event":"unhandled_error","type":type(error).__name__,
                                  "request_id":request.state.request_id}))
            response = respond(request,Problem(500,"INTERNAL_ERROR","The request could not be processed."))
        response.headers["X-Request-ID"] = request.state.request_id
        route = request.scope.get("route")
        log.info(json.dumps({
            "event":"request","request_id":request.state.request_id,"method":request.method,
            "route":getattr(route,"path",None),"status":response.status_code,
            "duration_ms":round((perf_counter()-started)*1000,2),
        }))
        return response

    @app.exception_handler(Problem)
    async def problem_handler(request, error):
        return respond(request,error)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request, error):
        fields = [{"field":".".join(map(str,item["loc"])),"issue":item["type"]} for item in error.errors()]
        return respond(request,Problem(422,"VALIDATION_FAILED","The request fields are invalid.",fields))

    @app.exception_handler(HTTPException)
    async def http_handler(request, error):
        status = error.status_code
        codes = {404:("NOT_FOUND","The requested route was not found."),
                 405:("METHOD_NOT_ALLOWED","That method is unavailable on this route.")}
        code,message = codes.get(status,("INVALID_REQUEST","The request could not be processed."))
        response = respond(request,Problem(status,code,message))
        if error.headers:
            response.headers.update(error.headers)
        return response

    @app.get("/health",response_model=Health)
    @app.get("/health/live",response_model=Health)
    def live():
        return {"status":"ok"}

    def ready(runtime: ServicesDep):
        runtime.store.ping()
        runtime.identity.ping()
        if not runtime.settings.knowledge_path.is_dir():
            raise unavailable()
        return {"status":"ready"}

    def protected_ready(runtime: ServicesDep, actor: ActorDep):
        return ready(runtime)

    for route in ("/ready", "/health/ready"):
        app.add_api_route(route, protected_ready if settings.public_gateway else ready, methods=["GET"],
                          response_model=Health, responses={503:{"description":"A required dependency is unavailable"}})

    app.include_router(reads.router,prefix="/api/v1")
    app.include_router(commands.router,prefix="/api/v1")
    app.include_router(voice.router,prefix="/api/v1")
    app.add_api_route("/api/auth/me",reads.profile,response_model=reads.Profile,include_in_schema=False)
    return app
