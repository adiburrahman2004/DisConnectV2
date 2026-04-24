from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from env.Disconnect_API.app.database import SessionLocal
from .auth import get_current_user

router = APIRouter(
    prefix="/badges",
    tags=["Badges"]
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]


# List all badges in the database.
@router.get("/", status_code=status.HTTP_200_OK)
def list_badges(db: db_dependency):
    sql = text("SELECT BadgeID, Name, Description FROM Badge ORDER BY BadgeID")
    rows = db.execute(sql).mappings().all()
    return {"badges": [dict(row) for row in rows]}


# Show badges earned by the current logged-in user.
@router.get("/earned", status_code=status.HTTP_200_OK)
def earned_badges(user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    sql = text(
        "SELECT b.BadgeID, b.Name, b.Description, e.TravelScore "
        "FROM Earns e "
        "JOIN Badge b ON e.BadgeID = b.BadgeID "
        "WHERE e.ID = :user_id "
        "ORDER BY b.BadgeID"
    )
    rows = db.execute(sql, {"user_id": user["id"]}).mappings().all()
    return {"earned_badges": [dict(row) for row in rows]}
