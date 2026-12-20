"""add missing check constraints for status and groundtruth values

The constraints were declared in the models, but never created in the database:
autogenerate does not detect CHECK constraints on tables that already exist.

Revision ID: 7d9c00804648
Revises: de14e4de8241
Create Date: 2026-12-20 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op

revision: str = "7d9c00804648"
down_revision: Union[str, Sequence[str], None] = "de14e4de8241"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_check_constraint(
        "ck_conversion_jobs_status_values",
        "conversion_jobs",
        "status IN ('pending', 'converting', 'done', 'failed', 'cancelled')",
    )
    op.create_check_constraint(
        "ck_prelabelling_runs_status_values",
        "prelabelling_runs",
        "status IN ('pending', 'running', 'done', 'failed', 'cancelled', 'incomplete')",
    )
    op.create_check_constraint(
        "ck_projects_groundtruth_values",
        "projects",
        "groundtruth IN ('none', 'internal', 'external')",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint("ck_projects_groundtruth_values", "projects", type_="check")
    op.drop_constraint("ck_prelabelling_runs_status_values", "prelabelling_runs", type_="check")
    op.drop_constraint("ck_conversion_jobs_status_values", "conversion_jobs", type_="check")
