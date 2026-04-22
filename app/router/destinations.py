from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from database import SessionLocal
from .auth import get_current_user

router = APIRouter(
    prefix="/destinations",
    tags=["Destinations"]
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]


# List all destinations from the database.
@router.get("/", status_code=status.HTTP_200_OK)
def list_destinations(db: db_dependency):
    sql = text(
        "SELECT DestinationID, Name, Region, RecordID "
        "FROM Destination "
        "ORDER BY DestinationID"
    )
    rows = db.execute(sql).mappings().all()
    return {"destinations": [dict(row) for row in rows]}


# Admin-only route to add a new destination.
@router.post("/", status_code=status.HTTP_201_CREATED)
def add_destination(
    name: str,
    region: str,
    record_id: int,
    user: user_dependency,
    db: db_dependency,
):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")
    if user.get("is_admin") != 1:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin required")

    sql = text(
        "INSERT INTO Destination (Name, Region, RecordID) "
        "VALUES (:name, :region, :record_id)"
    )
    try:
        db.execute(sql, {"name": name, "region": region, "record_id": record_id})
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Could not add destination")

    return {"message": "Destination created", "destination": {"Name": name, "Region": region, "RecordID": record_id}}
