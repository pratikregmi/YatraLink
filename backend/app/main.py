from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.adapters.http.api_router import router as api_router
from app.features.auth.dependencies import require_admin
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title='YatraOne API',
    version='0.115.0',
    description='API for YatraOne project setup.',
)

# In development, any localhost / 127.0.0.1 port is allowed so a frontend that starts
# on a different Vite port still works. Elsewhere only BACKEND_CORS_ORIGINS is allowed.
LOCAL_DEV_ORIGIN_REGEX = r'^http://(localhost|127\.0\.0\.1)(:\d+)?$'

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.backend_cors_origins,
    allow_origin_regex=LOCAL_DEV_ORIGIN_REGEX if settings.environment.lower() == 'development' else None,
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
