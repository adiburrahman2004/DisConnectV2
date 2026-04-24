from typing import Annotated
from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.orm import Session

# Internal imports
from env.Disconnect_API.app.database import SessionLocal
# Added 'Trip' here so the new route can access the planned trips!
from env.Disconnect_API.app.models import User, Group, GroupMember, Trip 
from .auth import get_current_user          

router = APIRouter(
    prefix="/groups",
    tags=["Groups"]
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

@router.get("/", status_code=status.HTTP_200_OK)
def list_groups(
    db: db_dependency,
    user: user_dependency
):
    """List groups that the current user is a member or admin of."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")

    current_user_id = user.get("id")

    # Filter: User must be GroupAdmin OR in GroupMember table
    groups = db.query(Group).outerjoin(GroupMember).filter(
        (Group.GroupAdminID == current_user_id) | 
        (GroupMember.UserID == current_user_id)
    ).distinct().order_by(Group.GroupID).all()

    return {
        "groups": [
            {
                "GroupID": group.GroupID,
                "GroupName": group.GroupName,
                "MemberCount": group.MemberCount,
                "GroupAdminID": group.GroupAdminID,
            }
            for group in groups
        ]
    }
@router.get("/{group_id}/admin", status_code=status.HTTP_200_OK)
def get_group_admin(
    group_id: int,
    db: db_dependency,
    user: user_dependency
):
    """Get group admin information."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")

    group = db.query(Group).filter(Group.GroupID == group_id).first()
    if group is None:
        raise HTTPException(status_code=404, detail="Group not found")

    admin = db.query(User).filter(User.ID == group.GroupAdminID).first()
    if admin is None:
        raise HTTPException(status_code=404, detail="Group admin not found")

    return {
        "group_id": group.GroupID,
        "group_name": group.GroupName,
        "admin_id": admin.ID,
        "admin_email": admin.Email,
        "admin_username": admin.Username
    }


@router.get("/{group_id}/details", status_code=status.HTTP_200_OK)
def get_group_details_and_members(
    group_id: int, 
    db: db_dependency, 
    user: user_dependency
):
    """Get group members and planned trips (Restricted to group members/admins)."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")

    current_user_id = user.get("id")

    # PRIVACY CHECK: Is the user the admin or a member of THIS group?
    is_admin = db.query(Group).filter(Group.GroupID == group_id, Group.GroupAdminID == current_user_id).first()
    is_member = db.query(GroupMember).filter(GroupMember.GroupID == group_id, GroupMember.UserID == current_user_id).first()

    if not is_admin and not is_member:
        raise HTTPException(
            status_code=403, 
            detail="Access Denied: You are not a member of this group"
        )

    # 1. Fetch Member Details
    member_results = db.query(
        User.Username,
        User.Email, 
        GroupMember.Paid_amount
    ).join(GroupMember, User.ID == GroupMember.UserID)\
     .filter(GroupMember.GroupID == group_id).all()

    # 2. Fetch Trip/Planning Details for this Group
    trip_results = db.query(
        Trip.TripID,
        Trip.Status,
        Trip.Arival, 
        Trip.Estimated_cost
    ).filter(Trip.GroupID == group_id).all()

    return {
        "group_id": group_id,
        "members": [
            {
                "Username": m.Username,
                "Email": m.Email,
                "Paid_amount": m.Paid_amount
            } for m in member_results
        ],
        "planned_trips": [
            {
                "TripID": t.TripID,
                "Status": t.Status,
                "ArrivalDate": t.Arival,
                "EstimatedCost": t.Estimated_cost
            } for t in trip_results
        ]
    }


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_group(
    group_name: str,
    db: db_dependency,
    user: user_dependency
):
    """Create a new group. The creator becomes the admin and first member automatically."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")

    current_user_id = user.get("id")

    # 1. Create the Group entry
    # We start MemberCount at 1 because the creator is the first member
    new_group = Group(
        GroupName=group_name,
        MemberCount=1,
        GroupAdminID=current_user_id
    )
    
    db.add(new_group)
    db.flush()  # Flush to get the new GroupID before committing

    # 2. Automatically add the creator to the GroupMember table
    new_member = GroupMember(
        UserID=current_user_id,
        GroupID=new_group.GroupID,
        Paid_amount=0.0
    )
    db.add(new_member)

    # 3. Update the User's profile to reflect they are now a Group Admin
    user_record = db.query(User).filter(User.ID == current_user_id).first()
    if user_record:
        user_record.IsGroupAdmin = 1
        db.add(user_record)

    try:
        db.commit()
        db.refresh(new_group)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to create group: {str(e)}")
    
    return {
        "message": "Group created successfully", 
        "group_id": new_group.GroupID, 
        "group_name": new_group.GroupName,
        "admin_id": new_group.GroupAdminID
    }
