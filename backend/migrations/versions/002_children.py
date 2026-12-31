"""Index ordered child lookups and cascade deletes."""

from alembic import op

revision = "002_children"
down_revision = "001_accounts"


def upgrade():
    op.create_index("ix_exercise_order", "workout_exercises", ["session_id", "exercise_order"])
    op.create_index("ix_set_order", "workout_sets", ["workout_exercise_id", "set_number"])


def downgrade():
    op.drop_index("ix_set_order")
    op.drop_index("ix_exercise_order")
