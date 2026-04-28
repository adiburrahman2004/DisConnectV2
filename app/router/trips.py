# app/router/trips.py
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel

from app.router.auth import get_current_user, get_db

router = APIRouter(tags=["Trips"])
templates = Jinja2Templates(directory="app/templates")

class TripCompletionRequest(BaseModel):
    description: str
    destination_id: int

@router.get("/trips-page", response_class=HTMLResponse)
def get_trips_page(request: Request, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    sql = text("""
        SELECT DISTINCT 
            t.TripID, 
            t.Status, 
            CAST(t.Arival AS CHAR) AS Arival, 
            t.Estimated_cost, 
            t.GroupID, 
            g.GroupName, 
            g.GroupAdminID, 
            'RealTrip' AS RecordType, 
            COALESCE(
                tr.DestinationID, 
                (SELECT DestinationID FROM Destination WHERE g.GroupName LIKE CONCAT('%', Name, '%') LIMIT 1), 
                0
            ) AS DestinationID,
            (SELECT COUNT(*) FROM GroupMember WHERE GroupID = g.GroupID) + 1 AS MemberCount
        FROM TRIP t 
        JOIN `Group` g ON t.GroupID = g.GroupID 
        LEFT JOIN GroupMember gm ON g.GroupID = gm.GroupID
        LEFT JOIN TravelRecord tr ON t.RecordID = tr.RecordID
        WHERE g.GroupAdminID = :user_id OR gm.UserID = :user_id
        
        UNION ALL
        
        SELECT 
            0 AS TripID,
            'Planned' AS Status, 
            CONCAT(w.PreferredStartDate, ' → ', w.PreferredEndDate) AS Arival, 
            0.0 AS Estimated_cost, 
            COALESCE((
                SELECT g.GroupID FROM `Group` g
                WHERE g.GroupAdminID = :user_id
                  AND g.GroupName LIKE CONCAT('%', d.Name, '%')
                LIMIT 1
            ), 0) AS GroupID,
            d.Name AS GroupName, 
            :user_id AS GroupAdminID, 
            'Wishlist' AS RecordType, 
            d.DestinationID,
            COALESCE((
                SELECT COUNT(*) FROM GroupMember gm2
                JOIN `Group` g2 ON gm2.GroupID = g2.GroupID
                WHERE g2.GroupAdminID = :user_id
                  AND g2.GroupName LIKE CONCAT('%', d.Name, '%')
            ), 0) + 1 AS MemberCount
        FROM WishdFor w 
        JOIN Destination d ON w.DestinationID = d.DestinationID
        WHERE w.UserID = :user_id
    """)
    trips = [dict(row) for row in db.execute(sql, {"user_id": user["id"]}).mappings().all()]
    return templates.TemplateResponse(request=request, name="trips.html", context={"trips": trips, "current_user_id": user["id"]})

# ---------------------------------------------------------
# 1. Start a brand new Solo Trip from the Wishlist
# ---------------------------------------------------------
@router.post("/trips/go-solo/{destination_id}")
def go_solo_trip(destination_id: int, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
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

    dest_name = db.execute(text("SELECT Name FROM Destination WHERE DestinationID = :dest_id"), 
                           {"dest_id": destination_id}).scalar()
    
    db.execute(text("INSERT INTO `Group` (GroupName, GroupAdminID) VALUES (:gname, :user_id)"), 
               {"gname": f"{dest_name} (Solo)", "user_id": user["id"]})
    
    group_id = db.execute(text("SELECT LAST_INSERT_ID()")).scalar()
    
    max_id_result = db.execute(text("SELECT MAX(TripID) FROM TRIP")).scalar()
    next_trip_id = (max_id_result or 0) + 1
    
    db.execute(text("""
        INSERT INTO TRIP (TripID, Status, Arival, Estimated_cost, Total_expences, GroupID) 
        VALUES (:trip_id, 'Ongoing', CURDATE(), 0, 0, :group_id)
    """), {"trip_id": next_trip_id, "group_id": group_id})
    
    db.execute(text("DELETE FROM WishdFor WHERE UserID = :user_id AND DestinationID = :dest_id"), 
               {"user_id": user["id"], "dest_id": destination_id})
    
    db.commit()
    return {"message": "Solo trip started!"}


# ---------------------------------------------------------
# 1b. Start a Group Trip directly from Wishlist (group exists, no TRIP row yet)
# ---------------------------------------------------------
@router.post("/trips/start-group/{group_id}")
def start_group_trip(group_id: int, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    is_admin = db.execute(text("SELECT 1 FROM `Group` WHERE GroupID = :gid AND GroupAdminID = :uid"),
                          {"gid": group_id, "uid": user["id"]}).scalar()
    if not is_admin:
        raise HTTPException(status_code=403, detail="Only the group admin can start this trip.")

    active_trip = db.execute(text("""
        SELECT 1 FROM TRIP t
        JOIN `Group` g ON t.GroupID = g.GroupID
        LEFT JOIN GroupMember gm ON g.GroupID = gm.GroupID
        WHERE t.Status = 'Ongoing'
        AND (g.GroupAdminID = :user_id OR gm.UserID = :user_id)
        LIMIT 1
    """), {"user_id": user["id"]}).scalar()

    if active_trip:
        raise HTTPException(status_code=400, detail="You already have an ongoing trip!")

    max_id_result = db.execute(text("SELECT MAX(TripID) FROM TRIP")).scalar()
    next_trip_id = (max_id_result or 0) + 1

    db.execute(text("""
        INSERT INTO TRIP (TripID, Status, Arival, Estimated_cost, Total_expences, GroupID)
        VALUES (:trip_id, 'Ongoing', CURDATE(), 0, 0, :group_id)
    """), {"trip_id": next_trip_id, "group_id": group_id})

    db.commit()
    return {"message": "Group trip started!"}

# ---------------------------------------------------------
# 2. Start an existing Planned Trip (Both Solo & Groups)
# ---------------------------------------------------------
@router.post("/trips/{trip_id}/start")
def start_trip(trip_id: int, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    db.execute(text("UPDATE TRIP SET Status = 'Ongoing' WHERE TripID = :trip_id"), {"trip_id": trip_id})
    db.commit()
    return {"message": "Trip started! Status changed to Ongoing."}

# ---------------------------------------------------------
# 3. Complete a Trip & Save Journal Memory
# ---------------------------------------------------------
@router.post("/trips/{trip_id}/complete")
def complete_trip(trip_id: int, payload: TripCompletionRequest, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    # 1. Create the Travel Record
    db.execute(text("""
        INSERT INTO TravelRecord (Description, TimeStamp, UserID, DestinationID)
        VALUES (:desc, NOW(), :uid, :dest_id)
    """), {
        "desc": payload.description,
        "uid": user["id"],
        "dest_id": payload.destination_id
    })
    
    record_id = db.execute(text("SELECT LAST_INSERT_ID()")).scalar()

    # 2. Update Trip Status
    db.execute(text("""
        UPDATE TRIP 
        SET Status = 'Completed', RecordID = :record_id 
        WHERE TripID = :trip_id
    """), {
        "trip_id": trip_id,
        "record_id": record_id
    })
    
    # 3. Get Group Info for Score & Wishlist Cleanup
    group_info = db.execute(text("""
        SELECT g.GroupID, g.GroupAdminID 
        FROM `Group` g
        JOIN TRIP t ON g.GroupID = t.GroupID
        WHERE t.TripID = :trip_id
    """), {"trip_id": trip_id}).mappings().first()
    
    if group_info:
        group_id = group_info['GroupID']
        admin_id = group_info['GroupAdminID']

        # --- WISHLIST CLEANUP LOGIC ---
        # We delete the destination from the wishlist for the Admin 
        # AND all members of this specific group.
        db.execute(text("""
            DELETE FROM WishdFor 
            WHERE DestinationID = :dest_id 
            AND (UserID = :admin_id OR UserID IN (SELECT UserID FROM GroupMember WHERE GroupID = :group_id))
        """), {
            "dest_id": payload.destination_id, 
            "admin_id": admin_id, 
            "group_id": group_id
        })
        # ------------------------------

        # 4. Award Points (Existing Logic)
        db.execute(text("""
            INSERT INTO Earns (ID, BadgeID, TravelScore) 
            VALUES (:admin_id, 101, 1) 
            ON DUPLICATE KEY UPDATE TravelScore = TravelScore + 1
        """), {"admin_id": admin_id})
        
        db.execute(text("""
            INSERT INTO Earns (ID, BadgeID, TravelScore)
            SELECT UserID, 101, 1 FROM GroupMember WHERE GroupID = :group_id
            ON DUPLICATE KEY UPDATE TravelScore = TravelScore + 1
        """), {"group_id": group_id})
        
    db.commit()
    return {"message": "Trip completed! Wishlist updated and points awarded."}