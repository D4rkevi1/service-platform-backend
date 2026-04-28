from datetime import timedelta

from app.core.utils import now_colombia
from app.modules.token import repository as token_repository
from app.modules.token.model import Token


def test_mark_expired_tokens_as_used(db_session, verified_user):
    expired_token = Token(
        usuario_id=verified_user["id"],
        tipo="REFRESH_TOKEN",
        token="expired-token",
        fecha_expiracion=now_colombia() - timedelta(minutes=1),
        usado=False,
    )
    active_token = Token(
        usuario_id=verified_user["id"],
        tipo="REFRESH_TOKEN",
        token="active-token",
        fecha_expiracion=now_colombia() + timedelta(minutes=30),
        usado=False,
    )
    db_session.add_all([expired_token, active_token])
    db_session.commit()

    count = token_repository.mark_expired_tokens_as_used(
        db_session,
        "REFRESH_TOKEN",
    )

    db_session.refresh(expired_token)
    db_session.refresh(active_token)

    assert count == 1
    assert expired_token.usado is True
    assert expired_token.date_used is not None
    assert active_token.usado is False


def test_revoke_active_tokens_for_user(db_session, verified_user):
    token = Token(
        usuario_id=verified_user["id"],
        tipo="REFRESH_TOKEN",
        token="active-refresh-token",
        fecha_expiracion=now_colombia() + timedelta(minutes=30),
        usado=False,
    )
    db_session.add(token)
    db_session.commit()

    tokens = token_repository.revoke_active_tokens_for_user(
        db_session,
        verified_user["id"],
        "REFRESH_TOKEN",
    )

    db_session.refresh(token)

    assert len(tokens) == 1
    assert token.usado is True
    assert token.date_used is not None
