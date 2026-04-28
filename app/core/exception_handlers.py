from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi import HTTPException
import logging

logger = logging.getLogger("plataforma_servicios")


async def http_exception_handler(request: Request, exc: HTTPException):
    logger.warning(f"{request.method} " f"{request.url.path} | " f"{exc.detail}")

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "status_code": exc.status_code,
            "message": exc.detail,
        },
    )


async def generic_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Error interno: {str(exc)}")

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "status_code": 500,
            "message": "Error interno del servidor",
        },
    )
