"""Upgrade the Section 10 PostgreSQL schema or initialize a new database."""

from alembic import op
import sqlalchemy as sa

revision = "001_accounts"
down_revision = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("username", sa.String(32), unique=True, nullable=False),
        sa.Column("password_hash", sa.String, nullable=False),
        sa.Column("display_name", sa.String(60), nullable=False),
        sa.Column("increment", sa.Float, nullable=False),
    )
    op.create_table(
        "logins",
        sa.Column("digest", sa.String(64), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer,
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("expires", sa.Integer, nullable=False),
    )
    if not sa.inspect(op.get_bind()).has_table("workout_sessions"):
        op.create_table(
            "workout_sessions",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("name", sa.String(100), nullable=False),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.func.now(),
                nullable=False,
            ),
        )
        op.create_table(
            "workout_exercises",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column(
                "session_id",
                sa.Integer,
                sa.ForeignKey("workout_sessions.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("exercise", sa.String(100), nullable=False),
            sa.Column("exercise_order", sa.Integer, nullable=False),
        )
        op.create_table(
            "workout_sets",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column(
                "workout_exercise_id",
                sa.Integer,
                sa.ForeignKey("workout_exercises.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("set_number", sa.Integer, nullable=False),
            sa.Column("weight", sa.Float, nullable=False),
            sa.Column("reps", sa.Integer, nullable=False),
            sa.Column("rpe", sa.Float, nullable=False),
        )
    op.add_column(
        "workout_sessions", sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id"))
    )
    op.create_index("ix_workout_sessions_user_id", "workout_sessions", ["user_id"])
    op.add_column("workout_sessions", sa.Column("workout_date", sa.Date))
    op.add_column(
        "workout_sessions",
        sa.Column("notes", sa.String, server_default="", nullable=False),
    )
    op.execute(
        "UPDATE workout_sessions SET workout_date=(created_at AT TIME ZONE 'America/Chicago')::date"
    )
    op.alter_column("workout_sessions", "workout_date", nullable=False)


def downgrade():
    raise RuntimeError(
        "Restore your pre-upgrade backup to avoid losing account ownership."
    )
