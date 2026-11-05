from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import router as api_router
from app.api.v1.endpoints.auth import require_admin
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title='YatraOne API',
    version='0.115.0',
    description='API for YatraOne project setup.',
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.backend_cors_origins,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get(f'{settings.api_v1_prefix}/health')
def health_check() -> dict[str, str]:
    return {
        'status': 'ok',
        'service': settings.app_name,
    }


@app.get(f'{settings.api_v1_prefix}/admin/health')
def admin_health_check(current_admin=Depends(require_admin)) -> dict[str, str]:
    return {
        'status': 'ok',
        'service': settings.app_name,
        'admin': current_admin.email,
    }
