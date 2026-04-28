from app.modules.token.model import Token
from app.core.utils import now_colombia


def guardar(db, data: dict):
    token = Token(**data)

    db.add(token)
    db.commit()
    db.refresh(token)

    return token


# ðŸ”¥ SOLO PARA CASOS LEGACY (puedes eliminarlo si quieres)
def obtener_token_activo(db, token_value: str, tipo: str):
    return (
        db.query(Token)
        .filter(
            Token.token == token_value,
            Token.tipo == tipo,
            Token.usado.is_(False),
            Token.fecha_expiracion > now_colombia(),
        )
        .first()
    )


# ðŸ” ESTE ES EL QUE IMPORTA (refresh flow)
def get_active_token_by_hash(db, token_hash: str, token_type: str):
    return (
        db.query(Token)
        .filter(
            Token.token == token_hash,
            Token.tipo == token_type,
            Token.usado.is_(False),
            Token.fecha_expiracion > now_colombia(),
        )
        .first()
    )


# ðŸ”¥ ROTACIÃ“N SEGURA (ANTI REPLAY)
def marcar_usado(db, token):
    if token.usado:
        return token  # ya usado, evita doble ejecuciÃ³n

    token.usado = True
    token.date_used = now_colombia()

    db.commit()
    db.refresh(token)

    return token


# ðŸ”¥ REVOCAR TODOS LOS TOKENS DE UN USUARIO
def revoke_active_tokens_for_user(db, user_id: int, token_type: str):
    tokens = (
        db.query(Token)
        .filter(
            Token.usuario_id == user_id,
            Token.tipo == token_type,
            Token.usado.is_(False),
        )
        .all()
    )

    for token in tokens:
        token.usado = True
        token.date_used = now_colombia()

    db.commit()

    return tokens


# ðŸ§  NUEVO (MUY IMPORTANTE)
def revoke_token_by_hash(db, token_hash: str, token_type: str):
    token = (
        db.query(Token)
        .filter(
            Token.token == token_hash,
            Token.tipo == token_type,
            Token.usado.is_(False),
        )
        .first()
    )

    if token:
        token.usado = True
        token.date_used = now_colombia()
        db.commit()
        db.refresh(token)

    return token


def mark_expired_tokens_as_used(db, token_type: str | None = None):
    query = db.query(Token).filter(
        Token.usado.is_(False),
        Token.fecha_expiracion <= now_colombia(),
    )

    if token_type:
        query = query.filter(Token.tipo == token_type)

    tokens = query.all()
    used_at = now_colombia()

    for token in tokens:
        token.usado = True
        token.date_used = used_at

    db.commit()

    return len(tokens)
