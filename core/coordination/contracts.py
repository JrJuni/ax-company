"""Side-effect-free coordination contracts and authority checks."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class ContractError(ValueError):
    """Raised when a coordination contract is structurally invalid."""


class AuthorizationError(PermissionError):
    """Raised when an actor is not allowed to send an envelope."""


class ActorRole(str, Enum):
    OWNER = "owner"
    CHIEF_OF_STAFF = "chief_of_staff"
    DOMAIN_AGENT = "domain_agent"
    AUDITOR = "auditor"
    EXTERNAL_SURFACE = "external_surface"
    EXTERNAL_USER = "external_user"
    OBSERVER = "observer"


class Authority(str, Enum):
    REQUEST_WORK = "request_work"
    DISPATCH_TASK = "dispatch_task"
    RETURN_TASK_RESULT = "return_task_result"
    REQUEST_OWNER_DECISION = "request_owner_decision"
    RESPOND_OWNER_DECISION = "respond_owner_decision"
    REQUEST_AUDIT = "request_audit"
    RETURN_AUDIT_RESULT = "return_audit_result"
    ESCALATE = "escalate"
    RELAY_RESULT = "relay_result"


class ResultStatus(str, Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    ESCALATED = "escalated"


COMMAND_AUTHORITIES = frozenset(
    {
        Authority.REQUEST_WORK,
        Authority.DISPATCH_TASK,
        Authority.REQUEST_OWNER_DECISION,
        Authority.RESPOND_OWNER_DECISION,
        Authority.REQUEST_AUDIT,
        Authority.ESCALATE,
    }
)
RESULT_AUTHORITIES = frozenset(
    {
        Authority.RETURN_TASK_RESULT,
        Authority.RETURN_AUDIT_RESULT,
        Authority.RELAY_RESULT,
    }
)

_ALLOWED_ROUTES = frozenset(
    {
        (ActorRole.OWNER, Authority.REQUEST_WORK, ActorRole.CHIEF_OF_STAFF),
        (
            ActorRole.OWNER,
            Authority.RESPOND_OWNER_DECISION,
            ActorRole.CHIEF_OF_STAFF,
        ),
        (
            ActorRole.CHIEF_OF_STAFF,
            Authority.DISPATCH_TASK,
            ActorRole.DOMAIN_AGENT,
        ),
        (
            ActorRole.CHIEF_OF_STAFF,
            Authority.REQUEST_OWNER_DECISION,
            ActorRole.OWNER,
        ),
        (
            ActorRole.CHIEF_OF_STAFF,
            Authority.REQUEST_AUDIT,
            ActorRole.AUDITOR,
        ),
        (
            ActorRole.CHIEF_OF_STAFF,
            Authority.RELAY_RESULT,
            ActorRole.OWNER,
        ),
        (
            ActorRole.CHIEF_OF_STAFF,
            Authority.RELAY_RESULT,
            ActorRole.DOMAIN_AGENT,
        ),
        (
            ActorRole.CHIEF_OF_STAFF,
            Authority.RELAY_RESULT,
            ActorRole.AUDITOR,
        ),
        (
            ActorRole.CHIEF_OF_STAFF,
            Authority.RELAY_RESULT,
            ActorRole.EXTERNAL_SURFACE,
        ),
        (
            ActorRole.DOMAIN_AGENT,
            Authority.RETURN_TASK_RESULT,
            ActorRole.CHIEF_OF_STAFF,
        ),
        (
            ActorRole.DOMAIN_AGENT,
            Authority.ESCALATE,
            ActorRole.CHIEF_OF_STAFF,
        ),
        (
            ActorRole.AUDITOR,
            Authority.RETURN_AUDIT_RESULT,
            ActorRole.CHIEF_OF_STAFF,
        ),
        (
            ActorRole.AUDITOR,
            Authority.ESCALATE,
            ActorRole.CHIEF_OF_STAFF,
        ),
        (
            ActorRole.EXTERNAL_SURFACE,
            Authority.REQUEST_WORK,
            ActorRole.CHIEF_OF_STAFF,
        ),
        (
            ActorRole.EXTERNAL_SURFACE,
            Authority.ESCALATE,
            ActorRole.CHIEF_OF_STAFF,
        ),
    }
)


def _required_text(label: str, value: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ContractError(f"{label} must be a non-empty string")
    if any(character.isspace() and character not in {" "} for character in value):
        raise ContractError(f"{label} must not contain control whitespace")


def _optional_text(label: str, value: str | None) -> None:
    if value is not None:
        _required_text(label, value)


@dataclass(frozen=True, slots=True)
class ActorIdentity:
    actor_id: str
    role: ActorRole

    def __post_init__(self) -> None:
        _required_text("actor_id", self.actor_id)
        if not isinstance(self.role, ActorRole):
            raise ContractError("role must be an ActorRole")

    def to_dict(self) -> dict[str, str]:
        return {"actor_id": self.actor_id, "role": self.role.value}


def is_authorized(
    sender: ActorIdentity,
    authority: Authority,
    recipient: ActorIdentity,
) -> bool:
    """Return whether the role-to-role route is allowed for the authority."""

    if not isinstance(authority, Authority):
        return False
    return (sender.role, authority, recipient.role) in _ALLOWED_ROUTES


def _require_authorized(
    sender: ActorIdentity,
    authority: Authority,
    recipient: ActorIdentity,
) -> None:
    if not is_authorized(sender, authority, recipient):
        raise AuthorizationError(
            f"{sender.role.value} cannot use {authority.value} "
            f"toward {recipient.role.value}"
        )


@dataclass(frozen=True, slots=True)
class CommandEnvelope:
    case_id: str
    task_id: str
    sender: ActorIdentity
    recipient: ActorIdentity
    action: str
    authority: Authority
    reply_expected: bool
    correlation_target: str
    payload_reference: str | None = None

    def __post_init__(self) -> None:
        _required_text("case_id", self.case_id)
        _required_text("task_id", self.task_id)
        _required_text("action", self.action)
        _required_text("correlation_target", self.correlation_target)
        _optional_text("payload_reference", self.payload_reference)
        if not isinstance(self.sender, ActorIdentity):
            raise ContractError("sender must be an ActorIdentity")
        if not isinstance(self.recipient, ActorIdentity):
            raise ContractError("recipient must be an ActorIdentity")
        if self.authority not in COMMAND_AUTHORITIES:
            raise ContractError("authority is not valid for a command")
        if not isinstance(self.reply_expected, bool):
            raise ContractError("reply_expected must be a boolean")
        _require_authorized(self.sender, self.authority, self.recipient)

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "task_id": self.task_id,
            "sender": self.sender.to_dict(),
            "recipient": self.recipient.to_dict(),
            "action": self.action,
            "authority": self.authority.value,
            "reply_expected": self.reply_expected,
            "correlation_target": self.correlation_target,
            "payload_reference": self.payload_reference,
        }


@dataclass(frozen=True, slots=True)
class ResultEnvelope:
    case_id: str
    task_id: str
    sender: ActorIdentity
    recipient: ActorIdentity
    action: str
    authority: Authority
    status: ResultStatus
    correlation_target: str
    output_reference: str | None = None
    error_code: str | None = None

    def __post_init__(self) -> None:
        _required_text("case_id", self.case_id)
        _required_text("task_id", self.task_id)
        _required_text("action", self.action)
        _required_text("correlation_target", self.correlation_target)
        _optional_text("output_reference", self.output_reference)
        _optional_text("error_code", self.error_code)
        if not isinstance(self.sender, ActorIdentity):
            raise ContractError("sender must be an ActorIdentity")
        if not isinstance(self.recipient, ActorIdentity):
            raise ContractError("recipient must be an ActorIdentity")
        if self.authority not in RESULT_AUTHORITIES:
            raise ContractError("authority is not valid for a result")
        if not isinstance(self.status, ResultStatus):
            raise ContractError("status must be a ResultStatus")
        if self.status is ResultStatus.SUCCESS and self.error_code is not None:
            raise ContractError("a successful result must not contain an error_code")
        if self.status is not ResultStatus.SUCCESS and self.error_code is None:
            raise ContractError("a non-success result must contain an error_code")
        _require_authorized(self.sender, self.authority, self.recipient)

    def to_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "task_id": self.task_id,
            "sender": self.sender.to_dict(),
            "recipient": self.recipient.to_dict(),
            "action": self.action,
            "authority": self.authority.value,
            "status": self.status.value,
            "correlation_target": self.correlation_target,
            "output_reference": self.output_reference,
            "error_code": self.error_code,
        }
