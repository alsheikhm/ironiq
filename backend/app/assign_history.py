"""Local administrator utility for a previously single-user database."""

import sys
from sqlalchemy import select, update
from app.database import SessionLocal
from app.models import User, WorkoutSession

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Run python -m app.assign_history USERNAME")
    with SessionLocal.begin() as db:
        user = db.scalar(select(User).where(User.username == sys.argv[1].lower()))
        if not user:
            sys.exit("Register this username first.")
        unowned = WorkoutSession.user_id.is_(None)
        rows = db.scalars(select(WorkoutSession.id).where(unowned)).all()
        print(f"Assign {len(rows)} unowned sessions to @{user.username}?")
        if rows and input("Type the exact username to confirm: ") == user.username:
            db.execute(
                update(WorkoutSession)
                .where(unowned, WorkoutSession.id.in_(rows))
                .values(user_id=user.id)
            )
            print("History assigned.")
