from typing import Annotated
from fastapi import APIRouter, HTTPException, Depends, status, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database import SessionLocal
from app.models import User, Group, GroupMember, Trip 
from .auth import get_current_user          

router = APIRouter(
    prefix="/groups",
    tags=["Groups"]
)

templates = Jinja2Templates(directory="app/templates")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]

# ---------------- HTML Page Routes ----------------

@router.get("/groups-page", response_class=HTMLResponse)
def get_groups_page(request: Request, user: user_dependency, db: db_dependency):
    user_id = user["id"]

    invitations = db.execute(text("""
        SELECT gi.InvitationID, g.GroupName, u.Username as InvitedBy, d.Name as Location
        FROM GroupInvitation gi
        JOIN `Group` g ON gi.GroupID = g.GroupID
        JOIN User u ON gi.SenderID = u.ID
        LEFT JOIN TRIP t ON g.GroupID = t.GroupID
        LEFT JOIN TravelRecord tr ON t.RecordID = tr.RecordID 
        LEFT JOIN Destination d ON tr.DestinationID = d.DestinationID
        WHERE gi.ReceiverID = :uid AND gi.Status = 'Pending'
    """), {"uid": user_id}).mappings().all()

    # MANAGED GROUPS
    managed_groups_raw = db.execute(text("""
        SELECT
    g.GroupID,
    g.GroupName,
    IFNULL(
        (
            SELECT t2.Status
            FROM TRIP t2
            WHERE t2.GroupID = g.GroupID
            ORDER BY FIELD(LOWER(t2.Status), 'ongoing', 'planned', 'pending', 'completed')
            LIMIT 1
        ),
        'Planned'
    ) AS Status,
    IFNULL(
        (
            SELECT d2.Name
            FROM TRIP t2
            JOIN TravelRecord tr2 ON t2.RecordID = tr2.RecordID
            JOIN Destination d2 ON tr2.DestinationID = d2.DestinationID
            WHERE t2.GroupID = g.GroupID
            LIMIT 1
        ),
        (
            SELECT Name
            FROM Destination
            WHERE g.GroupName LIKE CONCAT('%', Name, '%')
            LIMIT 1
        )
    ) AS Location
FROM `Group` g
WHERE g.GroupAdminID = :uid
  AND NOT EXISTS (
      SELECT 1
      FROM TRIP t
      WHERE t.GroupID = g.GroupID
        AND LOWER(t.Status) = 'completed'
          )
    """), {"uid": user_id}).mappings().all()

    managed_groups = []
    for g in managed_groups_raw:
        group_dict = dict(g)
        members = db.execute(text("""
            SELECT u.Username, u.Email, (u.ID = :uid) as IsYou
            FROM GroupMember gm
            JOIN User u ON gm.UserID = u.ID
            WHERE gm.GroupID = :gid
        """), {"gid": g["GroupID"], "uid": user_id}).mappings().all()
        group_dict["members"] = [dict(m) for m in members]

        # FIND MERGE OPPORTUNITIES
        search_term = group_dict["Location"]
        if not search_term:
            search_term = group_dict["GroupName"].replace("Trip to", "").replace("(Solo)", "").strip()

        candidates = []
        if search_term:
            candidates = db.execute(text("""
                SELECT g.GroupID, g.GroupName, u.Username as AdminName,
                (SELECT COUNT(*) FROM GroupMember WHERE GroupID = g.GroupID) as MemberCount
                FROM `Group` g
                JOIN User u ON g.GroupAdminID = u.ID
                LEFT JOIN TRIP t ON g.GroupID = t.GroupID
                WHERE g.GroupID != :my_gid 
                  AND g.GroupAdminID != :uid
                  AND (g.GroupName LIKE :term)
                  AND LOWER(COALESCE(t.Status, '')) != 'completed'
            """), {"my_gid": g["GroupID"], "uid": user_id, "term": f"%{search_term}%"}).mappings().all()
        
        group_dict["merge_candidates"] = [dict(c) for c in candidates]
        managed_groups.append(group_dict)

    # JOINED GROUPS
    joined_groups_raw = db.execute(text("""
        SELECT g.GroupID, g.GroupName,
               COALESCE(
                   (SELECT t2.Status FROM TRIP t2 WHERE t2.GroupID = g.GroupID
                    ORDER BY FIELD(LOWER(t2.Status), 'ongoing', 'planned', 'pending', 'completed') LIMIT 1),
                   'Planned'
               ) as Status,
               COALESCE(
                   (SELECT d2.Name FROM TRIP t2
                    JOIN TravelRecord tr2 ON t2.RecordID = tr2.RecordID
                    JOIN Destination d2 ON tr2.DestinationID = d2.DestinationID
                    WHERE t2.GroupID = g.GroupID LIMIT 1),
                   (SELECT Name FROM Destination WHERE g.GroupName LIKE CONCAT('%', Name, '%') LIMIT 1)
               ) as Location,
               admin.Username as AdminName
        FROM GroupMember gm
        JOIN `Group` g ON gm.GroupID = g.GroupID
        JOIN User admin ON g.GroupAdminID = admin.ID
        WHERE gm.UserID = :uid AND g.GroupAdminID != :uid
          AND NOT EXISTS (
              SELECT 1 FROM TRIP t WHERE t.GroupID = g.GroupID
              AND LOWER(t.Status) = 'completed'
          )
    """), {"uid": user_id}).mappings().all()

    joined_groups = []
    for g in joined_groups_raw:
        members = db.execute(text("""
            SELECT u.Username, u.Email, (u.ID = g.GroupAdminID) as IsAdmin
            FROM GroupMember gm
            JOIN User u ON gm.UserID = u.ID
            JOIN `Group` g ON gm.GroupID = g.GroupID
            WHERE gm.GroupID = :gid
        """), {"gid": g["GroupID"]}).mappings().all()
        
        group_dict = dict(g)
        group_dict["members"] = [dict(m) for m in members]
        joined_groups.append(group_dict)

    return templates.TemplateResponse(
        request=request,
        name="groups.html", 
        context={
            "invitations": invitations,
            "membership_requests": [],
            "managed_groups": managed_groups,
            "joined_groups": joined_groups
        }
    )

