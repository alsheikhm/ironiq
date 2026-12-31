import os
import pytest


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="requires test database")
def test_migrated_schema():
    from sqlalchemy import create_engine, inspect, text

    with create_engine(os.environ["TEST_DATABASE_URL"]).connect() as connection:
        inspector = inspect(connection)
        assert connection.scalar(text("select version_num from alembic_version")) == "002_children"
        for table, parent, columns in [
            ("workout_exercises", "workout_sessions", ["session_id", "exercise_order"]),
            ("workout_sets", "workout_exercises", ["workout_exercise_id", "set_number"]),
        ]:
            assert columns in [idx["column_names"] for idx in inspector.get_indexes(table)]
            key = inspector.get_foreign_keys(table)[0]
            assert key["referred_table"] == parent
            assert key["options"]["ondelete"] == "CASCADE"
