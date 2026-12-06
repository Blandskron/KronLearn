"""Clientes HTTP compartidos para comunicación inter-servicio."""

from kronlearn_shared.http.client import InternalServiceClient, ServiceResult
from kronlearn_shared.http.notifications import send_notification

__all__ = ["InternalServiceClient", "ServiceResult", "send_notification"]
