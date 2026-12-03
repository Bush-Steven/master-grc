import json
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AIConversation,
    AIMessage,
    AuditFinding,
    AuditLog,
    CorrectiveAction,
    Risk,
)
from app.services.dashboard_service import get_dashboard


def create_conversation(
    db: Session,
    organization_id: UUID,
    user_id: UUID,
    title: str,
) -> AIConversation:
    conversation = AIConversation(
        organization_id=organization_id,
        created_by=user_id,
        title=title,
    )
    db.add(conversation)
    db.flush()

    db.add(AuditLog(
        organization_id=organization_id,
        user_id=user_id,
        action="ai.conversation.created",
        resource_type="ai_conversation",
        resource_id=str(conversation.id),
        details=json.dumps({"title": title}),
    ))

    db.commit()
    db.refresh(conversation)
    return conversation


def get_conversation(
    db: Session,
    organization_id: UUID,
    user_id: UUID,
    conversation_id: UUID,
) -> AIConversation | None:
    return db.scalar(
        select(AIConversation).where(
            AIConversation.id == conversation_id,
            AIConversation.organization_id == organization_id,
            AIConversation.created_by == user_id,
        )
    )


def list_conversations(
    db: Session,
    organization_id: UUID,
    user_id: UUID,
) -> list[AIConversation]:
    return list(db.scalars(
        select(AIConversation)
        .where(
            AIConversation.organization_id == organization_id,
            AIConversation.created_by == user_id,
        )
        .order_by(AIConversation.updated_at.desc())
        .limit(100)
    ).all())


def list_messages(
    db: Session,
    conversation_id: UUID,
    organization_id: UUID,
) -> list[AIMessage]:
    return list(db.scalars(
        select(AIMessage)
        .where(
            AIMessage.conversation_id == conversation_id,
            AIMessage.organization_id == organization_id,
        )
        .order_by(AIMessage.created_at.asc())
        .limit(200)
    ).all())


def build_organization_context(db: Session, organization_id: UUID) -> dict:
    dashboard = get_dashboard(db, organization_id)

    risks = db.scalars(
        select(Risk)
        .where(Risk.organization_id == organization_id)
        .order_by(Risk.risk_score.desc())
        .limit(15)
    ).all()

    findings = db.scalars(
        select(AuditFinding)
        .where(
            AuditFinding.organization_id == organization_id,
            AuditFinding.status.in_(("open", "in_progress")),
        )
        .order_by(AuditFinding.identified_at.desc())
        .limit(15)
    ).all()

    corrective_actions = db.scalars(
        select(CorrectiveAction)
        .where(
            CorrectiveAction.organization_id == organization_id,
            CorrectiveAction.status.in_(("open", "in_progress")),
        )
        .order_by(CorrectiveAction.created_at.desc())
        .limit(15)
    ).all()

    return {
        "dashboard": dashboard,
        "risks": [
            {
                "id": str(r.id),
                "title": r.title,
                "description": r.description,
                "likelihood": r.likelihood,
                "impact": r.impact,
                "risk_score": r.risk_score,
                "risk_level": r.risk_level,
                "status": r.status,
                "owner": r.owner,
            }
            for r in risks
        ],
        "open_findings": [
            {
                "id": str(f.id),
                "title": f.title,
                "description": f.description,
                "severity": f.severity,
                "status": f.status,
                "recommendation": f.recommendation,
                "due_date": f.due_date.isoformat() if f.due_date else None,
            }
            for f in findings
        ],
        "open_corrective_actions": [
            {
                "id": str(a.id),
                "finding_id": str(a.finding_id),
                "title": a.title,
                "description": a.description,
                "priority": a.priority,
                "status": a.status,
                "due_date": a.due_date.isoformat() if a.due_date else None,
            }
            for a in corrective_actions
        ],
    }


def save_message(
    db: Session,
    organization_id: UUID,
    conversation_id: UUID,
    user_id: UUID | None,
    role: str,
    content: str,
) -> AIMessage:
    message = AIMessage(
        organization_id=organization_id,
        conversation_id=conversation_id,
        user_id=user_id,
        role=role,
        content=content,
    )
    db.add(message)
    db.flush()
    return message


def record_copilot_audit(
    db: Session,
    organization_id: UUID,
    user_id: UUID,
    action: str,
    conversation_id: UUID,
    details: dict,
) -> None:
    db.add(AuditLog(
        organization_id=organization_id,
        user_id=user_id,
        action=action,
        resource_type="ai_conversation",
        resource_id=str(conversation_id),
        details=json.dumps(details, default=str),
    ))


ALLOWED_ACTION_TYPES = {"create_corrective_action"}


