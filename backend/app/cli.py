"""Emergency tool, for when the administrator forgets their password.

docker compose exec app python -m app.cli "Name"
"""

import getpass
import sys

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import engine
from app.models import Member
from app.security import end_all_sessions, hash_password


def set_password(db: Session, name: str, password: str) -> bool:
    member = db.scalar(
        select(Member).where(func.lower(Member.name) == name.lower(), Member.is_active)
    )
    if member is None:
        return False
    member.password_hash = hash_password(password)
    member.failed_attempts = 0
    member.locked_until = None
    end_all_sessions(db, member.id)
    db.commit()
    return True


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit('Uso: python -m app.cli "Nombre"')
    password = getpass.getpass("Nueva contraseña: ")
    if not 6 <= len(password) <= 128:
        sys.exit("La contraseña debe tener entre 6 y 128 caracteres.")
    with Session(engine) as db:
        if not set_password(db, sys.argv[1], password):
            sys.exit("No existe nadie con ese nombre.")
    print("Contraseña cambiada.")


if __name__ == "__main__":
    main()
