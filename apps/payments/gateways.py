"""Pluggable payment-gateway abstraction.

Adding a new provider (bKash, Nagad, SSLCommerz) later means:
    1. Subclass ``BaseGateway`` and implement ``initiate`` / ``verify``.
    2. Register it in ``GATEWAY_REGISTRY``.
No changes to models, orders, or enrollment code are required.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from .models import PaymentMethod, PaymentStatus


@dataclass
class GatewayResult:
    success: bool
    status: str
    message: str = ""
    redirect_url: str | None = None
    reference: str = ""


class BaseGateway(ABC):
    """Interface every payment gateway must implement."""

    code: str = ""
    label: str = ""
    #: whether the gateway settles instantly (True) or needs admin/webhook review
    is_automatic: bool = False

    @abstractmethod
    def initiate(self, payment) -> GatewayResult:
        """Start a payment. Return a redirect URL for hosted gateways."""

    @abstractmethod
    def verify(self, payment, **kwargs) -> GatewayResult:
        """Verify/settle a payment (webhook, callback or manual approval)."""


class ManualGateway(BaseGateway):
    """Offline/manual payment — student submits proof, admin approves."""

    code = PaymentMethod.MANUAL
    label = "Manual / Offline (bKash·Nagad send money)"
    is_automatic = False

    def initiate(self, payment) -> GatewayResult:
        # Nothing to do online — waits for admin verification.
        return GatewayResult(
            success=True,
            status=PaymentStatus.PENDING,
            message="Payment recorded. Awaiting admin verification.",
        )

    def verify(self, payment, approve: bool = True, **kwargs) -> GatewayResult:
        status = PaymentStatus.APPROVED if approve else PaymentStatus.REJECTED
        return GatewayResult(success=approve, status=status, message="Reviewed by admin.")


# --- Registry --------------------------------------------------------------
GATEWAY_REGISTRY: dict[str, BaseGateway] = {
    ManualGateway.code: ManualGateway(),
    # Future providers register here, e.g.:
    # BkashGateway.code: BkashGateway(),
    # NagadGateway.code: NagadGateway(),
    # SslcommerzGateway.code: SslcommerzGateway(),
}


def get_gateway(code: str) -> BaseGateway:
    return GATEWAY_REGISTRY.get(code, GATEWAY_REGISTRY[PaymentMethod.MANUAL])
