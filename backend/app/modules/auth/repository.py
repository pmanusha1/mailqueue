from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.model import RefreshSession, User


class UserRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_email(self, email: str) -> User | None:
        statement = select(User).where(User.email == email)

        result = await self.db.execute(statement)

        return result.scalars().one_or_none()

    async def create(self, *, name: str, email: str, password_hash: str) -> User:
        user = User(
            name=name,
            email=email,
            password_hash=password_hash,
        )

        self.db.add(user)
        await self.db.flush()

        return user

    async def get_by_id(self, user_id: UUID) -> User | None:
        return await self.db.get(User, user_id)

    async def get_by_id_for_update(
        self,
        user_id: UUID,
    ) -> User | None:
        statement = (
            select(User)
            .where(User.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        result = await self.db.execute(statement)

        return result.scalar_one_or_none()

    async def update_password_hash(
        self, *, user_id: UUID, old_hash: str, new_hash: str
    ) -> bool:
        statement = (
            update(User)
            .where(User.id == user_id, User.password_hash == old_hash)
            .values(password_hash=new_hash)
        )

        result = await self.db.execute(statement)

        return result.rowcount == 1


class RefreshSessionRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        *,
        session_id: UUID,
        user_id: UUID,
        family_id: UUID,
        token_hash: str,
        expires_at: datetime,
        parent_id: UUID | None = None,
    ) -> RefreshSession:
        # 1. Construct RefreshSession object
        refresh_session = RefreshSession(
            id=session_id,
            user_id=user_id,
            family_id=family_id,
            token_hash=token_hash,
            expires_at=expires_at,
            parent_id=parent_id,
        )

        # 2. Add object to database session
        self.db.add(refresh_session)

        # 3. Flush pending changes
        await self.db.flush()

        # 4. Return RefreshSession object
        return refresh_session

    async def get_by_token_hash(self, token_hash: str) -> RefreshSession | None:
        statement = (
            select(RefreshSession)
            .where(RefreshSession.token_hash == token_hash)
            .execution_options(populate_existing=True)
        )

        result = await self.db.execute(statement)

        return result.scalar_one_or_none()

    async def lock_family(self, family_id: UUID) -> RefreshSession | None:
        statement = (
            select(RefreshSession)
            .where(RefreshSession.id == family_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        result = await self.db.execute(statement)

        return result.scalar_one_or_none()

    async def consume(self, *, session: RefreshSession, consumed_at: datetime) -> None:
        session.consumed_at = consumed_at

        await self.db.flush()

    async def revoke_family(self, *, family_id: UUID, revoked_at: datetime) -> int:
        statement = (
            update(RefreshSession)
            .where(
                RefreshSession.family_id == family_id,
                RefreshSession.revoked_at.is_(None),
            )
            .values(revoked_at=revoked_at)
        )

        result = await self.db.execute(statement)

        return result.rowcount
