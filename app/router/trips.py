# app/router/trips.py
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.router.auth import get_current_user, get_db

router = APIRouter(tags=["Trips"])
templates = Jinja2Templates(directory="app/templates")

@router.get("/trips-page", response_class=HTMLResponse)
def get_trips_page(request: Request, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    # Added 'DestinationID' to both SELECT statements so we can pass it to the 'Go Solo' button
    sql = text("""
        SELECT DISTINCT t.TripID, t.Status, CAST(t.Arival AS CHAR) AS Arival, t.Estimated_cost, t.GroupID, g.GroupName, g.GroupAdminID, 'RealTrip' AS RecordType, 0 AS DestinationID
        FROM TRIP t JOIN `Group` g ON t.GroupID = g.GroupID LEFT JOIN GroupMember gm ON g.GroupID = gm.GroupID
        WHERE g.GroupAdminID = :user_id OR gm.UserID = :user_id
        UNION ALL
        SELECT 0 AS TripID, 'Planned' AS Status, 'Matches Pending...' AS Arival, 0.0 AS Estimated_cost, 0 AS GroupID, d.Name AS GroupName, :user_id AS GroupAdminID, 'Wishlist' AS RecordType, d.DestinationID
        FROM WishdFor w JOIN Destination d ON w.DestinationID = d.DestinationID
        WHERE w.UserID = :user_id
    """)
    trips = [dict(row) for row in db.execute(sql, {"user_id": user["id"]}).mappings().all()]
    return templates.TemplateResponse(request=request, name="trips.html", context={"trips": trips, "current_user_id": user["id"]})
@router.post("/trips/go-solo/{destination_id}")
def go_solo_trip(destination_id: int, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    # 1. CHECK IF USER ALREADY HAS AN ONGOING TRIP
    # We check if they are the Admin of an ongoing trip or a member of one
    active_trip = db.execute(text("""
        SELECT 1 FROM TRIP t
        JOIN `Group` g ON t.GroupID = g.GroupID
        LEFT JOIN GroupMember gm ON g.GroupID = gm.GroupID
        WHERE t.Status = 'Ongoing' 
        AND (g.GroupAdminID = :user_id OR gm.UserID = :user_id)
        LIMIT 1
    """), {"user_id": user["id"]}).scalar()

    if active_trip:
        raise HTTPException(
            status_code=400, 
            detail="You already have an ongoing trip! Please complete it before starting a new one."
        )

    # 2. Fetch destination name for the solo group
    dest_name = db.execute(text("SELECT Name FROM Destination WHERE DestinationID = :dest_id"), 
                           {"dest_id": destination_id}).scalar()
    
    # 3. Create a new personal group
    db.execute(text("INSERT INTO `Group` (GroupName, GroupAdminID) VALUES (:gname, :user_id)"), 
               {"gname": f"{dest_name} (Solo)", "user_id": user["id"]})
    
    group_id = db.execute(text("SELECT LAST_INSERT_ID()")).scalar()
    
    # 4. Manually calculate the next TripID (Fix for missing Auto-Increment)
    max_id_result = db.execute(text("SELECT MAX(TripID) FROM TRIP")).scalar()
    next_trip_id = (max_id_result or 0) + 1
    
    # 5. Create the Ongoing Trip
    db.execute(text("""
        INSERT INTO TRIP (TripID, Status, Arival, Estimated_cost, Total_expences, GroupID) 
        VALUES (:trip_id, 'Ongoing', CURDATE(), 0, 0, :group_id)
    """), {"trip_id": next_trip_id, "group_id": group_id})
    
    # 6. Remove from Wishlist
    db.execute(text("DELETE FROM WishdFor WHERE UserID = :user_id AND DestinationID = :dest_id"), 
               {"user_id": user["id"], "dest_id": destination_id})
    
    db.commit()
    return {"message": "Solo trip started!"}
@router.post("/trips/{trip_id}/start")
def start_trip(trip_id: int, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    db.execute(text("UPDATE TRIP SET Status = 'Ongoing' WHERE TripID = :trip_id"), {"trip_id": trip_id})
    db.commit()
    return {"message": "Trip started! Status changed to Ongoing."}

@router.post("/trips/{trip_id}/complete")
def complete_trip(trip_id: int, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    # 1. Change trip status to Completed
    db.execute(text("UPDATE TRIP SET Status = 'Completed' WHERE TripID = :trip_id"), {"trip_id": trip_id})
    
    # 2. Get the GroupID and AdminID associated with this trip
    group_info = db.execute(text("""
        SELECT g.GroupID, g.GroupAdminID 
        FROM `Group` g
        JOIN TRIP t ON g.GroupID = t.GroupID
        WHERE t.TripID = :trip_id
    """), {"trip_id": trip_id}).mappings().first()
    
    if group_info:
        group_id = group_info['GroupID']
        admin_id = group_info['GroupAdminID']

        # 3. Reward the Admin using UPSERT (Insert or Update)
        # We use BadgeID 101 as a default 'Starter' badge
        db.execute(text("""
            INSERT INTO Earns (ID, BadgeID, TravelScore) 
            VALUES (:admin_id, 101, 1) 
            ON DUPLICATE KEY UPDATE TravelScore = TravelScore + 1
        """), {"admin_id": admin_id})
        
        # 4. Reward all Group Members using UPSERT
        db.execute(text("""
            INSERT INTO Earns (ID, BadgeID, TravelScore)
            SELECT UserID, 101, 1 FROM GroupMember WHERE GroupID = :group_id
            ON DUPLICATE KEY UPDATE TravelScore = TravelScore + 1
        """), {"group_id": group_id})
        
    db.commit()
    return {"message": "Trip completed! Your Travel Score has been updated."}