# app/router/wishlist.py
from fastapi import APIRouter, Request, Depends, HTTPException, status, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.router.auth import get_current_user, get_db

router = APIRouter(tags=["Wishlist"])
templates = Jinja2Templates(directory="app/templates")

@router.get("/wishlist-page", response_class=HTMLResponse)
def get_wishlist_page(request: Request, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    # 1. Fetch Destinations (Updated to include Preferred Dates)
    dest_query = text("""
        SELECT d.DestinationID, d.Name, d.Region, 
               CASE WHEN w.UserID IS NOT NULL THEN 1 ELSE 0 END AS is_wished,
               w.PreferredStartDate, w.PreferredEndDate
        FROM Destination d 
        LEFT JOIN WishdFor w 
        ON d.DestinationID = w.DestinationID AND w.UserID = :user_id
    """)
    all_destinations = [dict(row) for row in db.execute(dest_query, {"user_id": user["id"]}).mappings().all()]
 
    # 2. Fetch Matches (Includes dates of other users to see if plans align)
    match_query = text("""
        SELECT d.DestinationID, d.Name AS DestinationName, COUNT(w2.UserID) AS TotalOtherUsers, 
        GROUP_CONCAT(CONCAT(u.Username, ' (', w2.PreferredStartDate, ' to ', w2.PreferredEndDate, ')')) AS MatchedUsernames, 
        GROUP_CONCAT(u.ID) AS MatchedUserIDs 
        FROM WishdFor w1
        JOIN WishdFor w2 ON w1.DestinationID = w2.DestinationID AND w1.UserID != w2.UserID
        JOIN User u ON w2.UserID = u.ID
        JOIN Destination d ON w1.DestinationID = d.DestinationID
        WHERE w1.UserID = :user_id
        GROUP BY d.DestinationID, d.Name
    """)
    matches = [dict(row) for row in db.execute(match_query, {"user_id": user["id"]}).mappings().all()]
 
    return templates.TemplateResponse(
        request=request,
        name="wishlist.html", 
        context={"destinations": all_destinations, "matches": matches}
    )
@router.post("/add-to-wishlist/{destination_id}")
def add_to_wishlist(
    destination_id: int, 
    start_date: str = Form(...), # Required date from form
    end_date: str = Form(...),   # Required date from form
    user: dict = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    # Using ON DUPLICATE KEY UPDATE allows users to update their dates if they click it again
    query = text("""
        INSERT INTO WishdFor (UserID, DestinationID, PreferredStartDate, PreferredEndDate) 
        VALUES (:uid, :did, :start, :end)
        ON DUPLICATE KEY UPDATE PreferredStartDate = :start, PreferredEndDate = :end
    """)
    
    db.execute(query, {
        "uid": user["id"], 
        "did": destination_id, 
        "start": start_date, 
        "end": end_date
    })
    db.commit()
    return RedirectResponse(url="/wishlist-page", status_code=status.HTTP_302_FOUND)
 
@router.post("/remove-from-wishlist/{destination_id}")
def remove_from_wishlist(destination_id: int, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    query = text("DELETE FROM WishdFor WHERE UserID = :uid AND DestinationID = :did")
    db.execute(query, {"uid": user["id"], "did": destination_id})
    db.commit()
    return RedirectResponse(url="/wishlist-page", status_code=status.HTTP_302_FOUND)

@router.post("/remove-from-wishlist/{destination_id}")
def remove_from_wishlist(destination_id: int, user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
    query = text("DELETE FROM WishdFor WHERE UserID = :uid AND DestinationID = :did")
    db.execute(query, {"uid": user["id"], "did": destination_id})
    db.commit()
    return RedirectResponse(url="/wishlist-page", status_code=status.HTTP_302_FOUND)
@router.post("/wishlist/invite-match")
def invite_matched_user(
    receiver_id: int = Form(...), 
    destination_name: str = Form(...), 
    user: dict = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    """Creates a new group based on the destination and invites the matched user."""
    sender_id = user["id"]
    group_name = f"Trip to {destination_name}"

    try:
        # 1. Create a new Group
        group_insert = text("INSERT INTO `Group` (GroupName, MemberCount, GroupAdminID) VALUES (:name, 1, :admin_id)")
        result = db.execute(group_insert, {"name": group_name, "admin_id": sender_id})
        new_group_id = result.lastrowid
        
        # 2. Add creator to GroupMember as Admin
        member_insert = text("INSERT INTO GroupMember (UserID, GroupID, Paid_amount, Role) VALUES (:uid, :gid, 0.0, 'Admin')")
        db.execute(member_insert, {"uid": sender_id, "gid": new_group_id})

        # 3. Create the GroupInvitation for the matched user
        invite_insert = text("INSERT INTO GroupInvitation (GroupID, SenderID, ReceiverID, Status) VALUES (:gid, :sid, :rid, 'Pending')")
        db.execute(invite_insert, {"gid": new_group_id, "sid": sender_id, "rid": receiver_id})

        db.commit()
        return {"message": f"Group created and invitation sent successfully to user {receiver_id}!"}
    
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to invite user: {str(e)}")


@router.post("/wishlist/request-join")
def request_to_join_group(
    group_id: int = Form(...), 
    admin_id: int = Form(...), 
    user: dict = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    """Sends a request to the Group Admin to join an existing group."""
    requester_id = user["id"]

    # Check if a pending invite/request already exists to prevent spam
    check_existing = text("SELECT 1 FROM GroupInvitation WHERE GroupID = :gid AND SenderID = :sid AND ReceiverID = :rid AND Status = 'Pending'")
    existing = db.execute(check_existing, {"gid": group_id, "sid": requester_id, "rid": admin_id}).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Join request already pending.")

    try:
        # We treat a join request as an invitation where the Sender is the user, and the Receiver is the Admin.
        # Your front-end/admin dashboard can treat invitations received by the Group Admin as "Join Requests".
        join_request = text("INSERT INTO GroupInvitation (GroupID, SenderID, ReceiverID, Status) VALUES (:gid, :sid, :rid, 'Pending')")
        db.execute(join_request, {"gid": group_id, "sid": requester_id, "rid": admin_id})
        
        db.commit()
        return {"message": "Join request sent to the group admin!"}
    
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to send request: {str(e)}")