from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.auth.repository import UserRepository
from app.modules.auth.service import AuthService

DatabaseDep = Annotated[AsyncSession, Depends(get_db)]


def get_user_repository(db: DatabaseDep) -> UserRepository:
    return UserRepository(db)


UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]


def get_auth_service(
    db: DatabaseDep,
    user_repository: UserRepositoryDep,
) -> AuthService:
    return AuthService(db=db, user_repository=user_repository)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
