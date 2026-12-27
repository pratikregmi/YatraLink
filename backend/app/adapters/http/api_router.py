"""HTTP inbound adapter: every feature router mounted under the API prefix."""

from fastapi import APIRouter

from app.features.admin import router as admin_endpoint
from app.features.auth import router as auth_endpoint
from app.features.blogs.router import admin_router as blogs_admin_router, router as blogs_router
from app.features.bookings import router as bookings_endpoint
from app.features.cultures.router import router as cultures_router
from app.features.engagement.router import admin_router as engagement_admin_router, router as engagement_router
from app.features.experiences.router import admin_router as experiences_admin_router, router as experiences_router
from app.features.explore.router import router as explore_router
from app.features.messages.router import admin_router as messages_admin_router, router as messages_router
from app.features.providers import router as providers_endpoint
from app.features.rentals.router import admin_router as rentals_admin_router, router as rentals_router
from app.features.rides.router import router as rides_router
from app.features.stays.router import router as stays_router
from app.features.travel_info.router import router as travel_info_router
from app.features.trips.router import router as trips_router

router = APIRouter()
router.include_router(auth_endpoint.router, prefix='/auth', tags=['auth'])
router.include_router(providers_endpoint.router, prefix='/providers', tags=['providers'])
router.include_router(bookings_endpoint.router, prefix='/bookings', tags=['bookings'])
router.include_router(admin_endpoint.router, prefix='/admin', tags=['admin'])
router.include_router(explore_router, prefix='/explore', tags=['explore'])
router.include_router(blogs_router, prefix='/blogs', tags=['blogs'])
router.include_router(engagement_router, prefix='/blogs', tags=['blogs'])
router.include_router(blogs_admin_router, prefix='/admin/blogs', tags=['admin'])
router.include_router(rides_router, prefix='/rides', tags=['rides'])
router.include_router(cultures_router, prefix='/cultures', tags=['cultures'])
router.include_router(stays_router, prefix='/stays', tags=['stays'])
router.include_router(trips_router, prefix='/plans', tags=['plans'])
router.include_router(travel_info_router, prefix='/travel-info', tags=['travel-info'])
router.include_router(rentals_router, prefix='/rentals', tags=['rentals'])
router.include_router(rentals_admin_router, prefix='/admin/rentals', tags=['admin'])
router.include_router(engagement_admin_router, prefix='/admin/stories', tags=['admin'])
router.include_router(messages_router, prefix='/messages', tags=['messages'])
router.include_router(messages_admin_router, prefix='/admin/messages', tags=['admin'])
router.include_router(experiences_router, prefix='/experiences', tags=['experiences'])
router.include_router(experiences_admin_router, prefix='/admin/experiences', tags=['admin'])
