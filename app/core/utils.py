from fastapi import Request
from datetime import datetime, date
from zoneinfo import ZoneInfo


def now_colombia():
    return datetime.now(ZoneInfo("America/Bogota"))


def get_client_ip(request: Request) -> str | None:
    """
    Obtiene la IP real del cliente.
    Prioriza headers de proxy / balanceador.
    """

    x_forwarded_for = request.headers.get("x-forwarded-for")

    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()

    x_real_ip = request.headers.get("x-real-ip")

    if x_real_ip:
        return x_real_ip.strip()

    if request.client:
        return request.client.host

    return None


def obtener_ip_cliente(request: Request) -> str | None:
    return get_client_ip(request)


def serializar_json(data: dict | None):
    if not data:
        return data

    resultado = {}

    for key, value in data.items():
        if isinstance(value, (date, datetime)):
            resultado[key] = value.isoformat()
        else:
            resultado[key] = value

    return resultado
