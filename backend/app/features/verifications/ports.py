"""Ports of the verifications feature. Trust levels come only from these approved records."""

from typing import Protocol

from app.domain.models import ProviderVerification, VerificationType


class Verifications(Protocol):
    def list_for_provider(self, provider_id: int) -> list[ProviderVerification]: ...

    def list_for_providers(self, provider_ids: list[int]) -> dict[int, list[ProviderVerification]]: ...

    def approved_counts(self, provider_ids: list[int]) -> dict[int, int]: ...

    def get(self, verification_id: int) -> ProviderVerification | None: ...

    def get_by_type(self, provider_id: int, verification_type: VerificationType) -> ProviderVerification | None: ...
