"""Add risk scoring and validation

Revision ID: dbc4e3b9b526
Revises: edd32602c8cc
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "dbc4e3b9b526"
down_revision: Union[str, Sequence[str], None] = "edd32602c8cc"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add database-generated risk score.
    op.add_column(
        "risks",
        sa.Column(
            "risk_score",
            sa.Integer(),
            sa.Computed("likelihood * impact", persisted=True),
            nullable=False,
        ),
    )

    # Add database-generated risk severity.
    op.add_column(
        "risks",
        sa.Column(
            "risk_level",
            sa.String(length=20),
            sa.Computed(
                """
                CASE
                    WHEN likelihood * impact <= 5 THEN 'low'
                    WHEN likelihood * impact <= 11 THEN 'medium'
                    WHEN likelihood * impact <= 19 THEN 'high'
                    ELSE 'critical'
                END
                """,
                persisted=True,
            ),
            nullable=False,
        ),
    )

    # Enforce valid likelihood and impact values.
    op.create_check_constraint(
        "ck_risks_likelihood_range",
        "risks",
        "likelihood >= 1 AND likelihood <= 5",
    )

    op.create_check_constraint(
        "ck_risks_impact_range",
        "risks",
        "impact >= 1 AND impact <= 5",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_risks_impact_range", "risks", type_="check"
    )
    op.drop_constraint(
        "ck_risks_likelihood_range", "risks", type_="check"
    )

    op.drop_column("risks", "risk_level")
    op.drop_column("risks", "risk_score")