@router.post("/{group_id}/members/{user_id}", status_code=status.HTTP_201_CREATED)
def add_member_to_group(
    group_id: int,
    user_id: int,
    db: db_dependency,
    user: user_dependency
):
    """Add a user to a group. Only the Group Admin can perform this action."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")

    # 1. Check if the group exists
    group = db.query(Group).filter(Group.GroupID == group_id).first()
    if group is None:
        raise HTTPException(status_code=404, detail="Group not found")

    # 2. PRIVACY/SECURITY: Only the Group Admin can add new members
    if group.GroupAdminID != user.get("id"):
        raise HTTPException(status_code=403, detail="Only the Group Admin can add members")

    # 3. Check if the target user exists
    target_user = db.query(User).filter(User.ID == user_id).first()
    if target_user is None:
        raise HTTPException(status_code=404, detail="User to add not found")

    # 4. Check if the user is already a member
    existing_member = db.query(GroupMember).filter(
        GroupMember.GroupID == group_id, 
        GroupMember.UserID == user_id
    ).first()
    if existing_member:
        raise HTTPException(status_code=400, detail="User is already a member of this group")

    # 5. Create the membership record
    # We set initial Paid_amount to 0.0 as per the schema requirement
    new_member = GroupMember(
        UserID=user_id,
        GroupID=group_id,
        Paid_amount=0.0 
    )
    
    # 6. Increment MemberCount in the Group table
    group.MemberCount += 1

    try:
        db.add(new_member)
        db.add(group) # Update the count
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    return {
        "message": f"User {target_user.Username} added to {group.GroupName}",
        "group_id": group_id,
        "new_member_id": user_id,
        "current_member_count": group.MemberCount
    }


@router.put("/{group_id}/admin/{user_id}", status_code=status.HTTP_200_OK)
def promote_group_admin(
    group_id: int,
    user_id: int,
    db: db_dependency,
    user: user_dependency
):
    """Promote a user to group admin. Only current group admin can do this."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")

    group = db.query(Group).filter(Group.GroupID == group_id).first()
    if group is None:
        raise HTTPException(status_code=404, detail="Group not found")

    # Check if current user is the group admin
    if group.GroupAdminID != user.get("id"):
        raise HTTPException(status_code=403, detail="Only group admin can promote members")

    # Check if target user exists
    target_user = db.query(User).filter(User.ID == user_id).first()
    if target_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    # Update GroupAdminID to new user
    group.GroupAdminID = user_id
    target_user.IsGroupAdmin = 1
    
    db.add(group)
    db.add(target_user)
    db.commit()

    return {
        "message": "Group admin promoted successfully",
        "group_id": group_id,
        "new_admin_id": user_id,
        "new_admin_email": target_user.Email
    }


@router.put("/{group_id}/members/{user_id}/promote", status_code=status.HTTP_200_OK)
def promote_group_member(
    group_id: int,
    user_id: int,
    db: db_dependency,
    user: user_dependency
):
    """Mark a user as group admin within the group (without changing GroupAdminID)."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")

    group = db.query(Group).filter(Group.GroupID == group_id).first()
    if group is None:
        raise HTTPException(status_code=404, detail="Group not found")

    # Check if current user is the group admin
    if group.GroupAdminID != user.get("id"):
        raise HTTPException(status_code=403, detail="Only group admin can promote members")

    # Check if target user exists and is in the group
    target_user = db.query(User).filter(User.ID == user_id).first()
    if target_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    group_member = db.query(GroupMember).filter(
        GroupMember.UserID == user_id,
        GroupMember.GroupID == group_id
    ).first()
    if group_member is None:
        raise HTTPException(status_code=404, detail="User is not a member of this group")

    # Mark as group admin
    target_user.IsGroupAdmin = 1
    db.add(target_user)
    db.commit()

    return {
        "message": "User promoted to group admin",
        "group_id": group_id,
        "user_id": user_id,
        "user_email": target_user.Email
    }


@router.put("/{group_id}/members/{user_id}/demote", status_code=status.HTTP_200_OK)
def demote_group_member(
    group_id: int,
    user_id: int,
    db: db_dependency,
    user: user_dependency
):
    """Remove group admin status from a user."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")

    group = db.query(Group).filter(Group.GroupID == group_id).first()
    if group is None:
        raise HTTPException(status_code=404, detail="Group not found")

    # Check if current user is the group admin
    if group.GroupAdminID != user.get("id"):
        raise HTTPException(status_code=403, detail="Only group admin can demote members")

    # Check if target user exists
    target_user = db.query(User).filter(User.ID == user_id).first()
    if target_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    # Prevent demoting the main group admin
    if group.GroupAdminID == user_id:
        raise HTTPException(status_code=400, detail="Cannot demote the main group admin")

    # Remove group admin flag
    target_user.IsGroupAdmin = 0
    db.add(target_user)
    db.commit()

    return {
        "message": "User demoted from group admin",
        "group_id": group_id,
        "user_id": user_id,
        "user_email": target_user.Email
    }
