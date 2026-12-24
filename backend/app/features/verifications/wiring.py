"""Composition for the verifications feature."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.adapters.persistence.database import get_db
from app.adapters.persistence.unit_of_work import SqlAlchemyUnitOfWork
from app.features.admin.repository import AuditLogRepository
from app.features.providers.repository import ProviderRepository
from app.features.verifications.repository import VerificationRepository
from app.features.verifications.service import VerificationService


def build_verification_service(db: Session) -> VerificationService:
    return VerificationService(
        uow=SqlAlchemyUnitOfWork(db),
        providers=ProviderRepository(db),
        verifications=VerificationRepository(db),
        audit_logs=AuditLogRepository(db),
    )


def get_verification_service(db: Session = Depends(get_db)) -> VerificationService:
    return build_verification_service(db)
