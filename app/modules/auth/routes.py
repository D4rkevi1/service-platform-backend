from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.core.utils import get_client_ip
from app.modules.auth import service
from app.modules.auth.schema import LoginRequest, LoginResponse
from app.modules.auth.schema import RefreshRequest, RefreshResponse
from app.modules.auth.schema import OAuthCallbackRequest, OAuthUrlResponse

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/login", response_model=LoginResponse)
def login(
    data: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    ip_address = get_client_ip(request)
    request_id = request.state.request_id

    return service.authenticate_user(
        db,
        data.email,
        data.password,
        ip_address,
        request_id,
    )


@router.post("/refresh", response_model=RefreshResponse)
def refresh_token(
    data: RefreshRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    ip_address = get_client_ip(request)
    request_id = request.state.request_id

    return service.refresh_access_token(
        db,
        data.refresh_token,
        ip_address,
        request_id,
    )


@router.post("/logout")
def logout(
    data: RefreshRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    ip_address = get_client_ip(request)
    request_id = request.state.request_id

    return service.logout(
        db,
        data.refresh_token,
        ip_address,
        request_id,
    )


@router.get("/oauth/{provider}/url", response_model=OAuthUrlResponse)
def oauth_authorization_url(provider: str, redirect_uri: str):
    return service.get_oauth_authorization_url(provider, redirect_uri)


@router.post("/oauth/{provider}/callback", response_model=LoginResponse)
def oauth_callback(
    provider: str,
    data: OAuthCallbackRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    ip_address = get_client_ip(request)
    request_id = request.state.request_id

    return service.authenticate_oauth_user(
        db,
        provider,
        data.code,
        data.state,
        data.code_verifier,
        ip_address,
        request_id,
    )


@router.get("/oauth/{provider}/callback", response_model=LoginResponse)
def oauth_callback_get(
    provider: str,
    code: str,
    state: str,
    request: Request,
    db: Session = Depends(get_db),
    code_verifier: str | None = None,
):
    ip_address = get_client_ip(request)
    request_id = request.state.request_id

    return service.authenticate_oauth_user(
        db,
        provider,
        code,
        state,
        code_verifier,
        ip_address,
        request_id,
    )
