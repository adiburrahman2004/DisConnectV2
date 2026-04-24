from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from env.Disconnect_API.app.database import SessionLocal
from .auth import get_current_user
from pydantic import BaseModel

router = APIRouter(
    prefix="/destinations",
    tags=["Destinations"]
)
class DestinationCreate(BaseModel):
    name: str
    region: str
    record_id: int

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
        "SELECT DestinationID, Name, Region "
        "FROM Destination "
        "ORDER BY DestinationID desc"
    )
    rows = db.execute(sql).mappings().all()
    return {"destinations": [dict(row) for row in rows]}
@router.post("/", status_code=status.HTTP_201_CREATED)
def add_destination(
    name: str,
    region: str,
    user: user_dependency,
    db: db_dependency,
):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")
    # if user.get("is_admin") != 1:
    #     raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin required")
    sql = text(
        "INSERT INTO Destination (Name, Region) "
        "VALUES (:name, :region)"
    )
    try:
        db.execute(sql, {"name": name, "region": region})
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    return {"message": "Destination created", "destination": {"Name": name, "Region": region}}
@router.get("/{destination_id}/records", status_code=status.HTTP_200_OK)
def get_destination_travel_records(
    destination_id: int, 
    db: db_dependency
):
    """Retrieve all user travel records/stories for a specific destination."""
    
    # Check if the destination exists first
    check_sql = text("SELECT Name FROM Destination WHERE DestinationID = :dest_id")
    dest = db.execute(check_sql, {"dest_id": destination_id}).mappings().first()
    
    if not dest:
        raise HTTPException(status_code=404, detail="Destination not found")

    # SQL query to join TravelRecord with User (to see who wrote it)
    # We filter by the DestinationID provided in the URL
    sql = text("""
        SELECT 
            tr.RecordID, 
            tr.Description, 
            tr.TimeStamp, 
            u.Username,
            u.Email
        FROM TravelRecord tr
        JOIN User u ON tr.UserID = u.ID
        WHERE tr.DestinationID = :dest_id
        ORDER BY tr.TimeStamp DESC
    """)
    
    records = db.execute(sql, {"dest_id": destination_id}).mappings().all()

    return {
        "destination_name": dest["Name"],
        "total_records": len(records),
        "travel_stories": [dict(r) for r in records]
    }