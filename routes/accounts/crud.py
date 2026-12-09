from datetime import UTC, datetime, timedelta
from typing import Annotated



import jwt
from pwdlib import PasswordHash
from fastapi import Depends, HTTPException, status, APIRouter,Query
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
# from sqlalchemy.dialects.postgresql import insert
from sqlalchemy import select, insert
from sqlalchemy.exc import IntegrityError

from google.auth.exceptions import TransportError
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token



from database import DB
from routes.accounts.model import UserRole, UserTable,UserIdentityTable
from routes.accounts.schemas import (
    User, UserRead,  Token, UserCreate, UserUpdate,
    SignupAvailabilityRequest, SignupAvailabilityResponse,
    GoogleLoginRequest, 
    )
from core.configs import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, GOOGLE_CLIENT_ID

router = APIRouter()

class ApiError(Exception):
    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash("dummypwd")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
GOOGLE_ISSUER = "https://accounts.google.com"


@router.post("/users/", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(user: UserCreate, db: DB):

    # 이메일 중복 확인 & 유저이름 중복확인
    password = user.password.get_secret_value()
    hashed_password = get_password_hash(password)
    # statement = (
    #     insert(UserTable)
    #     .values(**user.model_dump(), hashed_password=hashed_password)
    #     .on_conflict_do_nothing(index_elements=[UserTable.username])
    #     .returning(UserTable)
    # )
    statement = (
            insert(UserTable)
            .values(**user.model_dump(), hashed_password=hashed_password)
            .returning(UserTable)
        )
    db_user = db.scalars(statement).one_or_none()

    if db_user is None:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists")

    db.commit()
    db.refresh(db_user)
    return db_user
    

@router.get("/users/", response_model=list[UserRead])
def read_users(
    db: DB,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
):
    return db.query(UserTable).order_by(UserTable.username, UserTable.id).offset(skip).limit(limit).all()

@router.get("/users/{username}", response_model=UserRead)
def read_user(username: str, db: DB):
    db_user: UserTable | None = db.query(UserTable).filter_by(username=username).one_or_none()
    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return db_user

@router.patch("/users/{username}", response_model=UserRead)
def update_user(username: str, user: UserUpdate, db : DB):
    db_user = db.query(UserTable).filter_by(username=username).one_or_none()
    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")

    # 내부 구조 몰라도 쓸수있는 좋은 유틸함수가 될 수 있을듯하다!
    changes = user.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(db_user, field, value)

    db.commit()            # SQLAlchemy가 추적한 변경을 DB에 확정
    db.refresh(db_user)    # 저장 후 DB 값을 다시 읽음. 네 기존 응답 방식을 유지
    return db_user


@router.delete("/users/{username}")
def delete_user(username: str, db: DB):
    db_user = db.query(UserTable).filter_by(username=username).one_or_none()
    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    db.delete(db_user)
    db.commit()
    return {"message" : f"deleted username : {username}"}

###


###############################################################################################################

@router.post("/auth/google", response_model=Token)
def login_with_google(body: GoogleLoginRequest, db: DB):
    # 1. Google 서명, 발급자, 만료 시각, 우리 앱의 client ID를 검증
    try:
        claims = id_token.verify_oauth2_token(
            body.credential,       # Google이 서명한 JWT 문자열
            GoogleRequest(),        # 라이브러리가 Google의 공개 서명 키를 가져올 때 쓰는 HTTP 도구
            audience=GOOGLE_CLIENT_ID,      # Google이 우리 앱용으로 발급한 토큰인가?”를 확인하는 조건
        )
    except TransportError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Google 인증 서버에 연결할 수 없습니다.")
    except ValueError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Google 로그인 정보가 유효하지 않습니다.")

    # 2. Google 계정의 고유 식별자로 기존 연결 조회
    # claims["sub"] 이메일 등의 정보가 문자열로 저장돼있다.
    identity_key = (GOOGLE_ISSUER, claims["sub"])
    identity = db.get(UserIdentityTable, identity_key)

    if identity is not None:
        user = db.get(UserTable, identity.user_id)
    else:
        # 3. 첫 방문이면 서비스 회원과 Google 연결을 한 번에 저장
        email = claims.get("email")
        if not email or claims.get("email_verified") is not True:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Google에서 확인한 이메일이 필요합니다.")

        user = UserTable(email=email, full_name=claims.get("name"))

        try:
            db.add(user)
            db.flush()  # 아래 연결에 필요한 users.id를 받음
            db.add(UserIdentityTable(
                user_id=user.id,
                issuer=GOOGLE_ISSUER,
                subject=claims["sub"],
            ))
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            if getattr(exc.orig, "sqlstate", None) != "23505":
                raise

            # 같은 Google 계정의 첫 요청 두 개가 겹쳤다면 먼저 만든 회원을 사용
            identity = db.get(UserIdentityTable, identity_key)
            if identity is None:
                raise HTTPException(
                    status.HTTP_409_CONFLICT, "같은 이메일의 회원이 있습니다. 기존 방식으로 로그인해 주세요."
                )
            user = db.get(UserTable, identity.user_id)

    # 4. 기존 비밀번호 로그인과 같은 형식의 서비스 토큰 발급
    if user is None or user.disabled:
        raise HTTPException(403, "이용할 수 없는 계정입니다.")

    access_token = create_access_token(
        data={"sub": str(user.id)},
        exprires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return Token(access_token=access_token, token_type="bearer")

###############################################################################################################

## util
def get_user(db: DB, username: str) -> UserTable | None:
    return db.query(UserTable).filter_by(username=username).one_or_none()


################## 패스워드 해시 및 검증 #################
def verify_password(plain_password, hashed_password):
    return password_hash.verify(plain_password, hashed_password)

def get_password_hash(password):
    return password_hash.hash(password)


# authenticate_user가 데이터베이스에 존재하지 않는 이름을 호출해도, 더미해시에 verify_password를 수행한다.
def authenticate_user(db, username:str, password:str):
    user = get_user(db, username)
    if user is None or user.hashed_password is None:
        verify_password(password, DUMMY_HASH)
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user


def create_access_token(data : dict, exprires_delta : timedelta | None = None):
    to_encode = data.copy()
    if exprires_delta:
        expire = datetime.now(UTC) + exprires_delta
    else:
        expire = datetime.now(UTC) + timedelta(minutes=15)
    
    to_encode.update({"exp" : expire, "iat": datetime.now(UTC)})
    encoded_jwt = jwt.encode(payload=to_encode, key=SECRET_KEY, algorithm=ALGORITHM)  # ty: ignore[invalid-argument-type]
    return encoded_jwt

## 이전과 동일한 토큰을 받도록 업데이트하되, 이번에는 JWT토큰을 사용하게 한다.
async def get_current_user(
    token : Annotated[str, Depends(oauth2_scheme)],
    db : DB
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="could not validate credentials",
        headers={"WWW-Authenticate" : "Bearer"},
    )
    try:
        payload = jwt.decode(
            jwt=token,
            key=SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub", "iat"]},
        )
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise credentials_exception
    
    ### 수정할 API
    user = db.get(UserTable, user_id)
    if user is None:
        raise credentials_exception
    return user

@router.post("/signup/check-availability")
def signup_validate(
    request: SignupAvailabilityRequest,
    db: DB,
) -> SignupAvailabilityResponse:

    # username 중복된거 있는지 검사
    username_exists = select(UserTable.id).where(
        UserTable.username == request.username
    ).exists()

    # email 중복된거 있는지 검사
    email_exists = select(UserTable.id).where(
        UserTable.email == request.email
    ).exists()

    username_taken, email_taken = db.execute(
        select(username_exists, email_exists)
    ).one()

    return SignupAvailabilityResponse(
        username_available=not username_taken,
        email_available=not email_taken,
    )

@router.post("/signup", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def signup(user: UserCreate, db: DB):
    password = user.password.get_secret_value()
    if not password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="비밀번호를 입력하세요.",
        )

    statement = (
        insert(UserTable)
        .values(
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            hashed_password=get_password_hash(password),
        )
        .returning(UserTable)
    )
    db_user = db.scalars(statement).one_or_none()

    if db_user is None:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="이미 사용 중인 아이디 또는 이메일입니다.",
        )

    db.commit()
    db.refresh(db_user)
    return db_user


@router.post("/token")
async def login_for_access_token(
    form_data : Annotated[OAuth2PasswordRequestForm, Depends()],
    db : DB
)->Token:
    # 1. 사용자 권한 인증
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate" : "Bearer"},
        )
    # 
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub" : str(user.id)}, exprires_delta=access_token_expires
    )
    return Token(access_token=access_token, token_type="bearer")

# JWT주체, subject에 대한 세부사항
# JWT 명세에 따르면, 토큰의 주체를 담는 키는 `sub`이다. 
# sub은 전체 애플리케이션에 대한 고유한 식별자여야하며, 문자열이여야 한다.
async def get_current_active_user(
    current_user: Annotated[UserTable, Depends(get_current_user)],
):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


def require_admin(current_user: Annotated[UserTable, Depends(get_current_active_user)]):
    if current_user.role != UserRole.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")
    return current_user


@router.get("/users/me/")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> UserRead:
    return current_user


@router.get("/users/me/items/")
async def read_own_items(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return [{"item_id": "Foo", "owner": current_user.username}]
