from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from env.Disconnect_API.app.database import SessionLocal
from .auth import get_current_user
from env.Disconnect_API.app.models import Group, GroupMember, Trip, User # Make sure these are imported at the top!
from datetime import date

router = APIRouter(
    prefix="/trips",
    tags=["Trips"]
)

# ---------------- Dependencies ----------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]

# ---------------- Routes ----------------

@router.get("/my-group-trips", status_code=status.HTTP_200_OK)
def list_my_group_trips(user: user_dependency, db: db_dependency):
    """List all trips belonging to groups the current user is a part of."""
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    # Use DISTINCT to avoid duplicate rows if the user is both Admin and a GroupMember
    sql = text("""
        SELECT DISTINCT 
            t.TripID, 
            t.Status, 
            t.Arival, 
            t.Estimated_cost, 
            t.Total_expences, 
            t.RecordID, 
            t.GroupID, 
            g.GroupName 
        FROM TRIP t
        JOIN `Group` g ON t.GroupID = g.GroupID
        LEFT JOIN GroupMember gm ON g.GroupID = gm.GroupID
        WHERE g.GroupAdminID = :user_id OR gm.UserID = :user_id
        ORDER BY t.Arival DESC
    """)
    
    rows = db.execute(sql, {"user_id": user["id"]}).mappings().all()
    
    if not rows:
        return {"message": "Your groups haven't planned any trips yet!", "trips": []}
        
    return {"trips": [dict(row) for row in rows]}
@router.post("/solo", status_code=status.HTTP_201_CREATED)
def create_solo_trip(
    arrival_date: date,
    estimated_cost: float,
    user: user_dependency,
    db: db_dependency,
    record_id: int = None
):
    """Creates a solo trip by making a 'Group of 1' for the user."""
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    current_user_id = user["id"]

    # 1. Fetch user to use their name for the 'Group'
    db_user = db.query(User).filter(User.ID == current_user_id).first()
    username = db_user.Username if db_user else "Traveler"

    # 2. Create the "Solo Group"
    new_group = Group(
        GroupName=f"{username}'s Solo Trip",
        MemberCount=1,
        GroupAdminID=current_user_id
    )
    db.add(new_group)
    db.flush() # Get the new GroupID

    # 3. Add the user as the only member in GroupMember
    new_member = GroupMember(
        UserID=current_user_id,
        GroupID=new_group.GroupID,
        Paid_amount=0.0
    )
    db.add(new_member)
    db.flush()

    # 4. Create the TRIP linked to this Solo Group
    # Note: Using your column names like 'Arival', 'Estimated_cost', 'Total_expences'
    new_trip = Trip(
        Status="Planned", 
        Arival=arrival_date,
        Estimated_cost=estimated_cost,
        Total_expences=0.0,
        GroupID=new_group.GroupID,
        RecordID=record_id # Optional link to a destination record
    )
    db.add(new_trip)

    try:
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create solo trip: {str(e)}")

    return {
        "message": "Solo trip planned successfully!",
        "trip_id": new_trip.TripID,
        "group_id": new_group.GroupID
    }


@router.get("/history", status_code=status.HTTP_200_OK)
def check_travel_history(user: user_dependency, db: db_dependency):
    """Check if the user has gone on any trips and see their history."""
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    # Fetch all trips (Solo and Group) where the user is involved
    sql = text("""
        SELECT DISTINCT 
            t.TripID, 
            t.Status, 
            t.Arival, 
            t.Estimated_cost, 
            t.Total_expences, 
            g.GroupName,
            g.MemberCount
        FROM TRIP t
        JOIN `Group` g ON t.GroupID = g.GroupID
        LEFT JOIN GroupMember gm ON g.GroupID = gm.GroupID
        WHERE g.GroupAdminID = :user_id OR gm.UserID = :user_id
        ORDER BY t.Arival DESC
    """)
    
    rows = db.execute(sql, {"user_id": user["id"]}).mappings().all()
    trip_list = [dict(row) for row in rows]
    
    # Calculate a simple True/False flag. 
    # If the list has at least 1 trip, they have traveled (or are planning to)!
    has_traveled = len(trip_list) > 0

    return {
        "has_traveled": has_traveled,
        "total_trips_count": len(trip_list),
        "history": trip_list
    }