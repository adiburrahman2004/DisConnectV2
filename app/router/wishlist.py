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

    # 1. All destinations — flagged if the current user has wishlisted them
    dest_query = text("""
        SELECT d.DestinationID, d.Name, d.Region,
               CASE WHEN w.UserID IS NOT NULL THEN 1 ELSE 0 END AS is_wished,
               w.PreferredStartDate, w.PreferredEndDate
        FROM Destination d
        LEFT JOIN WishdFor w
            ON d.DestinationID = w.DestinationID AND w.UserID = :user_id
    """)
    all_destinations = [dict(row) for row in db.execute(dest_query, {"user_id": user["id"]}).mappings().all()]

    # 2. Individual user matches — other users who wishlisted the same destinations
    match_query = text("""
        SELECT d.DestinationID, d.Name AS DestinationName,
               COUNT(w2.UserID) AS TotalOtherUsers,
               GROUP_CONCAT(
                   CONCAT(u.Username, ' (', COALESCE(w2.PreferredStartDate, 'TBD'),
                          ' to ', COALESCE(w2.PreferredEndDate, 'TBD'), ')')
               ) AS MatchedUsernames,
               GROUP_CONCAT(u.ID) AS MatchedUserIDs
        FROM WishdFor w1
        JOIN WishdFor w2 ON w1.DestinationID = w2.DestinationID AND w1.UserID != w2.UserID
        JOIN User u ON w2.UserID = u.ID
        JOIN Destination d ON w1.DestinationID = d.DestinationID
        WHERE w1.UserID = :user_id
        GROUP BY d.DestinationID, d.Name
    """)
    matches = [dict(row) for row in db.execute(match_query, {"user_id": user["id"]}).mappings().all()]

    # 3. Group matches — 2+ OTHER users wishlisting the same destination (exclude solo)
    group_matches_query = text("""
        SELECT d.DestinationID, d.Name AS DestinationName,
               GROUP_CONCAT(
                   DISTINCT CONCAT(u.Username, ' (', COALESCE(w2.PreferredStartDate, 'TBD'),
                                   ' to ', COALESCE(w2.PreferredEndDate, 'TBD'), ')')
                   ORDER BY u.Username SEPARATOR ','
               ) AS MatchedUsernames,
               GROUP_CONCAT(DISTINCT u.ID ORDER BY u.Username SEPARATOR ',') AS MatchedUserIDs
        FROM WishdFor w1
        JOIN WishdFor w2
            ON w1.DestinationID = w2.DestinationID AND w2.UserID != :user_id
        JOIN User u ON w2.UserID = u.ID
        JOIN Destination d ON w1.DestinationID = d.DestinationID
        WHERE w1.UserID = :user_id
        GROUP BY d.DestinationID, d.Name
        HAVING COUNT(DISTINCT w2.UserID) >= 2
    """)
    group_matches = [dict(row) for row in db.execute(group_matches_query, {"user_id": user["id"]}).mappings().all()]

    # 4. Existing groups with planned trips to the user's wishlisted destinations
    #    TRIP has no DestinationID — route via TravelRecord as the bridge.
    #    Excludes groups the user is already a member of, and groups where a
    #    join request from this user is already pending.
    existing_groups_query = text("""
        SELECT
            g.GroupID,
            g.GroupName,
            g.GroupAdminID,
            g.MemberCount,
            u.Username   AS AdminName,
            d.Name       AS DestinationName,
            t.Arival     AS TripDates,
            t.Status     AS TripStatus
        FROM WishdFor w
        JOIN Destination d      ON w.DestinationID   = d.DestinationID
        JOIN TravelRecord tr    ON tr.DestinationID  = d.DestinationID
        JOIN TRIP t             ON t.RecordID         = tr.RecordID
        JOIN `Group` g          ON t.GroupID          = g.GroupID
        JOIN User u             ON g.GroupAdminID     = u.ID
        LEFT JOIN GroupMember gm
            ON gm.GroupID = g.GroupID AND gm.UserID = :user_id
        LEFT JOIN GroupInvitation gi
            ON gi.GroupID = g.GroupID
            AND gi.SenderID = :user_id
            AND gi.Status = 'Pending'
        WHERE w.UserID        = :user_id
          AND t.Status        = 'Planned'
          AND gm.UserID       IS NULL
          AND gi.GroupID      IS NULL
        GROUP BY g.GroupID, g.GroupName, g.GroupAdminID, g.MemberCount,
                 u.Username, d.Name, t.Arival, t.Status
        ORDER BY t.Arival ASC
    """)
    existing_groups = [dict(row) for row in db.execute(existing_groups_query, {"user_id": user["id"]}).mappings().all()]

    return templates.TemplateResponse(
        request=request,
        name="wishlist.html",
        context={
            "destinations":    all_destinations,
            "matches":         matches,
            "group_matches":   group_matches,
            "existing_groups": existing_groups,
            "current_user_id": user["id"]
        }
    )


