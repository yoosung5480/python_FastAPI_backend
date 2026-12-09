## PostgreSQL

1. `brew install postgresql`        : postgresql 설치
2. `brew services start postgresql` : postgresql 시작
3. `uv add "psycopg[binary]"`       : uv 패키지 설치


## DBeaver
- 테이블 전체 관리 및 조회는 별도의 어플리케이션으로 하자.
- DBeaver로 하기.

### SQLAlchemy와 psycopg
- psycopg : 파이썬에서 PostgreSQL에 실제로 접속하는 드라이버
- SQLAlchemy : 그 드라이버를 이용해 연결을 관리하고 SQL을 실행하는 라이브러리

튜토리얼을 따를겸, 파이썬 기반 백엔드라서 일단 이걸로 선정

### postgresql 명령어 모음
| 명령어 | 기능 |
|---|---|
| `brew list --versions postgresql@19` | 설치 버전 확인 |
| `brew services list` | 전체 서비스 실행 상태 확인 |
| `brew services info postgresql@19` | 서비스 상세 정보 |
| `brew services start postgresql@19` | 실행 및 자동 실행 등록 |
| `brew services stop postgresql@19` | 종료 및 자동 실행 해제 |
| `brew services restart postgresql@19` | 서버 재시작 |
| `brew services run postgresql@19` | 자동 실행 등록 없이 실행 |
| `brew uninstall postgresql@19` | 소프트웨어 제거 |
| `psql --version` | CLI 버전 확인 |
| `pg_isready` | DB 서버 연결 가능 여부 확인 |
| `psql -d postgres` | 기본 데이터베이스 접속 |


## PostgreSQL을 구축하는 4가지 방법

| 구축 방식       | PostgreSQL 실행 위치    | 특징             |
| ----------- | ------------------- | -------------- |
| 로컬 설치       | 내 MacBook           | 개발 및 학습용       |
| Docker      | 내 컴퓨터 또는 원격 서버      | 환경 재현 및 배포에 유리 |
| 원격 서버 직접 설치 | 임대한 서버 또는 자체 서버     | 직접 운영 및 관리     |
| Managed DB  | AWS RDS, Supabase 등 | 업체가 DB 서버를 관리  |




### **① PostgreSQL 서버 실행**

- 설치된 PostgreSQL 버전을 확인
```
brew list --versions | grep postgresql
```

```
# postgresql@19가 설치된 경우
brew services start postgresql@19

# 실행 상태 확인
brew services list
```

### **② PostgreSQL 서버에 접속**

```
psql -d postgres
```


### 알아두면 좋은 생태계

| 기술                 | 역할                           |
| ------------------ | ---------------------------- |
| PostgreSQL         | 데이터베이스 서버                    |
| psql               | CLI 기반 DB 관리 도구              |
| pgAdmin / DBeaver  | GUI 기반 DB 관리 도구              |
| psycopg            | Python과 PostgreSQL 간 통신 드라이버 |
| SQLAlchemy         | Python ORM 및 SQL 도구          |
| Alembic            | 데이터베이스 스키마 변경 이력 관리          |
| Supabase / AWS RDS | 클라우드 DB 서비스                  |









---

## postgresql 실행
`brew services start postgresql`


## 현재 실행중인 서비스 조회
`brew services list`
```
(base) yujin@yujinui-MacBookAir ~ % brew services list        
Name          Status  User  File
emacs         none          
mariadb       none          
postgresql@19 started yujin ~/Library/LaunchAgents/sh.brew.postgresql@19.plist
unbound       none          
(base) yujin@yujinui-MacBookAir ~ %   
```


## 1. 상황별로 어떤 DB를 쓰나?

