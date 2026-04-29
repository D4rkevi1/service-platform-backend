import jwt

from app.core.settings import settings
from app.modules.auth import token_service
from app.modules.token.model import Token


def test_hash_token_is_deterministic_and_does_not_store_raw_value():
    raw_token = "refresh-token-value"

    first_hash = token_service.hash_token(raw_token)
    second_hash = token_service.hash_token(raw_token)

    assert first_hash == second_hash
    assert first_hash != raw_token
    assert len(first_hash) == 64


def test_create_jwt_access_token_contains_security_claims():
    access_token, expires_at = token_service.create_jwt_access_token(
        user_id=123,
        organization_id=456,
    )

    payload = jwt.decode(
        access_token,
        settings.SECRET_KEY,
        algorithms=["HS256"],
    )

    assert payload["sub"] == "123"
    assert payload["org"] == 456
    assert payload["type"] == "access"
    assert payload["iss"] == "plataforma-servicios"
    assert expires_at is not None


def test_create_refresh_token_persists_only_hash(db_session, verified_user):
    raw_token, expires_at = token_service.create_refresh_token(
        db_session,
        verified_user["id"],
    )

    stored_token = (
        db_session.query(Token)
        .filter(Token.usuario_id == verified_user["id"])
        .order_by(Token.id.desc())
        .first()
    )

    assert raw_token
    assert stored_token is not None
    assert stored_token.token == token_service.hash_token(raw_token)
    assert stored_token.token != raw_token
    assert stored_token.tipo == token_service.REFRESH_TOKEN_TYPE
    assert stored_token.fecha_expiracion == expires_at