@router.post("/add-to-wishlist/{destination_id}")
def add_to_wishlist(
    destination_id: int,
    start_date: str = Form(...),
    end_date:   str = Form(...),
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = text("""
        INSERT INTO WishdFor (UserID, DestinationID, PreferredStartDate, PreferredEndDate)
        VALUES (:uid, :did, :start, :end)
        ON DUPLICATE KEY UPDATE PreferredStartDate = :start, PreferredEndDate = :end
    """)
    db.execute(query, {"uid": user["id"], "did": destination_id, "start": start_date, "end": end_date})
    db.commit()
    return RedirectResponse(url="/wishlist-page", status_code=status.HTTP_302_FOUND)


@router.post("/remove-from-wishlist/{destination_id}")
def remove_from_wishlist(
    destination_id: int,
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = text("DELETE FROM WishdFor WHERE UserID = :uid AND DestinationID = :did")
    db.execute(query, {"uid": user["id"], "did": destination_id})
    db.commit()
    return RedirectResponse(url="/wishlist-page", status_code=status.HTTP_302_FOUND)


@router.post("/wishlist/invite-match")
def invite_matched_user(
    receiver_id:      int = Form(...),
    destination_name: str = Form(...),
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Creates a new group for the destination and sends an invitation to the matched user."""
    sender_id  = user["id"]
    group_name = f"Trip to {destination_name}"

    try:
        result = db.execute(
            text("INSERT INTO `Group` (GroupName, MemberCount, GroupAdminID) VALUES (:name, 1, :admin_id)"),
            {"name": group_name, "admin_id": sender_id}
        )
        new_group_id = result.lastrowid

        db.execute(
            text("INSERT INTO GroupMember (UserID, GroupID, Paid_amount, Role) VALUES (:uid, :gid, 0.0, 'Admin')"),
            {"uid": sender_id, "gid": new_group_id}
        )
        db.execute(
            text("INSERT INTO GroupInvitation (GroupID, SenderID, ReceiverID, Status) VALUES (:gid, :sid, :rid, 'Pending')"),
            {"gid": new_group_id, "sid": sender_id, "rid": receiver_id}
        )
        db.commit()
        return {"message": f"Group created and invitation sent to user {receiver_id}!"}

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
    """Sends a join request to the group admin for an existing group."""
    requester_id = user["id"]

    existing = db.execute(
        text("SELECT 1 FROM GroupInvitation WHERE GroupID = :gid AND SenderID = :sid AND ReceiverID = :rid AND Status = 'Pending'"),
        {"gid": group_id, "sid": requester_id, "rid": admin_id}
    ).first()

    if existing:
        raise HTTPException(status_code=400, detail="Join request already pending.")

    try:
        db.execute(
            text("INSERT INTO GroupInvitation (GroupID, SenderID, ReceiverID, Status) VALUES (:gid, :sid, :rid, 'Pending')"),
            {"gid": group_id, "sid": requester_id, "rid": admin_id}
        )
        db.commit()
        return {"message": "Join request sent to the group admin!"}

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to send request: {str(e)}")