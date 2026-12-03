from uuid import UUID
from pydantic import BaseModel


class RiskDashboard(BaseModel):
    total: int
    by_level: dict[str, int]
    by_status: dict[str, int]


class ComplianceDashboard(BaseModel):
    frameworks_total: int
    controls_total: int
    controls_by_status: dict[str, int]
    compliance_percentage: float


class AssessmentDashboard(BaseModel):
    total: int
    by_status: dict[str, int]
    items_total: int
    items_by_result: dict[str, int]


class AuditDashboard(BaseModel):
    total: int
    by_status: dict[str, int]
    findings_total: int
    findings_by_severity: dict[str, int]
    findings_by_status: dict[str, int]


class CorrectiveActionDashboard(BaseModel):
    total: int
    by_status: dict[str, int]


class PolicyDashboard(BaseModel):
    total: int
    by_status: dict[str, int]
    assignments_total: int
    acknowledged_total: int
    acknowledgement_percentage: float


class DashboardRead(BaseModel):
    organization_id: UUID
    risks: RiskDashboard
    compliance: ComplianceDashboard
    assessments: AssessmentDashboard
    audits: AuditDashboard
    corrective_actions: CorrectiveActionDashboard
    policies: PolicyDashboard
