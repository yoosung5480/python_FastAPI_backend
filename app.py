
from fastapi import FastAPI, APIRouter
from pathlib import Path
from fastapi.responses import FileResponse

import os
from importlib import import_module


docs_enabled = os.getenv("ENABLE_API_DOCS") == "1"
app = FastAPI(openapi_url="/openapi.json" if docs_enabled else None)

routes_dir = Path(__file__).resolve().parent / "routes"

for domain_dir in sorted(routes_dir.iterdir()):
    # routes/ 바로 아래의 공개 디렉토리를 도메인으로 취급합니다.
    # __pycache__, 숨김 디렉토리, 일반 파일은 제외합니다.
    if not domain_dir.is_dir() or domain_dir.name.startswith(("_", ".")):
        continue

    module_name = f"routes.{domain_dir.name}.router"
    module = import_module(module_name)
    router = getattr(module, "router", None)

    if not isinstance(router, APIRouter):
        raise TypeError(f"{module_name}에 'router = APIRouter(...)'가 필요합니다.")

    app.include_router(router=router)

# app = FastAPI()
# app.include_router(router=router)

if docs_enabled:
    @app.get("/google-test", include_in_schema=False)
    def google_test_page():
        return FileResponse(Path(__file__).with_name("google-test.html"))



# uv run uvicorn app:app --port 8080 --reload
# http://127.0.0.1:8080/docs

## api 확인용 docs 여는 방향으로
# ENABLE_API_DOCS=1 uv run uvicorn app:app --port 8080 --reload

# directory.mkdir(parents=True, exist_ok=True)