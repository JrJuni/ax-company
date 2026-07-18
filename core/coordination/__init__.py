"""Typed contracts for company-agent coordination boundaries."""

from .contracts import (
    ActorIdentity,
    ActorRole,
    Authority,
    AuthorizationError,
    CommandEnvelope,
    ContractError,
    ResultEnvelope,
    ResultStatus,
    is_authorized,
)

__all__ = [
    "ActorIdentity",
    "ActorRole",
    "Authority",
    "AuthorizationError",
    "CommandEnvelope",
    "ContractError",
    "ResultEnvelope",
    "ResultStatus",
    "is_authorized",
]
