from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from database import SessionLocal
from .auth import get_current_user

router = APIRouter(
    prefix="/travel-records",
    tags=["TravelRecords"]
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]


# Show travel record rows for the current user.
@router.get("/", status_code=status.HTTP_200_OK)
def list_travel_records(user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    sql = text(
        "SELECT r.RecordID, r.Description, r.TimeStamp, r.UserID, "
        "d.DestinationID AS DestinationID, d.Name AS DestinationName, d.Region AS DestinationRegion "
        "FROM TravelRecord r "
        "LEFT JOIN Destination d ON r.RecordID = d.RecordID "
        "WHERE r.UserID = :user_id "
        "ORDER BY r.RecordID DESC"
    )
    rows = db.execute(sql, {"user_id": user["id"]}).mappings().all()
    return {"travel_records": [dict(row) for row in rows]}
