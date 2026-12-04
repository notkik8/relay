"""Создание администратора: python -m app.create_admin <почта> <имя>."""

import sys
from getpass import getpass

from sqlalchemy.orm import Session

from app.database import engine
from app.models import User
from app.schemas import RegisterIn
from app.security import password_hasher


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("Использование: python -m app.create_admin <почта> <имя>")
    data = RegisterIn(email=sys.argv[1], username=sys.argv[2], password=getpass("Пароль: "))
    with Session(engine) as db:
        db.add(
            User(
                email=data.email.lower(),
                username=data.username.lower(),
                display_name=data.username,
                password_hash=password_hasher.hash(data.password),
                role="admin",
            )
        )
        db.commit()
    print("Администратор создан")


if __name__ == "__main__":
    main()
