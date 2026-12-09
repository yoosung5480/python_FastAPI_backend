from enum import StrEnum
from sqlalchemy import Integer, String, Boolean, Enum, ForeignKey, Identity, false
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import DeclarativeBase,  Mapped, mapped_column

# 사용자 테이블 생성
# ORM 모델은 DB 테이블 하나를 파이썬 클래스로 표현한 것이다.
# Base는 이 프로젝트의 ORM 모델들이 공유하는 부모 클래스
class Base(DeclarativeBase):
    pass


class UserRole(StrEnum):
    buyer = "buyer"
    seller = "seller"
    admin = "admin"


class UserTable(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, Identity(), primary_key=True)
    username: Mapped[str | None] = mapped_column(String, unique=True)
    email: Mapped[str | None] = mapped_column(String, unique=True)
    full_name: Mapped[str | None] = mapped_column(String, index=True)
    disabled: Mapped[bool] = mapped_column(Boolean, server_default=false(), index=True)
    hashed_password: Mapped[str | None] = mapped_column(String, nullable=True)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, native_enum=False, create_constraint=True, name="ck_users_role"),
        server_default=UserRole.buyer.value,
    )


class UserIdentityTable(Base):
    __tablename__ = "user_identities"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    issuer: Mapped[str] = mapped_column(String, primary_key=True)
    subject: Mapped[str] = mapped_column(String, primary_key=True)

