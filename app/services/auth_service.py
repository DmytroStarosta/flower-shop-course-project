from __future__ import annotations

from pwdlib import PasswordHash
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import User
from app.repositories.models import RoleRepository, UserRepository


password_hash = PasswordHash.recommended()


class AuthService:
    """Registration and authentication business logic."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.roles = RoleRepository(session)

    async def register(
        self,
        *,
        name: str,
        surname: str,
        phone_number: str,
        email: str,
        password: str,
    ) -> User:
        normalized_email = email.strip().lower()
        if await self.users.get_by_email(normalized_email) is not None:
            raise ValueError("Користувач із такою електронною поштою вже існує")

        role = await self.roles.get_by_title("client")
        if role is None:
            role = await self.roles.create(title="client")

        user = await self.users.create(
            name=name.strip(), surname=surname.strip(), phone_number=phone_number.strip(),
            email=normalized_email, password_hash=password_hash.hash(password),
            role_id=role.id, bonuses=0,
        )
        await self.session.commit()
        return user

    async def authenticate(self, *, email: str, password: str) -> User | None:
        user = await self.users.get_by_email(email.strip().lower())
        if user is None or not user.password_hash or not password_hash.verify(password, user.password_hash):
            return None
        return user
