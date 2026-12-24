"""Composition for the admin feature."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.adapters.persistence.database import get_db
from app.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.features.admin.repository import AdminReportRepository, AuditLogRepository
from app.features.admin.service import AdminService
from app.features.auth.repository import UserRepository
from app.features.auth.wiring import build_auth_service


def build_admin_service(db: Session) -> AdminService:
    return AdminService(
        uow=SqlAlchemyUnitOfWork(db),
        users=UserRepository(db),
        audit_logs=AuditLogRepository(db),
        reports=AdminReportRepository(db),
        auth=build_auth_service(db),
    )


def get_admin_service(db: Session = Depends(get_db)) -> AdminService:
    return build_admin_service(db)