# ---------------- API / Logic Routes ----------------

@router.post("/merge/{my_group_id}/{target_group_id}")
def invite_merge(my_group_id: int, target_group_id: int, user: user_dependency, db: db_dependency):
    """Sends a group invitation ONLY to the Admin of the target group."""
    is_admin = db.execute(text("SELECT 1 FROM `Group` WHERE GroupID = :gid AND GroupAdminID = :uid"), 
                          {"gid": my_group_id, "uid": user["id"]}).scalar()
    if not is_admin:
        raise HTTPException(status_code=403, detail="Only group admins can send merge invitations.")

    target_admin_id = db.execute(text("SELECT GroupAdminID FROM `Group` WHERE GroupID = :gid"), 
                                {"gid": target_group_id}).scalar()

    if not target_admin_id:
        raise HTTPException(status_code=404, detail="Target group admin not found.")

    already_invited = db.execute(text("SELECT 1 FROM GroupInvitation WHERE GroupID = :gid AND ReceiverID = :uid AND Status = 'Pending'"), {"gid": my_group_id, "uid": target_admin_id}).scalar()
    already_member = db.execute(text("SELECT 1 FROM GroupMember WHERE GroupID = :gid AND UserID = :uid"), {"gid": my_group_id, "uid": target_admin_id}).scalar()
    
    if not already_invited and not already_member:
        db.execute(text("""
            INSERT INTO GroupInvitation (GroupID, SenderID, ReceiverID, Status) 
            VALUES (:gid, :sender, :receiver, 'Pending')
        """), {"gid": my_group_id, "sender": user["id"], "receiver": target_admin_id})
        db.commit()
        return {"message": "Merge invitation sent directly to the other group's Admin!"}
        
    return {"message": "Admin has already been invited or is already in the group."}

