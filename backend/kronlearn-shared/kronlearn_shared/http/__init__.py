"""Clientes HTTP compartidos para comunicación inter-servicio."""

from kronlearn_shared.http.client import InternalServiceClient, ServiceResult

__all__ = ["InternalServiceClient", "ServiceResult"]
