
## 디렉토리구조 예시
```
backend/
├── ARCHITECTURE.md                 # 전체 디렉토리 규약, 도메인 경계, 공통 파일의 역할
├── README.md                       # 프로젝트 실행 방법과 로컬 개발 환경
├── pyproject.toml
├── uv.lock
├── app.py                          # FastAPI 앱 생성 및 도메인 라우터 등록
├── database.py                     # 공통 ORM Base, 엔진, 세션, get_db
├── core/
│   ├── __init__.py
│   └── config.py                   # 환경변수 로딩과 설정값 검증
└── routes/
    ├── __init__.py
    ├── accounts/
    │   ├── __init__.py
    │   ├── README.md               # 가입·로그인·계정 연결의 API 명세와 동작 정책반환
    │   ├── schemas.py              # Pydantic 요청·응답 스키마
    │   ├── models.py               # users, user_identities ORM 모델
    │   ├── crud.py                 # 회원 생성·조회·수정·삭제 및 외부 계정 연결
    │   ├── utils.py                # 비밀번호 해시·검증, Google ID 토큰 검증, JWT 처리
    │   ├── tests/
    │   │   ├── test_signup.py       # 회원 생성, 중복 가입 거절, 실패 후 상태 검증
    │   │   └── test_google_login.py # 최초 연결, 기존 회원 조회, 중복 연결 방지 검증
    │   └── logs/
    │       └── <실행시각>_<작업ID>/
    │           ├── prompt.md       # 하네스가 Agent에 전달한 작업 지시
    │           ├── changes.diff    # 해당 작업에서 발생한 변경 사항
    │           └── run.log         # 실행 명령, 테스트 결과, 실패 내용
    └── pay/                        # 결제 기능 개발 시 추가할 도메인 예시
    │   ├── __init__.py
    │   ├── README.md
    │   ├── schemas.py
    │   ├── models.py
    │   ├── crud.py                 # 결제 데이터 조회·저장
    │   ├── service.py              # 결제 승인·취소처럼 여러 단계를 조합하는 절차
    │   ├── utils.py                # 결제 도메인 전용 보조 함수
    │   ├── tests/
    │   └── logs/
    │       └── <실행시각>_<작업ID>/
    │           ├── prompt.md       # 하네스가 Agent에 전달한 작업 지시
    │           ├── changes.diff    # 해당 작업에서 발생한 변경 사항
    │           └── run.log         # 실행 명령, 테스트 결과, 실패 내용
    └── <다른기능>/
        ...      
```

## 디렉토리 기본구조
```
└── <기능>/                        # 결제 기능 개발 시 추가할 도메인 예시
    │   ├── __init__.py         
    │   ├── README.md               # 기능 구현 API 명세와 동작 
    │   ├── schemas.py
    │   ├── models.py
    │   ├── crud.py                 # 결제 데이터 조회·저장
    │   ├── service.py              # 결제 승인·취소처럼 여러 단계를 조합하는 절차
    │   ├── utils.py                # 결제 도메인 전용 보조 함수
    │   ├── tests/
    │   └── logs/
    │       └── <실행시각>_<작업ID>/
    │           ├── prompt.md       # 하네스가 Agent에 전달한 작업 지시
    │           ├── changes.diff    # 해당 작업에서 발생한 변경 사항
    │           └── run.log         # 실행 명령, 테스트 결과, 실패 내용
```

- crud가 import될 대상이다. app.py에서 `from routes.<기능> import router` 형태로 import가 가능해야한다.
- 디렉토리 구조는 고정적으로 먼저 생성하고, 필요에 따라 필요한 파일에 내용을 채워넣는다.

### 디렉토리 분리 원칙
각 도메인 디렉토리는 데이터 정합성을 함께 관리해야 하는 테이블 묶음을 소유한다. 소유한 데이터를 생성·변경·삭제할 때 필요한 테이블 조회, 상태 검증, 연쇄 변경, 트랜잭션 처리는 해당 디렉토리 안에서 완결한다.

| A를 변경할 때 B에 필요한 일 | Agent 판단 |
|---|---|
| A와 B를 함께 기록하고, 하나라도 실패하면 둘 다 롤백해야 한다 | 같은 디렉토리 |
| A를 삭제하거나 상태를 바꾸면 B도 반드시 정리하거나 변경해야 한다 | 같은 디렉토리 |
| A의 변경을 허용할지 결정하려면 B의 현재 상태를 같은 트랜잭션에서 검증해야 한다 | 같은 디렉토리를 우선 |
| 이미 전달받은 B의 식별자를 A에 기록하며, B의 상태 조회나 변경은 필요 없다 | 별도 디렉토리 가능 |


## 현재 코드의 의존 관계

```mermaid
flowchart TD
    APP["app.py"]

    subgraph ACC["routes/accounts/"]
        ROUTER["router.py<br/>account_router 객체 생성"]
        CRUD["crud.py<br/>엔드포인트 11개 정의"]
        SCHEMAS["schemas.py<br/>요청·응답 스키마"]
        MODEL["model.py<br/>ORM 모델"]
    end

    DB["database.py"]
    CONFIG["core/configs.py"]

    APP -->|"account_router를 가져와 include_router 호출"| ROUTER
    CRUD -->|"같은 account_router에 데코레이터로 경로 등록"| ROUTER
    CRUD --> SCHEMAS
    CRUD --> MODEL
    CRUD --> DB
    CRUD --> CONFIG
```

