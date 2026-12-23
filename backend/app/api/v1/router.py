from fastapi import APIRouter

from app.features.blogs.router import admin_router as blogs_admin_router, router as blogs_router
from app.features.explore.router import router as explore_router
from app.features.rides.router import router as rides_router
from app.features.stays.router import router as stays_router

from app.api.v1.endpoints import admin as admin_endpoint, auth as auth_endpoint, bookings as bookings_endpoint, providers as providers_endpoint

router = APIRouter()
router.include_router(auth_endpoint.router, prefix='/auth', tags=['auth'])
router.include_router(providers_endpoint.router, prefix='/providers', tags=['providers'])
router.include_router(bookings_endpoint.router, prefix='/bookings', tags=['bookings'])
router.include_router(admin_endpoint.router, prefix='/admin', tags=['admin'])
router.include_router(explore_router, prefix='/explore', tags=['explore'])
router.include_router(blogs_router, prefix='/blogs', tags=['blogs'])
router.include_router(blogs_admin_router, prefix='/admin/blogs', tags=['admin'])
router.include_router(rides_router, prefix='/rides', tags=['rides'])
router.include_router(stays_router, prefix='/stays', tags=['stays'])
