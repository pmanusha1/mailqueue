from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.exceptions import EmailAlreadyExistsError
from app.core.security import hash_password
from app.modules.auth.model import User
from app.modules.auth.repository import UserRepository
from app.modules.auth.schemas import UserRegister


class AuthService:
    def __init__(
        self,
        db: AsyncSession,
        user_repository: UserRepository,
    ) -> None:
        self.db = db
        self.user_repository = user_repository

    async def register(self, data: UserRegister) -> User:
        try:
            existing_user = await self.user_repository.get_by_email(data.email)

            if existing_user is not None:
                raise EmailAlreadyExistsError()

            password_hash = await run_in_threadpool(
                hash_password,
                data.password.get_secret_value(),
            )

            user = await self.user_repository.create(
                name=data.name,
                email=data.email,
                password_hash=password_hash,
            )

            await self.db.commit()

            return user

        except IntegrityError as exc:
            await self.db.rollback()

            if (
                getattr(exc.orig, "sqlstate", None) == "23505"
                and getattr(
                    getattr(exc.orig, "diag", None),
                    "constraint_name",
                    None,
                )
                == "users_email_key"
            ):
                raise EmailAlreadyExistsError() from exc

            raise

        except Exception:
            await self.db.rollback()
            raise
