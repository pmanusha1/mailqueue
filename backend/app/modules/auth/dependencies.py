from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import InvalidAccessTokenError, UntrustedOriginError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.modules.auth.model import User
from app.modules.auth.repository import RefreshSessionRepository, UserRepository
from app.modules.auth.service import AuthService

DatabaseDep = Annotated[AsyncSession, Depends(get_db)]


def get_user_repository(db: DatabaseDep) -> UserRepository:
    return UserRepository(db)


UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]


def get_refresh_session_repository(db: DatabaseDep) -> RefreshSessionRepository:
    return RefreshSessionRepository(db)


RefreshSessionRepositoryDep = Annotated[
    RefreshSessionRepository, Depends(get_refresh_session_repository)
]

bearer_scheme = HTTPBearer(auto_error=False)

BearerCredentialsDep = Annotated[
    HTTPAuthorizationCredentials | None,
    Depends(bearer_scheme),
]


def get_auth_service(
    db: DatabaseDep,
    user_repository: UserRepositoryDep,
    refresh_session_repository: RefreshSessionRepositoryDep,
) -> AuthService:
    return AuthService(
        db=db,
        user_repository=user_repository,
        refresh_session_repository=refresh_session_repository,
    )


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def validate_trusted_origin(request: Request) -> None:
    request_origin = request.headers.get("origin")

    if request_origin != settings.frontend_url:
        raise UntrustedOriginError()


async def get_current_user(
    credentials: BearerCredentialsDep,
    user_repository: UserRepositoryDep,
) -> User:
    if credentials is None:
        raise InvalidAccessTokenError()

    user_id = decode_access_token(credentials.credentials)

    user = await user_repository.get_by_id(user_id)

    if user is None or not user.is_active:
        raise InvalidAccessTokenError()

    return user


CurrentUserDep = Annotated[
    User,
    Depends(get_current_user),
]