@router.post("/invitation/{inv_id}/{action}")
def respond_invitation(inv_id: int, action: str, user: user_dependency, db: db_dependency):
    """Handles accepting an invitation. If the acceptor is an Admin, it triggers a MERGE."""
    inv = db.execute(text("SELECT GroupID, ReceiverID FROM GroupInvitation WHERE InvitationID = :id"), 
                     {"id": inv_id}).mappings().fetchone()
    
    if not inv or inv["ReceiverID"] != user["id"]:
        raise HTTPException(status_code=404, detail="Invitation not found or unauthorized")

    if action == 'accept':
        new_group_id = inv["GroupID"]
        
        # FIX: Find the ACTIVE group this user manages, not an old/completed one
        old_group_id = db.execute(text("""
            SELECT g.GroupID FROM `Group` g
            LEFT JOIN TRIP t ON g.GroupID = t.GroupID
            WHERE g.GroupAdminID = :uid 
              AND LOWER(COALESCE(t.Status, '')) != 'completed'
            ORDER BY g.GroupID DESC LIMIT 1
        """), {"uid": user["id"]}).scalar()

        if old_group_id and old_group_id != new_group_id:
            # --- AUTO MERGE & DELETE OLD GROUP ---
            old_members = db.execute(text("SELECT UserID FROM GroupMember WHERE GroupID = :old"), {"old": old_group_id}).mappings().all()
            
            for m in old_members:
                m_uid = m["UserID"]
                exists = db.execute(text("SELECT 1 FROM GroupMember WHERE GroupID = :new AND UserID = :uid"), 
                                    {"new": new_group_id, "uid": m_uid}).scalar()
                if not exists:
                    db.execute(text("INSERT INTO GroupMember (GroupID, UserID, Paid_amount, Role) VALUES (:new, :uid, 0, 'Member')"), 
                               {"new": new_group_id, "uid": m_uid})
            
            # Safely cascade delete the old group's data
            db.execute(text("DELETE FROM GroupMember WHERE GroupID = :old"), {"old": old_group_id})
            db.execute(text("DELETE FROM GroupInvitation WHERE GroupID = :old"), {"old": old_group_id})
            db.execute(text("DELETE FROM TRIP WHERE GroupID = :old"), {"old": old_group_id})
            db.execute(text("DELETE FROM `Group` WHERE GroupID = :old"), {"old": old_group_id})
        else:
            # Normal Join
            db.execute(text("INSERT INTO GroupMember (GroupID, UserID, Paid_amount, Role) VALUES (:gid, :uid, 0, 'Member')"), 
                       {"gid": new_group_id, "uid": user["id"]})
            
        db.execute(text("UPDATE GroupInvitation SET Status = 'Accepted' WHERE InvitationID = :id"), {"id": inv_id})
    else:
        db.execute(text("UPDATE GroupInvitation SET Status = 'Rejected' WHERE InvitationID = :id"), {"id": inv_id})
    
    db.commit()
    return {"message": "Merge successful! Old group deleted." if (action == 'accept' and 'old_group_id' in locals() and old_group_id) else f"Invitation {action}ed"}

@router.delete("/{group_id}")
def delete_group(group_id: int, user: user_dependency, db: db_dependency):
    """Manually delete a group (Admin only)."""
    is_admin = db.execute(text("SELECT 1 FROM `Group` WHERE GroupID = :gid AND GroupAdminID = :uid"), 
                          {"gid": group_id, "uid": user["id"]}).scalar()
    if not is_admin:
        raise HTTPException(status_code=403, detail="Only the admin can delete this group.")
        
    db.execute(text("DELETE FROM GroupMember WHERE GroupID = :gid"), {"gid": group_id})
    db.execute(text("DELETE FROM GroupInvitation WHERE GroupID = :gid"), {"gid": group_id})
    db.execute(text("DELETE FROM TRIP WHERE GroupID = :gid"), {"gid": group_id})
    db.execute(text("DELETE FROM `Group` WHERE GroupID = :gid"), {"gid": group_id})
    db.commit()
    return {"message": "Group deleted successfully."}