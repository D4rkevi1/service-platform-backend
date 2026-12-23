"""Grant platform administrator rights to an existing, verified account.

Usage: python -m scripts.make_platform_admin user@example.com
"""
import sys

from app.core.database import SessionLocal
from app.modules.users import repository


def main(email: str) -> int:
    db = SessionLocal()

    try:
        user = repository.obtener_por_correo(db, email)

        if not user or not user.is_verified:
            print("No verified account with that email")
            return 1

        repository.actualizar(db, user, {"is_platform_admin": True})
        print(f"User {user.id} is now a platform administrator")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)

    sys.exit(main(sys.argv[1]))
