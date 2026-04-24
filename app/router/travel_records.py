from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from env.Disconnect_API.app.database import SessionLocal
from .auth import get_current_user

# IMPORT YOUR MODELS HERE!
from env.Disconnect_API.app.models import TravelRecord 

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


# 1. Show ALL travel records (Global Feed)
@router.get("/", status_code=status.HTTP_200_OK)
def list_travel_records(user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    # Joined with Destination to show the location name, and User to show who posted it!
    sql = text("""
        SELECT 
            tr.RecordID, 
            tr.Description, 
            tr.TimeStamp, 
            tr.UserID, 
            u.Username,
            d.Name AS DestinationName
        FROM TravelRecord tr
        LEFT JOIN Destination d ON tr.DestinationID = d.DestinationID
        LEFT JOIN User u ON tr.UserID = u.ID
        ORDER BY tr.TimeStamp DESC
    """)
    rows = db.execute(sql).mappings().all()
    return {"travel_records": [dict(row) for row in rows]}


# 2. Show ONLY the logged-in user's travel records
# Changed the route to "/me" so it doesn't conflict with the route above!
@router.get("/me", status_code=status.HTTP_200_OK)
def own_travel_records(user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    sql = text("""
        SELECT 
            tr.RecordID, 
            tr.Description, 
            tr.TimeStamp, 
            tr.UserID, 
            d.Name AS DestinationName
        FROM TravelRecord tr
        LEFT JOIN Destination d ON tr.DestinationID = d.DestinationID
        WHERE tr.UserID = :user_id 
        ORDER BY tr.TimeStamp DESC
    """)
    rows = db.execute(sql, {"user_id": user["id"]}).mappings().all()
    return {"travel_records": [dict(row) for row in rows]}


# 3. Create a new travel record
@router.post("/", status_code=status.HTTP_201_CREATED)
def create_travel_record(
    description: str,
    destination_id: int, 
    db: db_dependency,
    user: user_dependency
):
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")

    # Verify the destination actually exists before linking it
    check_sql = text("SELECT 1 FROM Destination WHERE DestinationID = :dest_id")
    dest_exists = db.execute(check_sql, {"dest_id": destination_id}).fetchone()
    if not dest_exists:
         raise HTTPException(status_code=404, detail="Destination not found")

    new_record = TravelRecord(
        Description=description,
        UserID=user.get("id"),
        DestinationID=destination_id # Save the link using the new schema structure
    )
    
    try:
        db.add(new_record)
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Database Error: {str(e)}")
        
    return {"message": "Travel Record created successfully"}