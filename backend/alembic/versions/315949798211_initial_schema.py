"""initial_schema

Revision ID: 315949798211
Revises: 
Create Date: 2026-09-13 16:25:09.438448

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '315949798211'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Baseline schema marker.
    # Application tables (projects, engineering_tasks, workflow_runs) exist,
    # and LangGraph checkpoint tables are preserved.
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass