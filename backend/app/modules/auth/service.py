from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.exceptions import EmailAlreadyExistsError, InvalidCredentialsError
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_and_update_password,
)
from app.modules.auth.dto import LoginResult
from app.modules.auth.model import User
from app.modules.auth.repository import RefreshSessionRepository, UserRepository
from app.modules.auth.schemas import UserLogin, UserRegister


class AuthService:
    def __init__(
        self,
        db: AsyncSession,
        user_repository: UserRepository,
        refresh_session_repository: RefreshSessionRepository,
    ) -> None:
        self.db = db
        self.user_repository = user_repository
        self.refresh_session_repository = refresh_session_repository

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

    async def login(self, data: UserLogin) -> LoginResult:
        try:
            # 1. Retrieve user by email
            user = await self.user_repository.get_by_email(data.email)

            # 2. Extract user_id
            user_id = user.id if user else None

            # 3. Extract is_active
            is_active = user.is_active if user else False

            # 4. Select actual password hash or dummy hash
            password_hash = user.password_hash if user else DUMMY_PASSWORD_HASH

            # 5. End the read-only transaction
            await self.db.rollback()

            # 6. Verify password and check whether hash needs upgrading
            is_valid, new_password_hash = await run_in_threadpool(
                verify_and_update_password,
                data.password.get_secret_value(),
                password_hash,
            )

            # 7. Reject invalid credentials
            if not is_valid or not is_active or user_id is None:
                raise InvalidCredentialsError()

            # 8. Retrieve and lock the latest user
            current_user = await self.user_repository.get_by_id_for_update(user_id)

            # 9. Revalidate current user state
            if (
                current_user is None
                or not current_user.is_active
                or current_user.password_hash != password_hash
            ):
                raise InvalidCredentialsError()

            # 10. Upgrade password hash if required
            if new_password_hash is not None:
                updated = await self.user_repository.update_password_hash(
                    user_id=current_user.id,
                    old_hash=password_hash,
                    new_hash=new_password_hash,
                )

                if not updated:
                    raise InvalidCredentialsError()

            # 11. Generate raw refresh token
            refresh_token = generate_refresh_token()

            # 12. Hash refresh token
            refresh_token_hash = hash_refresh_token(refresh_token)

            # 13. Generate root session ID
            session_id = uuid4()

            # 14. Capture current UTC time
            now = datetime.now(UTC)

            # 15. Calculate absolute session expiration
            refresh_expires_at = now + timedelta(
                days=settings.refresh_token_expire_days
            )

            # 16. Persist root refresh session
            await self.refresh_session_repository.create(
                session_id=session_id,
                user_id=current_user.id,
                family_id=session_id,
                token_hash=refresh_token_hash,
                expires_at=refresh_expires_at,
                parent_id=None,
            )

            # 17. Generate JWT access token
            access_token = create_access_token(
                user_id=user_id, session_expires_at=refresh_expires_at
            )

            # 18. Calculate actual access token lifetime
            claims = jwt.decode(
                access_token,
                settings.jwt_secret_key.get_secret_value(),
                algorithms=[settings.jwt_algorithm],
                audience=settings.jwt_audience,
                issuer=settings.jwt_issuer,
            )

            expires_in = claims["exp"] - int(datetime.now(UTC).timestamp())

            # 19. Validate token lifetime
            if expires_in <= 0:
                raise RuntimeError("Generated access token has expired.")

            # 20. Commit transaction
            await self.db.commit()

            # 21. Return login result
            return LoginResult(
                access_token=access_token,
                expires_in=expires_in,
                refresh_token=refresh_token,
                refresh_expires_at=refresh_expires_at,
            )

        except Exception:
            await self.db.rollback()
            raise
