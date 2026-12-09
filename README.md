# FastAPI 백엔드 기본 구조

회원가입과 로그인을 직접 만들어 보면서, 다음 기능을 어디에 추가할지 정리한 프로젝트다. 첫 기능은 `routes/accounts/`에 모았다. 계정을 만드는 방법은 두 가지다. 아이디와 비밀번호로 가입하거나, Google에서 확인한 계정으로 처음 로그인할 수 있다. 두 경우 모두 가입이 끝나면 같은 `users` 테이블에 회원 한 명이 생긴다.

새 기능을 추가할 때는 어떤 데이터를 함께 저장하고 취소해야 하는지부터 본다. 예를 들어 Google 회원만 저장되고 그 회원의 Google 계정 정보가 빠지면 다음 로그인 때 같은 사람을 찾을 수 없다. 그래서 회원 테이블과 계정 연결 테이블을 한 디렉토리에서 관리한다. 폴더를 나누는 규칙과 각 파일의 역할은 [아키텍처 문서](ARCHITECTURE.md)에 있다.

## 지금 실행하면

현재 `app.py`는 시작할 때 `routes/<기능>/router.py`에서 `router`를 찾는다. 계정 라우터는 `routes/accounts/crud.py`에 있고 `router.py`는 없어, 지금 상태로 실행하면 `ModuleNotFoundError: No module named 'routes.accounts.router'`에서 멈춘다. 아키텍처 문서와 앱이 기대하는 진입점을 하나로 맞춰야 한다.

회원 관리 API에는 관리자 권한 검사도 연결돼 있지 않다. 라우터만 연결해 서버를 공개하면 로그인 없이 회원 정보를 조회하거나 수정·삭제할 수 있다. 각 경로에 실제로 적용된 인증 조건은 [계정 API 명세](routes/accounts/README.md)에 적었다.

## 가입할 때와 로그인할 때

회원가입은 계정을 한 번 만드는 일이다. 비밀번호 로그인은 이미 만들어진 계정의 주인인지 확인하는 일이다. 아래에서 `POST`는 브라우저가 서버로 데이터를 보내는 요청이고, `GET`은 데이터를 읽는 요청이다.

```mermaid
sequenceDiagram
    actor B as 브라우저
    participant A as FastAPI 서버
    participant D as 회원 DB
    B->>A: POST /signup (아이디, 이메일, 비밀번호)
    A->>A: 비밀번호에 무작위 salt를 더해 해시 계산
    A->>D: 회원 정보와 비밀번호 해시 저장
    A-->>B: 201 가입한 회원 정보
    B->>A: POST /token (아이디, 비밀번호)
    A->>D: 아이디로 회원과 저장된 해시 조회
    A->>A: 입력한 비밀번호를 저장된 해시와 대조
    alt 비밀번호 일치
        A-->>B: 회원 ID와 만료 시각을 담은 서비스 토큰
        B->>A: GET /users/me/ (서비스 토큰)
        A->>A: 서명과 만료 시각 검사
        A->>D: 회원 ID로 계정과 활성 상태 확인
        A-->>B: 활성 회원이면 내 정보 반환
    else 인증 실패
        A-->>B: 401 로그인 실패
    end
```

## Google로 로그인할 때

브라우저가 Google에서 받은 **ID 토큰**은 Google이 누구를 확인했는지 알려 준다. 우리 서버가 발급하는 **서비스 토큰**은 이후 우리 API를 호출할 때 쓴다. 브라우저가 Google 비밀번호를 우리 서버로 보내는 단계는 없다.

```mermaid
sequenceDiagram
    actor B as 브라우저
    participant G as Google
    participant A as FastAPI 서버
    participant D as 회원 DB
    B->>G: Google 계정으로 로그인
    G-->>B: Google ID 토큰
    B->>A: POST /auth/google (ID 토큰)
    A->>A: Google 서명과 발급자, 만료 시각, 앱 ID 검사
    A->>D: Google 계정 고유 번호로 연결 조회
    alt 연결된 계정
        D-->>A: 연결된 회원 ID
    else 첫 로그인
        A->>A: Google이 확인한 이메일인지 검사
        A->>D: 회원과 Google 연결 정보를 한 번에 저장
    end
    A-->>B: 성공하면 서비스 토큰 발급
```

이미 비밀번호로 가입한 회원과 이메일이 같으면 서버는 `409`를 돌려준다. 이메일이 같다는 이유로 두 계정을 합치지는 않는다.

## 공부하면서 짚어 볼 세 가지

- **서버는 비밀번호를 어떻게 맞춰 볼까?** 가입할 때 비밀번호마다 무작위 값인 salt를 만들어 함께 해시를 계산한다. 로그인할 때는 저장된 salt와 계산 조건을 다시 써서 입력값을 확인한다. 덕분에 두 사람이 같은 비밀번호를 써도 DB에 저장되는 문자열은 달라진다. [해시 검증 실습](etc/공부내용/해시_검증함수_공부.ipynb)
- **토큰만 보내도 누구인지 어떻게 알까?** 서비스 JWT에서 `sub`는 회원 번호를 문자열로 담는다. 예를 들어 `"42"`이면 서버는 서명을 확인한 뒤 DB에서 42번 회원을 찾는다. `iat`는 발급 시각, `exp`는 만료 시각이다. 서버가 요청마다 만료를 검사하므로 기한이 지나면 다시 로그인해야 한다. [JWT 실습](etc/jwt_study.ipynb)
- **Google 계정은 어디에 저장할까?** 우리 서비스의 회원 번호는 `users.id`에, Google이 부여한 계정 번호는 `user_identities.subject`에 저장한다. `user_identities.user_id`는 두 레코드를 잇는 외래 키다. 두 테이블을 한 트랜잭션으로 저장하면 연결에 실패했을 때 회원 생성도 함께 취소할 수 있다. [DB 공부 노트와 테이블 정의](etc/공부내용/DB.md)

## 로컬 실행 준비

1. Python 3.15 이상, uv, PostgreSQL을 준비한다. 프로젝트 루트에서 `uv sync --locked`로 의존성을 설치한다.
2. 로컬 DB에 `users`와 `user_identities`를 만든다. 빈 DB용 SQL은 [DB 공부 노트의 ‘처음 테이블 구조를 만들 때’](etc/공부내용/DB.md#1-처음-테이블-구조를-만들-때)에 있다.
3. 루트의 `.env`에 DB 연결 주소 `DATABASE_URL`, 서명용 비밀값 `SECRET_KEY`, 알고리즘 `ALGORITHM`(예: `HS256`), 토큰 유효 시간 `ACCESS_TOKEN_EXPIRE_MINUTES`(분)를 설정한다. Google 로그인에는 `GOOGLE_CLIENT_ID`도 필요하다. 브라우저 테스트 페이지에 지정한 클라이언트 ID와 서버 설정이 같아야 한다.

라우터 진입점이 맞춰진 뒤에는 아래 명령으로 개발 서버를 실행한다. `ENABLE_API_DOCS=1`을 실행 환경에 주면 [Swagger UI](http://127.0.0.1:8080/docs)와 [Google 로그인 테스트 페이지](http://127.0.0.1:8080/google-test)를 열 수 있다.

```bash
ENABLE_API_DOCS=1 uv run uvicorn app:app --port 8080 --reload
```
