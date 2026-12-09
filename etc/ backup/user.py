from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.dialects.postgresql import insert
from database import DB
from routes.accounts.account import require_admin
from routes.accounts.model import UserRead, UserTable, UserUpdate, UserCreate

from routes.accounts.account import get_password_hash
####################################################################################
user_router = APIRouter(dependencies=[Depends(require_admin)])


class ApiError(Exception):
    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


@user_router.post("/users/", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(user: UserCreate, db: DB):

    # 이메일 중복 확인 & 유저이름 중복확인
    password = user.password.get_secret_value()
    hashed_password = get_password_hash(password)
    statement = (
        insert(UserTable)
        .values(**user.model_dump(), hashed_password=hashed_password)
        .on_conflict_do_nothing(index_elements=[UserTable.username])
        .returning(UserTable)
    )
    db_user = db.scalars(statement).one_or_none()

    if db_user is None:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists")

    db.commit()
    db.refresh(db_user)
    return db_user
    

@user_router.get("/users/", response_model=list[UserRead])
def read_users(
    db: DB,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
):
    return db.query(UserTable).order_by(UserTable.username, UserTable.id).offset(skip).limit(limit).all()

@user_router.get("/users/{username}", response_model=UserRead)
def read_user(username: str, db: DB):
    db_user: UserTable | None = db.query(UserTable).filter_by(username=username).one_or_none()
    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return db_user

@user_router.patch("/users/{username}", response_model=UserRead)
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


@user_router.delete("/users/{username}")
def delete_user(username: str, db: DB):
    db_user = db.query(UserTable).filter_by(username=username).one_or_none()
    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
    db.delete(db_user)
    db.commit()
    return {"message" : f"deleted username : {username}"}
