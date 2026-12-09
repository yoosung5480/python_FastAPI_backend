from typing import Annotated
from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from core.configs import DATABASE_URL

# 데이터 베이스 세션 생성 함수
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# PostgreSQL 연결과 커넥션 풀을 관리하는 객체, 보통 앱 프로세스당 한 번
engine = create_engine(DATABASE_URL)

# 세션을 만드는 팩토리, 보통 앱 프로세스당 한 번 
SessionLocal = sessionmaker(autocommit=False,autoflush=False,bind=engine)

DB = Annotated[Session, Depends(get_db)] 

