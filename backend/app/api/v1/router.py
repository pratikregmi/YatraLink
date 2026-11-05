from fastapi import APIRouter

from app.api.v1.endpoints import admin as admin_endpoint, auth as auth_endpoint, bookings as bookings_endpoint, providers as providers_endpoint

router = APIRouter()
router.include_router(auth_endpoint.router, prefix='/auth', tags=['auth'])
router.include_router(providers_endpoint.router, prefix='/providers', tags=['providers'])
router.include_router(bookings_endpoint.router, prefix='/bookings', tags=['bookings'])
router.include_router(admin_endpoint.router, prefix='/admin', tags=['admin'])
