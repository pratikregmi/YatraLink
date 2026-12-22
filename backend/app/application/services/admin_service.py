"""Administrative business operations."""

from app.application.exceptions import ApplicationError
from app.application.services.auth_service import AuthService
from app.infrastructure.repositories.audit_log_repository import AuditLogRepository
from app.infrastructure.repositories.user_repository import UserRepository
from sqlalchemy import func

from app.models import Booking, Provider, ProviderCategory, ProviderVerification, Review, User, UserRole, VerificationStatus


class AdminService:
    def __init__(self, db):
        self.db = db
        self.users = UserRepository(db)
        self.audit_logs = AuditLogRepository(db)
        self.auth = AuthService(db)

    def list_users(self) -> list[User]:
        return self.users.list_all()

    def create_user(
        self,
        *,
        actor: User,
        full_name: str,
        email: str,
        password: str,
        password_confirmation: str,
        role: UserRole,
        consent_given: bool,
        service_category: ProviderCategory | None,
    ) -> User:
        if role == UserRole.PROVIDER:
            raise ApplicationError(
                'Use a provider profile category instead of the legacy provider role',
                400,
            )
        user = self.auth.create_user(
            full_name=full_name,
            email=email,
            password=password,
            password_confirmation=password_confirmation,
            consent_given=consent_given,
            role=role,
            service_category=service_category,
            created_by_user_id=actor.id,
            commit=False,
        )
        self.audit_logs.add(actor.id, 'user.created', user.id, {'role': role.value})
        self.db.commit()
        return user

    def update_status(self, *, actor: User, user_id: int, is_active: bool) -> User:
        user = self.users.get_by_id(user_id)
        if user is None:
            raise ApplicationError('User not found', 404)
        if user.id == actor.id and not is_active:
            raise ApplicationError('Administrators cannot suspend themselves', 400)
        user.is_active = is_active
        self.audit_logs.add(actor.id, 'user.status_changed', user.id, {'is_active': is_active})
        self.db.commit()
        self.db.refresh(user)
        return user

    def update_role(self, *, actor: User, user_id: int, role: UserRole) -> User:
        user = self.users.get_by_id(user_id)
        if user is None:
            raise ApplicationError('User not found', 404)
        if role == UserRole.PROVIDER:
            raise ApplicationError(
                'Use a provider profile category instead of the legacy provider role',
                400,
            )
        if user.id == actor.id and role != UserRole.ADMIN:
            raise ApplicationError('Administrators cannot remove their own admin role', 400)
        user.role = role
        self.audit_logs.add(actor.id, 'user.role_changed', user.id, {'role': role.value})
        self.db.commit()
        self.db.refresh(user)
        return user

    def overview(self) -> dict[str, object]:
        """Real counts straight from the database for the admin dashboard."""

        def grouped(column) -> dict[str, int]:
            rows = self.db.query(column, func.count()).group_by(column).all()
            return {getattr(key, 'value', str(key)): int(count) for key, count in rows}

        return {
            'users_by_role': grouped(User.role),
            'unverified_emails': self.db.query(func.count(User.id)).filter(User.email_verified_at.is_(None)).scalar() or 0,
            'providers_by_status': grouped(Provider.status),
            'pending_verifications': self.db.query(func.count(ProviderVerification.id))
            .filter(ProviderVerification.status == VerificationStatus.PENDING)
            .scalar()
            or 0,
            'bookings_by_status': grouped(Booking.status),
            'reviews_total': self.db.query(func.count(Review.id)).scalar() or 0,
            'reviews_hidden': self.db.query(func.count(Review.id)).filter(Review.is_hidden.is_(True)).scalar() or 0,
        }

    def list_reviews(self) -> list[Review]:
        return self.db.query(Review).order_by(Review.id.desc()).limit(200).all()

    def list_audit_logs(self) -> list[dict[str, object]]:
        return [
            {
                'id': log.id,
                'actor_user_id': log.actor_user_id,
                'action': log.action,
                'target_user_id': log.target_user_id,
                'details': log.details,
                'created_at': log.created_at,
            }
            for log in self.audit_logs.list_recent()
        ]
