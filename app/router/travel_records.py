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

    # Updated SQL: Removed the JOIN and Destination columns since they are no longer linked this way
    sql = text(
        "SELECT RecordID, Description, TimeStamp, UserID "
        "FROM TravelRecord "
        "WHERE UserID = :user_id "
        "ORDER BY RecordID DESC"
    )
    
    rows = db.execute(sql, {"user_id": user["id"]}).mappings().all()
    return {"travel_records": [dict(row) for row in rows]}