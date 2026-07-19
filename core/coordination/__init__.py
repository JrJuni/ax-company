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
from .registry import (
    MAX_TASK_RETRIES,
    CaseState,
    CoordinationRegistry,
    DeadlineError,
    DuplicateRecordError,
    InvalidTransitionError,
    RecordNotFoundError,
    RegistryError,
    RetryLimitError,
    TaskState,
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
    "MAX_TASK_RETRIES",
    "CaseState",
    "CoordinationRegistry",
    "DeadlineError",
    "DuplicateRecordError",
    "InvalidTransitionError",
    "RecordNotFoundError",
    "RegistryError",
    "RetryLimitError",
    "TaskState",
]
