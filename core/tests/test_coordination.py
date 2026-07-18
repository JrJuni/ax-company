import json
from dataclasses import FrozenInstanceError

import pytest

from core.coordination import (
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


OWNER = ActorIdentity("owner-1", ActorRole.OWNER)
COS = ActorIdentity("chief-of-staff", ActorRole.CHIEF_OF_STAFF)
AX = ActorIdentity("ax-edu", ActorRole.DOMAIN_AGENT)
AUDIT = ActorIdentity("audit", ActorRole.AUDITOR)
FRONT_DESK = ActorIdentity("external-intake", ActorRole.EXTERNAL_SURFACE)
EXTERNAL_USER = ActorIdentity("external-user-1", ActorRole.EXTERNAL_USER)


@pytest.mark.parametrize(
    ("sender", "authority", "recipient"),
    [
        (OWNER, Authority.REQUEST_WORK, COS),
        (COS, Authority.DISPATCH_TASK, AX),
        (AX, Authority.RETURN_TASK_RESULT, COS),
        (COS, Authority.REQUEST_AUDIT, AUDIT),
        (AUDIT, Authority.RETURN_AUDIT_RESULT, COS),
        (FRONT_DESK, Authority.ESCALATE, COS),
        (COS, Authority.RELAY_RESULT, FRONT_DESK),
    ],
)
def test_expected_routes_are_authorized(sender, authority, recipient):
    assert is_authorized(sender, authority, recipient)


@pytest.mark.parametrize(
    ("sender", "authority", "recipient"),
    [
        (EXTERNAL_USER, Authority.REQUEST_WORK, COS),
        (AX, Authority.DISPATCH_TASK, AUDIT),
        (AUDIT, Authority.RETURN_TASK_RESULT, COS),
        (COS, Authority.DISPATCH_TASK, OWNER),
    ],
)
def test_privilege_crossings_are_denied(sender, authority, recipient):
    assert not is_authorized(sender, authority, recipient)


def test_command_envelope_is_immutable_and_serializes_to_plain_values():
    command = CommandEnvelope(
        case_id="case-1",
        task_id="task-1",
        sender=COS,
        recipient=AX,
        action="answer_question",
        authority=Authority.DISPATCH_TASK,
        reply_expected=True,
        correlation_target="slack-thread-1",
        payload_reference="approved-input-1",
    )

    serialized = command.to_dict()
    assert serialized == {
        "case_id": "case-1",
        "task_id": "task-1",
        "sender": {"actor_id": "chief-of-staff", "role": "chief_of_staff"},
        "recipient": {"actor_id": "ax-edu", "role": "domain_agent"},
        "action": "answer_question",
        "authority": "dispatch_task",
        "reply_expected": True,
        "correlation_target": "slack-thread-1",
        "payload_reference": "approved-input-1",
    }
    assert json.loads(json.dumps(serialized)) == serialized
    with pytest.raises(FrozenInstanceError):
        command.action = "changed"


def test_result_envelope_keeps_task_outcome_separate_from_delivery():
    result = ResultEnvelope(
        case_id="case-1",
        task_id="task-1",
        sender=AX,
        recipient=COS,
        action="answer_question",
        authority=Authority.RETURN_TASK_RESULT,
        status=ResultStatus.SUCCESS,
        correlation_target="slack-thread-1",
        output_reference="approved-output-1",
    )

    assert result.to_dict()["status"] == "success"
    assert "delivery_status" not in result.to_dict()


def test_unauthorized_envelope_is_rejected():
    with pytest.raises(AuthorizationError):
        CommandEnvelope(
            case_id="case-1",
            task_id="task-1",
            sender=EXTERNAL_USER,
            recipient=COS,
            action="run_internal_task",
            authority=Authority.REQUEST_WORK,
            reply_expected=True,
            correlation_target="external-thread-1",
        )


def test_actor_identity_rejects_an_empty_id():
    with pytest.raises(ContractError):
        ActorIdentity("", ActorRole.DOMAIN_AGENT)


def test_command_and_result_authorities_cannot_be_mixed():
    with pytest.raises(ContractError):
        CommandEnvelope(
            case_id="case-1",
            task_id="task-1",
            sender=AX,
            recipient=COS,
            action="answer_question",
            authority=Authority.RETURN_TASK_RESULT,
            reply_expected=True,
            correlation_target="thread-1",
        )

    with pytest.raises(ContractError):
        ResultEnvelope(
            case_id="case-1",
            task_id="task-1",
            sender=COS,
            recipient=AX,
            action="answer_question",
            authority=Authority.DISPATCH_TASK,
            status=ResultStatus.SUCCESS,
            correlation_target="thread-1",
        )


@pytest.mark.parametrize("field", ["case_id", "task_id", "action", "correlation_target"])
def test_command_rejects_empty_required_text(field):
    values = {
        "case_id": "case-1",
        "task_id": "task-1",
        "sender": COS,
        "recipient": AX,
        "action": "answer_question",
        "authority": Authority.DISPATCH_TASK,
        "reply_expected": True,
        "correlation_target": "thread-1",
    }
    values[field] = ""

    with pytest.raises(ContractError):
        CommandEnvelope(**values)


def test_result_requires_an_error_code_only_for_non_success():
    with pytest.raises(ContractError):
        ResultEnvelope(
            case_id="case-1",
            task_id="task-1",
            sender=AX,
            recipient=COS,
            action="answer_question",
            authority=Authority.RETURN_TASK_RESULT,
            status=ResultStatus.FAILURE,
            correlation_target="thread-1",
        )

    with pytest.raises(ContractError):
        ResultEnvelope(
            case_id="case-1",
            task_id="task-1",
            sender=AX,
            recipient=COS,
            action="answer_question",
            authority=Authority.RETURN_TASK_RESULT,
            status=ResultStatus.SUCCESS,
            correlation_target="thread-1",
            error_code="unexpected",
        )
