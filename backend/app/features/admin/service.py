"""Administrative use cases. Framework-free: everything comes in through ports."""

from app.core.errors import ApplicationError
from app.core.ports import UnitOfWork
from app.domain.models import ProviderCategory, Review, User, UserRole
from app.features.admin.ports import AdminReports, AuditLog
from app.features.auth.ports import Users
from app.features.auth.service import AuthService


class AdminService:
    def __init__(self, *, uow: UnitOfWork, users: Users, audit_logs: AuditLog, reports: AdminReports, auth: AuthService):
        self.uow = uow
        self.users = users
        self.audit_logs = audit_logs
        self.reports = reports
        self.auth = auth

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
        self.uow.commit()
        return user

    def update_status(self, *, actor: User, user_id: int, is_active: bool) -> User:
        user = self.users.get_by_id(user_id)
        if user is None:
            raise ApplicationError('User not found', 404)
        if user.id == actor.id and not is_active:
            raise ApplicationError('Administrators cannot suspend themselves', 400)
        user.is_active = is_active
        self.audit_logs.add(actor.id, 'user.status_changed', user.id, {'is_active': is_active})
        self.uow.commit()
        self.uow.refresh(user)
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
        self.uow.commit()
        self.uow.refresh(user)
        return user

    def overview(self) -> dict[str, object]:
        """Real counts from stored records for the admin dashboard."""
        return self.reports.overview()

    def list_reviews(self) -> list[Review]:
        return self.reports.latest_reviews(200)

    def list_audit_logs(self) -> list[dict[str, object]]:
        return [
            {
                'id': log.id,
                'actor_user_id': log.actor_user_id,
                'actor_name': log.actor.full_name if log.actor is not None else None,
                'action': log.action,
                'target_user_id': log.target_user_id,
                'target_name': log.target.full_name if log.target is not None else None,
                'details': log.details,
                'created_at': log.created_at,
            }
            for log in self.audit_logs.list_recent()
        ]