| DB | 현업에서 쓰는 상황 | 장점 | 단점·선택할 때 볼 점 |
|---|---|---|---|
| **PostgreSQL** · 관계형 | 회원·주문·결제를 연결하고, 주문별 결제 내역이나 월별 매출도 SQL로 조회하는 서비스 | 외래 키와 트랜잭션으로 데이터 간 규칙을 지킬 수 있어요. 구조가 유동적인 일부 속성은 `JSONB`에 담을 수도 있어요. | 직접 운영하면 연결 수, 인덱스, 백업을 관리해야 해요. 데이터를 수정·삭제하면서 생기는 이전 행 버전을 정리하는 방식도 알아야 해요. [공식 문서](https://www.postgresql.org/about/) |
| **MySQL** · 관계형 | 쇼핑몰의 상품·주문·재고 API, 이미 MySQL 운영 경험과 도구가 갖춰진 팀 | 기본 저장 엔진인 InnoDB가 트랜잭션, 외래 키, 행 단위 잠금을 지원해요. 여러 고객이 동시에 주문하는 서비스에 잘 맞아요. | 동시에 재고나 주문을 갱신하면 잠금 대기와 교착 상태가 생길 수 있어요. 트랜잭션 범위와 재시도 방법을 설계해야 해요. PostgreSQL에서도 고려할 문제예요. [공식 문서](https://dev.mysql.com/doc/refman/8.4/en/innodb-introduction.html) |
| **SQL Server** · 관계형 | .NET 업무 시스템을 기존 SQL Server 데이터와 연동하는 사내 서비스 | C#의 EF Core, Microsoft의 드라이버와 관리 도구를 함께 쓰기 편해요. Python이나 Java 서비스에서도 같은 DB에 접속할 수 있어요. | 운영에 필요한 기능과 자원 한도가 에디션마다 달라서 도입할 때 라이선스와 함께 확인해야 해요. [연결 도구](https://learn.microsoft.com/en-us/sql/connect/) · [에디션 비교](https://learn.microsoft.com/en-us/sql/sql-server/editions-and-components-of-sql-server-2022) |
| **SQLite** · 파일 기반 관계형 | 모바일 앱의 오프라인 기록, 데스크톱 앱, 한 기기에서 실행하는 도구 | 별도 DB 서버 없이 파일 하나에 저장하면서 SQL과 트랜잭션을 쓸 수 있어요. | 한 DB 파일에는 한 번에 하나의 쓰기 작업만 진행돼요. 여러 요청이 동시에 오래 쓰는 서비스라면 대기가 생겨요. [공식 사용 가이드](https://www.sqlite.org/whentouse.html) |
| **MongoDB** · 문서형 | 의류에는 사이즈표, 노트북에는 CPU 사양이 있는 식으로 상품별 속성이 다르고, 상세 화면에서 상품 하나를 통째로 읽는 서비스 | 함께 읽는 값을 중첩 문서 하나에 담을 수 있어요. 상품 종류별로 필드 구성이 달라도 자연스러워요. | 같은 값을 여러 문서에 복사하면 변경할 때 모두 맞춰야 해요. 무엇을 한 문서에 넣고 무엇을 참조할지 조회 방식에 맞춰 설계해야 해요. [데이터 모델링 문서](https://www.mongodb.com/docs/manual/data-modeling/) |
| **Redis** · 메모리 기반 키-값 저장소 | 5분 뒤 만료되는 인증번호, 로그인 시도 횟수, 자주 읽는 조회 결과 | 키 하나로 값을 빠르게 찾을 수 있고, 만료 시간을 줄 수 있어 임시 데이터에 잘 맞아요. | 메모리 용량을 고려해야 하고, 재시작 후 복구할 수 있는 범위가 저장 설정에 따라 달라져요. 결제 확정 기록은 관계형 DB에 남기는 구성이 설명하고 운영하기 쉬워요. [영속성 문서](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/) |
| **BigQuery** · 분석용 데이터 웨어하우스 | 수개월 치 결제·방문 기록을 모아 일자별 매출이나 가입 경로별 구매율을 계산하는 분석 업무 | 대량의 데이터를 SQL로 집계할 수 있고, 분석용 서버를 직접 관리할 부담이 작아요. | 주문 한 건을 자주 수정하는 API에는 맞지 않아요. 분석 쿼리는 읽는 데이터 범위에 따라 처리량과 비용이 커질 수 있어요. [서비스 개요](https://docs.cloud.google.com/bigquery/docs/introduction) · [쿼리 설계 가이드](https://docs.cloud.google.com/bigquery/docs/best-practices-performance-compute) |

## 2. 언어별로는 어떻게 연결하나?

**드라이버**는 프로그램이 DB 서버와 통신하게 해주는 라이브러리예요. **ORM**은 그 위에서 테이블과 행을 언어의 클래스나 객체로 다루게 해주는 도구예요. 같은 PostgreSQL에 Python API와 Java 관리 시스템이 각각 자기 언어의 드라이버로 접속할 수도 있어요.

| 언어·환경 | 대표 조합 예시 | 실무에서 쓰는 방식과 장단점 |
|---|---|---|
| **Python · FastAPI** | PostgreSQL + `psycopg`, 또는 SQLAlchemy + `psycopg` | 드라이버로 SQL을 직접 실행하면 쿼리와 커밋 시점이 잘 보여 학습하기 좋아요. ORM을 쓰면 반복적인 저장·조회 코드가 줄고, 복잡한 조회에서는 생성된 SQL을 확인해야 해요. [SQLAlchemy 지원 DB·드라이버](https://docs.sqlalchemy.org/en/20/dialects/) |
| **Java / Kotlin · Spring Boot** | PostgreSQL 또는 MySQL + JDBC 드라이버 + Spring JDBC 또는 Spring Data JPA | Spring JDBC는 개발자가 SQL을 직접 제어하기 좋아요. JPA는 객체 관계를 표현하기 편하지만, 연관 데이터를 읽을 때 SQL이 몇 번 실행되는지 살펴야 해요. [Spring Boot SQL 문서](https://docs.spring.io/spring-boot/reference/data/sql.html) |
| **JavaScript / TypeScript · Node.js** | PostgreSQL + `pg`, 또는 Prisma ORM + PostgreSQL/MySQL | `pg`로 SQL과 트랜잭션을 직접 다룰 수 있어요. Prisma는 스키마를 바탕으로 타입이 있는 조회 코드를 작성하기 편하고, DB 고유 기능을 사용할 때는 지원 범위를 확인해야 해요. [node-postgres](https://node-postgres.com/) · [Prisma 지원 DB](https://www.prisma.io/docs/orm/v7/core-concepts/supported-databases) |
| **C# · ASP.NET Core** | SQL Server + EF Core, 또는 PostgreSQL + Npgsql | C# 모델과 LINQ로 조회를 표현할 수 있어요. DB를 바꾸면 공급자별 타입과 쿼리 변환 차이를 확인해야 해요. [EF Core 공급자](https://learn.microsoft.com/en-us/ef/core/providers/) · [Npgsql](https://www.npgsql.org/) |
| **Go** | `database/sql` + PostgreSQL용 `pgx` 드라이버 또는 MySQL용 `go-sql-driver/mysql` | 언어의 공통 인터페이스로 연결을 관리하면서 SQL을 명시적으로 작성해요. 실행할 쿼리가 잘 보이는 대신 결과 열을 Go 값으로 옮기는 코드를 직접 작성하는 경우가 많아요. [Go SQL 드라이버 목록](https://go.dev/wiki/SQLDrivers) |

## 3. 네 프로젝트에 적용하면

| 기능 | 지금의 선택 | 직접 확인할 동작 |
|---|---|---|
| `test1` 카카오·구글 가입 | PostgreSQL의 `users`, `social_accounts` 테이블 | 같은 카카오 계정으로 가입을 두 번 시도해도 `(제공자, 제공자 계정 ID)` 조합이 한 번만 저장되는가? |
| `test2` 입금 확인 | 같은 PostgreSQL의 `orders`, `payments` 테이블 | 같은 주문에 입금 확인 요청이 두 번 들어와도 `입금 대기 → 입금 완료` 전환은 한 번만 일어나는가? |
| 로컬 → 클라우드 | 로컬과 클라우드에서 같은 PostgreSQL 엔진 사용 | 새 DB에 같은 테이블 구조를 만들고 접속 주소와 계정을 바꿨을 때 동일한 가입·결제 테스트가 통과하는가? |


---

# PostgreSQL 테이블 생성·초기화·일괄 수정

행을 추가할 때는 `INSERT`, 열을 추가할 때는 `ALTER TABLE`, 기존 행의 값을 채울 때는 `UPDATE`를 사용함. 새 열을 추가하면 그 열은 테이블의 모든 행에 생김. 그중 어떤 행에 값을 넣을지는 `WHERE`로 결정함.

## 1. 처음 테이블 구조를 만들 때

현재 계정 모델을 기준으로 `users`를 먼저 생성하고, `users.id`를 참조하는 `user_identities`를 생성함.

```sql
CREATE TABLE public.users (
    id              integer GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    username        varchar UNIQUE,
    email           varchar UNIQUE,
    full_name       varchar,
    disabled        boolean NOT NULL DEFAULT false,
    hashed_password varchar,
    role            varchar(6) NOT NULL DEFAULT 'buyer',

    CONSTRAINT ck_users_role
        CHECK (role IN ('buyer', 'seller', 'admin'))
);

CREATE INDEX ix_users_full_name ON public.users (full_name);
CREATE INDEX ix_users_disabled ON public.users (disabled);

CREATE TABLE public.user_identities (
    user_id integer NOT NULL REFERENCES public.users (id) ON DELETE CASCADE,
    issuer  varchar NOT NULL,
    subject varchar NOT NULL,

    PRIMARY KEY (issuer, subject)
);

CREATE INDEX ix_user_identities_user_id
    ON public.user_identities (user_id);
```

## 2. 테이블 구조가 바뀌었을 때
- 현재상황 : 계정 테이블 관련 DB구조가 바뀌었고, 전부 초기화 하고싶은 상황!

### 2.1. 계정 테이블 두 개의 기존 데이터 전부 지우기

회원, 비밀번호 해시, 외부 로그인 연결을 모두 폐기해도 되는 개발 DB에서 사용함. DBeaver에서 먼저 대상 DB를 확인함.

```sql
SELECT current_database(), current_user;
```

대상이 맞으면 트랜잭션을 열고, 외래 키로 참조하는 테이블부터 삭제함.

```sql
BEGIN;

DELETE FROM public.user_identities;
DELETE FROM public.users;
```

같은 SQL 편집기에서 1번의 생성 SQL을 실행함. 두 테이블이 원하는 구조로 생성됐으면 `COMMIT;`으로 확정함. 오류가 발생했거나 잘못된 DB를 선택했다면 확정 전에 `ROLLBACK;`을 실행함.

### 기존 테이블에 현재 모델의 열과 제약 반영하기
```SQL
ALTER TABLE public.users
    ADD COLUMN IF NOT EXISTS role varchar(6);

ALTER TABLE public.users
    ALTER COLUMN role SET DEFAULT 'buyer',
    ALTER COLUMN role SET NOT NULL;

ALTER TABLE public.users
    DROP CONSTRAINT IF EXISTS ck_users_role;

ALTER TABLE public.users
    ADD CONSTRAINT ck_users_role
    CHECK (role IN ('buyer', 'seller', 'admin'));

-- email에 이미 단독 UNIQUE 제약이나 고유 인덱스가 있다면 이 줄은 생략함.
CREATE UNIQUE INDEX IF NOT EXISTS users_email_key
    ON public.users (email);
```

### 2.2. 기존 행을 유지하면서 새 열을 추가하고 값을 채울 때

예시는 `role` 열을 기준으로 함. 현재 DB 상태에 따라 아래 A, B, C 중 하나를 선택함.

#### A. `role` 열이 없고, 기존 회원 전원에게 `buyer`를 넣을 때

열을 생성하면서 기본값과 허용값을 함께 지정함. 기존 회원 전원의 `role`은 `buyer`가 되고, 이후 추가하는 회원도 역할을 생략하면 `buyer`가 됨.

```sql
ALTER TABLE public.users
ADD COLUMN role varchar(6) NOT NULL DEFAULT 'buyer'
CONSTRAINT ck_users_role CHECK (role IN ('buyer', 'seller', 'admin'));
```

#### B. `role` 열은 있고, 값이 없는 회원만 `buyer`로 채울 때

`WHERE role IS NULL`에 해당하는 행을 전부 수정함. 이미 `seller`나 `admin`인 회원의 역할은 유지됨.

```sql
UPDATE public.users
SET role = 'buyer'
WHERE role IS NULL
RETURNING id, username, role;
```

이후 새 회원에도 기본값을 적용하고 `NULL` 저장을 막으려면 아래 SQL을 실행함. `SET DEFAULT`는 앞으로 추가할 행에 적용되므로, 기존 `NULL`은 위의 `UPDATE`로 먼저 채워야 함.

```sql
ALTER TABLE public.users
    ALTER COLUMN role SET DEFAULT 'buyer',
    ALTER COLUMN role SET NOT NULL;
```

#### C. `role` 열이 있고, 기존 값과 관계없이 전원을 `buyer`로 바꿀 때

`WHERE`를 생략하면 모든 행이 수정됨. 기존 `admin`과 `seller`도 전부 `buyer`가 되어 관리자·판매자 권한이 사라짐. 아래 예시는 결과만 확인한 뒤 되돌리도록 작성함.

```sql
BEGIN;

UPDATE public.users
SET role = 'buyer';

SELECT role, count(*) AS user_count
FROM public.users
GROUP BY role;

ROLLBACK;
```

실제로 전원 변경을 확정할 때만 마지막 `ROLLBACK;`을 `COMMIT;`으로 바꿔 실행함.

| 목적 | 사용할 SQL |
|---|---|
| 새 회원 한 명 추가 | `INSERT INTO public.users ...` |
| 새 열을 만들고 기존 행 전체에 같은 초깃값 적용 | `ALTER TABLE ... ADD COLUMN ... DEFAULT ...` |
| 기존 열에서 값이 없는 행만 채움 | `UPDATE ... SET ... WHERE 열 IS NULL` |
| 기존 값까지 덮어써서 모든 행을 동일하게 변경 | `UPDATE ... SET ...` |