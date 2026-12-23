import logging

from app.modules.auditoria import repository
from app.core.utils import now_colombia, serializar_json


logger = logging.getLogger("plataforma_servicios")

SENSITIVE_FIELDS = {"password_hash", "token"}


def _without_secrets(data: dict | None):
    if not data:
        return data

    return {k: v for k, v in data.items() if k not in SENSITIVE_FIELDS}


def _safe_audit_call(action: str, callback, default=None):
    try:
        return callback()
    except Exception as exc:
        logger.warning(
            "AUDIT_WRITE_FAILED | action=%s | error=%s",
            action,
            str(exc),
        )
        return default


def registrar_auditoria(
    db,
    modulo: str,
    accion: str,
    entidad_id: int | None = None,
    usuario_id: int | None = None,
    detalle: str | None = None,
    ip_address: str | None = None,
    request_id: str | None = None,
    metadata: dict | None = None,
):
    data = {
        "modulo": modulo,
        "accion": accion,
        "entidad_id": entidad_id,
        "usuario_id": usuario_id,
        "detalle": detalle,
        "ip_address": ip_address,
        "request_id": request_id,
        "date_created": now_colombia(),
    }

    if metadata:
        data["detalle"] = f"{detalle} | {metadata}" if detalle else str(metadata)

    return _safe_audit_call(
        "registrar_auditoria",
        lambda: repository.guardar_auditoria(db, data),
    )


def registrar_historico(
    db,
    modulo: str,
    tabla: str,
    registro_id: int,
    accion: str,
    datos_anteriores: dict | None = None,
    datos_nuevos: dict | None = None,
    usuario_id: int | None = None,
    ip_address: str | None = None,
    request_id: str | None = None,
):
    datos_anteriores = serializar_json(_without_secrets(datos_anteriores))

    datos_nuevos = serializar_json(_without_secrets(datos_nuevos))

    campos = []

    if datos_nuevos:
        campos = list(datos_nuevos.keys())

    return _safe_audit_call(
        "registrar_historico",
        lambda: repository.guardar_historico(
            db,
            {
                "modulo": modulo,
                "tabla": tabla,
                "registro_id": registro_id,
                "accion": accion,
                "campos_modificados": campos,
                "datos_anteriores": datos_anteriores,
                "datos_nuevos": datos_nuevos,
                "usuario_id": usuario_id,
                "ip_address": ip_address,
                "request_id": request_id,
            },
        ),
    )


def _registrar_trazabilidad(
    db,
    accion: str,
    usuario,
    datos_anteriores: dict | None,
    datos_nuevos: dict | None,
    detalle: str,
    modulo: str | None = None,
    tabla: str | None = None,
    usuario_id: str | None = None,
    ip_address: str | None = None,
    request_id: str | None = None,
):
    registrar_historico(
        db,
        modulo=modulo,
        tabla=tabla,
        registro_id=usuario,
        accion=accion,
        datos_anteriores=datos_anteriores,
        datos_nuevos=datos_nuevos,
        usuario_id=usuario_id,
        ip_address=ip_address,
        request_id=request_id,
    )

    registrar_auditoria(
        db,
        modulo=modulo,
        accion=accion,
        entidad_id=usuario,
        usuario_id=usuario_id,
        detalle=detalle,
        ip_address=ip_address,
        request_id=request_id,
    )
