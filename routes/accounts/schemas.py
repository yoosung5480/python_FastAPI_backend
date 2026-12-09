from enum import StrEnum
from pydantic import BaseModel, ConfigDict, Field, SecretStr


class GoogleLoginRequest(BaseModel):
    credential: str


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: str | None = None


class SignupAvailabilityRequest(BaseModel):
    username: str = Field(min_length=1)
    email: str = Field(min_length=1)


class SignupAvailabilityResponse(BaseModel):
    username_available: bool
    email_available: bool


class UserRole(StrEnum):
    buyer = "buyer"
    seller = "seller"
    admin = "admin"


class UserIdentity(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: int
    issuer: str
    subject: str


class User(BaseModel):
    username: str | None = None
    email: str | None = None
    full_name: str | None = None
    disabled: bool = False


class UserInDB(User):
    id: int
    role: UserRole
    hashed_password: str | None = None

# 유저 생성 정의
class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1)
    email: str = Field(min_length=1)
    full_name: str | None = None
    password: SecretStr = Field(exclude=True)

# 유저 업데이트 정의, 근데 UserCreate와 별도로 이를 두는 이유는 뭘까?
# 생성때 입력할 수 있는 필드와, 수정 가능한 필드가 다를 수 있기 때문이다.
class UserUpdate(BaseModel):
    # username 까지는 수정대상이 아니다. 여기에는 수정 가능한 필드만 선언해야한다.
    model_config = ConfigDict(extra="forbid")

    email: str | None = None
    full_name: str | None = None
    disabled: bool = False
    role: UserRole = UserRole.buyer  # PATCH에서는 요청에 포함된 필드만 적용한다.

class UserRead(User):
    id: int
    role: UserRole
    # SQLAlchemy User 객체의 .id와 .kind를 읽어 응답 JSON을 만든다.
    model_config = ConfigDict(from_attributes=True)