def create_action_proposal(
    db, organization_id, user_id, conversation_id,
    action_type, payload, rationale,
):
    from app.models import AIActionProposal, AuditFinding
    from app.schemas.audit_management import CorrectiveActionCreate
    from app.services.audit_management_service import validate_member

    if action_type not in ALLOWED_ACTION_TYPES:
        raise ValueError("Unsupported AI action type")

    finding_id = UUID(str(payload.get("finding_id", "")))
    finding = db.scalar(select(AuditFinding).where(
        AuditFinding.id == finding_id,
        AuditFinding.organization_id == organization_id,
    ))
    if finding is None:
        raise ValueError("Finding not found in this organization")
    if finding.status in ("resolved", "closed", "accepted"):
        raise ValueError("Cannot propose an action for a closed finding")

    action_data = CorrectiveActionCreate.model_validate({
        key: value for key, value in payload.items() if key != "finding_id"
    })
    validate_member(db, organization_id, action_data.owner_user_id)

    safe_payload = {
        "finding_id": str(finding_id),
        **action_data.model_dump(mode="json"),
    }

    proposal = AIActionProposal(
        organization_id=organization_id,
        conversation_id=conversation_id,
        requested_by=user_id,
        action_type=action_type,
        payload=safe_payload,
        rationale=rationale,
        status="pending",
    )
    db.add(proposal)
    db.flush()

    db.add(AuditLog(
        organization_id=organization_id,
        user_id=user_id,
        action="ai.action.proposed",
        resource_type="ai_action_proposal",
        resource_id=str(proposal.id),
        details=json.dumps({
            "action_type": action_type,
            "finding_id": str(finding_id),
        }),
    ))
    db.commit()
    db.refresh(proposal)
    return proposal


def list_action_proposals(db, organization_id, status_filter=None):
    from app.models import AIActionProposal

    query = select(AIActionProposal).where(
        AIActionProposal.organization_id == organization_id
    )
    if status_filter:
        query = query.where(AIActionProposal.status == status_filter)

    return list(db.scalars(
        query.order_by(AIActionProposal.created_at.desc()).limit(200)
    ).all())


def decide_action_proposal(
    db, organization_id, proposal_id, reviewer_id, approve, review_notes,
):
    from datetime import datetime, timezone
    from app.models import AIActionProposal, AuditFinding, CorrectiveAction
    from app.schemas.audit_management import CorrectiveActionCreate
    from app.services.audit_management_service import validate_member

    proposal = db.scalar(
        select(AIActionProposal)
        .where(
            AIActionProposal.id == proposal_id,
            AIActionProposal.organization_id == organization_id,
        )
        .with_for_update()
    )

    if proposal is None:
        raise LookupError("Action proposal not found")
    if proposal.status != "pending":
        raise ValueError(f"Proposal is already {proposal.status}")

    now = datetime.now(timezone.utc)
    proposal.reviewed_by = reviewer_id
    proposal.reviewed_at = now
    proposal.review_notes = review_notes

    if not approve:
        proposal.status = "rejected"
        db.add(AuditLog(
            organization_id=organization_id,
            user_id=reviewer_id,
            action="ai.action.rejected",
            resource_type="ai_action_proposal",
            resource_id=str(proposal.id),
            details=json.dumps({"review_notes": review_notes}),
        ))
        db.commit()
        db.refresh(proposal)
        return proposal

    if proposal.action_type not in ALLOWED_ACTION_TYPES:
        raise ValueError("Unsupported action type")

    payload = proposal.payload
    finding_id = UUID(str(payload["finding_id"]))

    finding = db.scalar(select(AuditFinding).where(
        AuditFinding.id == finding_id,
        AuditFinding.organization_id == organization_id,
    ))
    if finding is None or finding.status in ("resolved", "closed", "accepted"):
        raise ValueError("Finding is unavailable or closed; proposal cannot execute")

    action_data = CorrectiveActionCreate.model_validate({
        key: value for key, value in payload.items() if key != "finding_id"
    })
    validate_member(db, organization_id, action_data.owner_user_id)

    action = CorrectiveAction(
        organization_id=organization_id,
        finding_id=finding_id,
        created_by=reviewer_id,
        **action_data.model_dump(),
    )
    db.add(action)
    db.flush()

    proposal.status = "executed"
    proposal.executed_at = now
    proposal.execution_result = {
        "corrective_action_id": str(action.id),
        "finding_id": str(finding_id),
        "result": "created",
    }

    db.add(AuditLog(
        organization_id=organization_id,
        user_id=reviewer_id,
        action="corrective_action.created_by_ai_approval",
        resource_type="corrective_action",
        resource_id=str(action.id),
        details=json.dumps({
            "proposal_id": str(proposal.id),
            "title": action.title,
        }),
    ))
    db.add(AuditLog(
        organization_id=organization_id,
        user_id=reviewer_id,
        action="ai.action.approved_and_executed",
        resource_type="ai_action_proposal",
        resource_id=str(proposal.id),
        details=json.dumps({"corrective_action_id": str(action.id)}),
    ))

    db.commit()
    db.refresh(proposal)
    return proposal
