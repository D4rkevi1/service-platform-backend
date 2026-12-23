from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.dependencies import (
    get_db,
    require_platform_admin,
    require_self_or_platform_admin,
)
from app.core.utils import get_client_ip
from app.modules.users import repository, service
from app.modules.users.schema import (
    EmailRequest,
    ResetPasswordRequest,
    UserCreate,
    UserResponse,
    UserUpdate,
)

router = APIRouter(prefix="/users", tags=["Users"])

UPLOAD_DIR = Path("uploads/perfiles")
MAX_PROFILE_PHOTO_SIZE = 2 * 1024 * 1024
ALLOWED_PROFILE_PHOTO_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


def _delete_profile_photo(path: str | None):
    if not path:
        return

    upload_root = UPLOAD_DIR.resolve()
    file_path = Path(path).resolve()

    if upload_root in file_path.parents and file_path.exists():
        file_path.unlink()


@router.get(
    "/",
    response_model=list[UserResponse],
    dependencies=[Depends(require_platform_admin)],
)
def list_users(
    skip: int = 0,
    limit: int = 10,
    email: str | None = None,
    db: Session = Depends(get_db),
):
    return service.list_users(db, skip, limit, email)


@router.post("/reset-password")
def reset_password(
    data: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    ip_cliente = get_client_ip(request)
    request_id = request.state.request_id

    return service.reset_password(
        db,
        data.token,
        data.new_password,
        ip_cliente,
        request_id,
    )


@router.post("/forgot-password")
def forgot_password(data: EmailRequest, db: Session = Depends(get_db)):
    return service.forgot_password(db, data.email)


@router.get("/confirm-email")
def confirm_email(token: str, request: Request, db: Session = Depends(get_db)):
    ip_cliente = get_client_ip(request)
    request_id = request.state.request_id

    service.confirm_email(db, token, ip_cliente, request_id)

    url_home = repository.recuperar_parametros(db, "web_home")
    redirect_url = url_home.codigo if url_home else service.settings.APP_FRONTEND_URL

    return RedirectResponse(url=redirect_url, status_code=302)


@router.post("/", response_model=UserResponse)
def create_user(data: UserCreate, request: Request, db: Session = Depends(get_db)):
    ip_cliente = get_client_ip(request)
    request_id = request.state.request_id

    return service.create_user(db, data, ip_cliente, request_id)


@router.post("/resend-verification")
def resend_verification(data: EmailRequest, db: Session = Depends(get_db)):
    return service.resend_verification(db, data.email)


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    dependencies=[Depends(require_self_or_platform_admin)],
)
def get_user(user_id: int, db: Session = Depends(get_db)):
    usuario = service.buscar_usuario(db, user_id)

    if not usuario:
        raise HTTPException(status_code=404, detail="User not found")

    return usuario


@router.put(
    "/{user_id}",
    response_model=UserResponse,
    dependencies=[Depends(require_self_or_platform_admin)],
)
def update_user(
    user_id: int,
    data: UserUpdate,
    request: Request,
    db: Session = Depends(get_db),
):
    ip_cliente = get_client_ip(request)
    request_id = request.state.request_id

    usuario = service.update_user(db, user_id, data, ip_cliente, request_id)

    if not usuario:
        raise HTTPException(status_code=404, detail="User not found")

    return usuario


@router.post(
    "/{user_id}/profile-photo",
    dependencies=[Depends(require_self_or_platform_admin)],
)
def upload_or_update_profile_photo(
    user_id: int,
    request: Request,
    archivo: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    usuario = service.buscar_usuario(db, user_id)

    if not usuario:
        raise HTTPException(status_code=404, detail="User not found")

    extension = ALLOWED_PROFILE_PHOTO_TYPES.get(archivo.content_type)

    if not extension:
        raise HTTPException(
            status_code=400,
            detail="Image format is not allowed",
        )

    content = archivo.file.read(MAX_PROFILE_PHOTO_SIZE + 1)

    if len(content) > MAX_PROFILE_PHOTO_SIZE:
        raise HTTPException(
            status_code=400,
            detail="Image exceeds the maximum allowed size",
        )

    _delete_profile_photo(usuario.foto_perfil)

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    ruta = UPLOAD_DIR / f"{uuid4()}{extension}"

    with ruta.open("wb") as buffer:
        buffer.write(content)

    ip_cliente = get_client_ip(request)
    request_id = request.state.request_id

    usuario_actualizado = service.update_profile_photo(
        db,
        user_id,
        str(ruta),
        ip_cliente,
        request_id,
    )

    return {
        "message": "Profile photo updated successfully",
        "path": usuario_actualizado.foto_perfil,
    }


@router.delete("/{user_id}", dependencies=[Depends(require_self_or_platform_admin)])
def delete_user(user_id: int, request: Request, db: Session = Depends(get_db)):
    ip_cliente = get_client_ip(request)
    request_id = request.state.request_id

    usuario = service.delete_user(db, user_id, ip_cliente, request_id)

    if not usuario:
        raise HTTPException(status_code=404, detail="User not found")

    return {"message": "User deactivated successfully"}


@router.delete(
    "/{user_id}/profile-photo",
    dependencies=[Depends(require_self_or_platform_admin)],
)
def delete_profile_photo(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    ip_cliente = get_client_ip(request)
    request_id = request.state.request_id

    usuario = service.delete_profile_photo(db, user_id, ip_cliente, request_id)

    if not usuario:
        raise HTTPException(status_code=404, detail="User not found")

    return {"message": "Image deleted successfully"}
