from sqlalchemy import select, func, case
from sqlalchemy.orm import Session

from app.models import (
    Risk,
    OrganizationFramework,
    OrganizationControl,
    Assessment,
    AssessmentItem,
    Audit,
    AuditFinding,
    CorrectiveAction,
    Policy,
    PolicyAcknowledgement,
)


def count_rows(db, model, *conditions):
    return db.scalar(
        select(func.count()).select_from(model).where(*conditions)
    ) or 0


def grouped_counts(db, model, column, *conditions):
    rows = db.execute(
        select(column, func.count())
        .select_from(model)
        .where(*conditions)
        .group_by(column)
    ).all()

    return {str(key): value for key, value in rows}


def get_dashboard(db: Session, organization_id):
    # Risk overview
    risk_total = count_rows(db, Risk, Risk.organization_id == organization_id)
    risks_by_level = grouped_counts(
        db, Risk, Risk.risk_level,
        Risk.organization_id == organization_id,
    )
    risks_by_status = grouped_counts(
        db, Risk, Risk.status,
        Risk.organization_id == organization_id,
    )

    # Compliance frameworks and controls
    framework_total = count_rows(
        db, OrganizationFramework,
        OrganizationFramework.organization_id == organization_id,
    )

    control_rows = db.execute(
        select(
            OrganizationControl.status,
            func.count(),
        )
        .join(
            OrganizationFramework,
            OrganizationFramework.id == OrganizationControl.organization_framework_id,
        )
        .where(OrganizationFramework.organization_id == organization_id)
        .group_by(OrganizationControl.status)
    ).all()

    controls_by_status = {
        str(status): count for status, count in control_rows
    }
    controls_total = sum(controls_by_status.values())
    compliant_controls = controls_by_status.get("compliant", 0)

    compliance_percentage = (
        round(compliant_controls / controls_total * 100, 2)
        if controls_total else 0
    )

    # Assessments
    assessments_total = count_rows(
        db, Assessment, Assessment.organization_id == organization_id
    )
    assessments_by_status = grouped_counts(
        db, Assessment, Assessment.status,
        Assessment.organization_id == organization_id,
    )

    assessment_items_total = count_rows(
        db, AssessmentItem,
        AssessmentItem.assessment_id.in_(
            select(Assessment.id).where(
                Assessment.organization_id == organization_id
            )
        ),
    )

    assessment_results = db.execute(
        select(AssessmentItem.result, func.count())
        .join(Assessment, Assessment.id == AssessmentItem.assessment_id)
        .where(Assessment.organization_id == organization_id)
        .group_by(AssessmentItem.result)
    ).all()

    assessment_items_by_result = {
        str(result): count for result, count in assessment_results
    }

    # Audits and findings
    audits_total = count_rows(
        db, Audit, Audit.organization_id == organization_id
    )
    audits_by_status = grouped_counts(
        db, Audit, Audit.status,
        Audit.organization_id == organization_id,
    )

    findings_total = count_rows(
        db, AuditFinding,
        AuditFinding.organization_id == organization_id,
    )
    findings_by_severity = grouped_counts(
        db, AuditFinding, AuditFinding.severity,
        AuditFinding.organization_id == organization_id,
    )
    findings_by_status = grouped_counts(
        db, AuditFinding, AuditFinding.status,
        AuditFinding.organization_id == organization_id,
    )

    # Corrective actions
    actions_total = count_rows(
        db, CorrectiveAction,
        CorrectiveAction.organization_id == organization_id,
    )
    actions_by_status = grouped_counts(
        db, CorrectiveAction, CorrectiveAction.status,
        CorrectiveAction.organization_id == organization_id,
    )

    # Policies
    policies_total = count_rows(
        db, Policy, Policy.organization_id == organization_id
    )
    policies_by_status = grouped_counts(
        db, Policy, Policy.status,
        Policy.organization_id == organization_id,
    )

    assignments_total = count_rows(
        db, PolicyAcknowledgement,
        PolicyAcknowledgement.organization_id == organization_id,
    )
    acknowledged_total = count_rows(
        db, PolicyAcknowledgement,
        PolicyAcknowledgement.organization_id == organization_id,
        PolicyAcknowledgement.acknowledged_at.is_not(None),
    )

    acknowledgement_percentage = (
        round(acknowledged_total / assignments_total * 100, 2)
        if assignments_total else 0
    )

    return {
        "organization_id": str(organization_id),
        "risks": {
            "total": risk_total,
            "by_level": risks_by_level,
            "by_status": risks_by_status,
        },
        "compliance": {
            "frameworks_total": framework_total,
            "controls_total": controls_total,
            "controls_by_status": controls_by_status,
            "compliance_percentage": compliance_percentage,
        },
        "assessments": {
            "total": assessments_total,
            "by_status": assessments_by_status,
            "items_total": assessment_items_total,
            "items_by_result": assessment_items_by_result,
        },
        "audits": {
            "total": audits_total,
            "by_status": audits_by_status,
            "findings_total": findings_total,
            "findings_by_severity": findings_by_severity,
            "findings_by_status": findings_by_status,
        },
        "corrective_actions": {
            "total": actions_total,
            "by_status": actions_by_status,
        },
        "policies": {
            "total": policies_total,
            "by_status": policies_by_status,
            "assignments_total": assignments_total,
            "acknowledged_total": acknowledged_total,
            "acknowledgement_percentage": acknowledgement_percentage,
        },
    }
