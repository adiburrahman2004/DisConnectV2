from typing import Annotated
from fastapi import APIRouter, HTTPException, Depends, status, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import text

# Internal imports - Adjusted to match a standard app structure
from app.database import SessionLocal
from app.models import User, Group, GroupMember, Trip 
from .auth import get_current_user          

router = APIRouter(
    prefix="/groups",
    tags=["Groups"]
)

templates = Jinja2Templates(directory="app/templates")

# ---------------- Dependencies ----------------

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
    """Renders the main Groups UI template."""
    user_id = user["id"]

    # 1. Fetch Pending Invitations (Schema check: SenderID/ReceiverID)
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

    # 2. Managed Groups (Groups where current user is the Admin)
    managed_groups_raw = db.execute(text("""
        SELECT g.GroupID, g.GroupName, COALESCE(t.Status, 'Planned') as Status, d.Name as Location
        FROM `Group` g
        LEFT JOIN TRIP t ON g.GroupID = t.GroupID
        LEFT JOIN TravelRecord tr ON t.RecordID = tr.RecordID
        LEFT JOIN Destination d ON tr.DestinationID = d.DestinationID
        WHERE g.GroupAdminID = :uid 
          AND LOWER(COALESCE(t.Status, '')) != 'completed'
          AND g.GroupName NOT LIKE '%(Solo)%'
    """), {"uid": user_id}).mappings().all()

    managed_groups = []
    for g in managed_groups_raw:
        members = db.execute(text("""
            SELECT u.Username, u.Email, (u.ID = :uid) as IsYou
            FROM GroupMember gm
            JOIN User u ON gm.UserID = u.ID
            WHERE gm.GroupID = :gid
        """), {"gid": g["GroupID"], "uid": user_id}).mappings().all()
        
        group_dict = dict(g)
        group_dict["members"] = members
        managed_groups.append(group_dict)

    # 3. Joined Groups (User is a member but not the primary admin)
    joined_groups_raw = db.execute(text("""
        SELECT g.GroupID, g.GroupName, COALESCE(t.Status, 'Planned') as Status, 
               d.Name as Location, admin.Username as AdminName
        FROM GroupMember gm
        JOIN `Group` g ON gm.GroupID = g.GroupID
        JOIN User admin ON g.GroupAdminID = admin.ID
        LEFT JOIN TRIP t ON g.GroupID = t.GroupID
        LEFT JOIN TravelRecord tr ON t.RecordID = tr.RecordID
        LEFT JOIN Destination d ON tr.DestinationID = d.DestinationID
        WHERE gm.UserID = :uid AND g.GroupAdminID != :uid
          AND LOWER(COALESCE(t.Status, '')) != 'completed'
          AND g.GroupName NOT LIKE '%(Solo)%'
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
        group_dict["members"] = members
        joined_groups.append(group_dict)

    return templates.TemplateResponse(
        request=request,
        name="groups.html", 
        context={
            "invitations": invitations,
            "membership_requests": [], # Placeholder as table not found in schema
            "managed_groups": managed_groups,
            "joined_groups": joined_groups
        }
    )

# ---------------- API / Logic Routes ----------------

@router.get("/", status_code=status.HTTP_200_OK)
def list_groups(db: db_dependency, user: user_dependency):
    """JSON API to list groups for mobile/frontend apps."""
    current_user_id = user.get("id")
    groups = db.query(Group).outerjoin(GroupMember).filter(
        (Group.GroupAdminID == current_user_id) | 
        (GroupMember.UserID == current_user_id)
    ).distinct().order_by(Group.GroupID).all()

    return {
        "groups": [
            {"GroupID": g.GroupID, "GroupName": g.GroupName, "MemberCount": g.MemberCount}
            for g in groups
        ]
    }

@router.post("/", status_code=status.HTTP_201_CREATED)
def create_group(db: db_dependency, user: user_dependency, group_name: str = Form(...)):
    """Create a new group and add the creator as the first member."""
    current_user_id = user.get("id")

    new_group = Group(GroupName=group_name, MemberCount=1, GroupAdminID=current_user_id)
    db.add(new_group)
    db.flush() 

    new_member = GroupMember(
        UserID=current_user_id,
        GroupID=new_group.GroupID,
        Paid_amount=0.0,
        Role='Admin' 
    )
    db.add(new_member)

    try:
        db.commit()
        db.refresh(new_group)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    
    return {"message": "Group created", "group_id": new_group.GroupID}

@router.post("/invitation/{inv_id}/{action}")
def respond_invitation(inv_id: int, action: str, user: user_dependency, db: db_dependency):
    """Handle Accept/Reject actions for group invitations."""
    inv = db.execute(text("SELECT GroupID, ReceiverID FROM GroupInvitation WHERE InvitationID = :id"), 
                     {"id": inv_id}).fetchone()
    
    if not inv or inv.ReceiverID != user["id"]:
        raise HTTPException(status_code=404, detail="Invitation not found or unauthorized")

    if action == 'accept':
        db.execute(text("INSERT INTO GroupMember (GroupID, UserID, Paid_amount, Role) VALUES (:gid, :uid, 0, 'Member')"), 
                   {"gid": inv.GroupID, "uid": user["id"]})
        db.execute(text("UPDATE GroupInvitation SET Status = 'Accepted' WHERE InvitationID = :id"), {"id": inv_id})
    else:
        db.execute(text("UPDATE GroupInvitation SET Status = 'Rejected' WHERE InvitationID = :id"), {"id": inv_id})
    
    db.commit()
    return {"message": f"Invitation {action}ed"}