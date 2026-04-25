from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import SessionLocal
from .auth import get_current_user
from app.models import Group, GroupMember, Trip, User # Make sure these are imported at the top!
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
@router.post("/{trip_id}/complete", status_code=status.HTTP_200_OK)
def complete_trip(trip_id: int, user: user_dependency, db: db_dependency):
    """Marks a trip as Completed and awards +1 TravelScore to all group members."""
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    # 1. Get the trip and verify the user is the Group Admin
    trip_sql = text("""
        SELECT t.TripID, t.Status, t.GroupID, g.GroupAdminID 
        FROM TRIP t
        JOIN `Group` g ON t.GroupID = g.GroupID
        WHERE t.TripID = :trip_id
    """)
    trip = db.execute(trip_sql, {"trip_id": trip_id}).mappings().first()

    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")

    # Security check: Only the admin can mark it as complete
    if trip["GroupAdminID"] != user["id"]:
        raise HTTPException(status_code=403, detail="Only the Group Admin can mark this trip as completed.")

    # Prevent double-awarding points
    if trip["Status"] == "Completed":
        return {"message": "This trip is already completed!"}

    try:
        # 2. Update the Trip Status to Completed
        update_trip_sql = text("UPDATE TRIP SET Status = 'Completed' WHERE TripID = :trip_id")
        db.execute(update_trip_sql, {"trip_id": trip_id})

        # 3. Increase TravelScore by 1 for everyone in the group (Admin + Members)
        # Using a UNION to easily grab the Admin's ID alongside all GroupMember IDs
        score_sql = text("""
            UPDATE Earns 
            SET TravelScore = TravelScore + 1 
            WHERE ID IN (
                SELECT UserID FROM GroupMember WHERE GroupID = :group_id
                UNION 
                SELECT GroupAdminID FROM `Group` WHERE GroupID = :group_id
            )
        """)
        db.execute(score_sql, {"group_id": trip["GroupID"]})
        
        # Save all changes to the database
        db.commit()

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    return {"message": "Trip marked as Completed! All members received +1 Travel Score."}
@router.post("/{trip_id}/start", status_code=status.HTTP_200_OK)
def start_trip(trip_id: int, user: user_dependency, db: db_dependency):
    """Marks a trip as Ongoing and removes the destination from group members' wishlists."""
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    # 1. Get the trip and verify the user is the Group Admin
    trip_sql = text("""
        SELECT t.TripID, t.Status, t.GroupID, t.RecordID, g.GroupAdminID 
        FROM TRIP t
        JOIN `Group` g ON t.GroupID = g.GroupID
        WHERE t.TripID = :trip_id
    """)
    trip = db.execute(trip_sql, {"trip_id": trip_id}).mappings().first()

    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")

    # Security check: Only the admin can start the trip
    if trip["GroupAdminID"] != user["id"]:
        raise HTTPException(status_code=403, detail="Only the Group Admin can start this trip.")

    # Prevent restarting if it's already ongoing or completed
    if trip["Status"] in ["Ongoing", "Completed"]:
        return {"message": f"This trip is already {trip['Status']}!"}

    try:
        # 2. Update the Trip Status to Ongoing
        update_trip_sql = text("UPDATE TRIP SET Status = 'Ongoing' WHERE TripID = :trip_id")
        db.execute(update_trip_sql, {"trip_id": trip_id})

        # 3. Remove the destination from the wishlist for everyone in the group
        # We find the DestinationID through the linked TravelRecord
        if trip["RecordID"]:
            remove_wishlist_sql = text("""
                DELETE FROM WishdFor 
                WHERE DestinationID = (
                    SELECT DestinationID FROM TravelRecord WHERE RecordID = :record_id
                )
                AND UserID IN (
                    SELECT UserID FROM GroupMember WHERE GroupID = :group_id
                    UNION 
                    SELECT GroupAdminID FROM `Group` WHERE GroupID = :group_id
                )
            """)
            db.execute(remove_wishlist_sql, {
                "record_id": trip["RecordID"], 
                "group_id": trip["GroupID"]
            })
        
        # Save all changes to the database
        db.commit()

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    return {"message": "Trip has started! Status is now 'Ongoing', and the destination was removed from your wishlists."}