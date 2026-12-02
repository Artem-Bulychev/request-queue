import logging
import time
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.api.routes import router
from app.core.errors import InvalidStatusTransition, RequestNotFound
from app.core.health import check_postgres, check_redis
from app.core.logging import configure_logging
from app.core.metrics import HTTP_REQUEST_DURATION, HTTP_REQUESTS

configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(title="Request Queue API", version="0.1.0")
app.include_router(router)


@app.middleware("http")
async def collect_http_metrics(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    started_at = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        route = request.scope.get("route")
        path = getattr(route, "path", "unmatched")
        HTTP_REQUESTS.labels(request.method, path, str(status_code)).inc()
        HTTP_REQUEST_DURATION.labels(request.method, path).observe(
            time.perf_counter() - started_at
        )


@app.get("/health", tags=["system"])
def health() -> JSONResponse:
    checks = {
        "postgres": "ok" if check_postgres() else "unavailable",
        "redis": "ok" if check_redis() else "unavailable",
    }
    is_healthy = all(value == "ok" for value in checks.values())
    return JSONResponse(
        status_code=200 if is_healthy else 503,
        content={"status": "ok" if is_healthy else "unavailable", "checks": checks},
    )


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.exception_handler(RequestNotFound)
async def request_not_found_handler(_: Request, exc: RequestNotFound) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(InvalidStatusTransition)
async def invalid_transition_handler(
    _: Request, exc: InvalidStatusTransition
) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def unexpected_error_handler(_: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "Unhandled request error",
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
