from typing import Annotated
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from passlib.context import CryptContext

# Internal imports
from env.Disconnect_API.app.database import SessionLocal
from env.Disconnect_API.app.models import User, Group
from .auth import get_current_user # Matches your auth.py filename

router = APIRouter(
    prefix="/users",
    tags=["Users"]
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
bcrypt_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ---------------- Pydantic Schemas ----------------

class UserVerify(BaseModel):
    password: str 
    new_password: str = Field(min_length=6, max_length=72)

# ---------------- Routes ----------------

# 1. Get All Users (Admin/Debug tool)
@router.get("/all", status_code=status.HTTP_200_OK)
def get_all_users(user: user_dependency,db: db_dependency):
    if user is not None and user.get("is_admin") != 1:
        raise HTTPException(status_code=403, detail="Admin access required")
    users = db.query(User).all()
    return {"users": users}

# 2. Read current logged-in user profile
@router.get("/", status_code=status.HTTP_200_OK)
def read_current_user(user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")
    
    # Matching your schema's 'ID' column 
    user_model = db.query(User).filter(User.ID == user.get("id")).first()
    
    if user_model is None:
        raise HTTPException(status_code=404, detail="User not found")
        
    return user_model

# 3. Change Password
@router.put("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    user: user_dependency,
    db: db_dependency,
    user_verification: UserVerify
):
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")
    
    db_user = db.query(User).filter(User.ID == user.get("id")).first()
    
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    # Verify current password
    if not bcrypt_context.verify(user_verification.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect current password")
    
    # Update with new hashed password
    db_user.hashed_password = bcrypt_context.hash(user_verification.new_password[:72])
    
    db.add(db_user)
    db.commit()

# 4. Update Phone Number
@router.put("/phoneNumber/{phone_number}", status_code=status.HTTP_204_NO_CONTENT)
def change_phone_number(
    user: user_dependency,
    db: db_dependency,
    phone_number: str 
):
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")
    
    db_user = db.query(User).filter(User.ID == user.get("id")).first()
    
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    # Matching your schema's 'PhoneNumber' column 
    db_user.PhoneNumber = phone_number
    
    db.add(db_user)
    db.commit()


# 5. Get user's group admin status
@router.get("/group-admin/status", status_code=status.HTTP_200_OK)
def get_group_admin_status(
    user: user_dependency,
    db: db_dependency
):
    """Check if current user is a group admin."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")
    
    db_user = db.query(User).filter(User.ID == user.get("id")).first()
    
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "user_id": db_user.ID,
        "username": db_user.Username,
        "is_group_admin": db_user.IsGroupAdmin,
        "is_system_admin": db_user.ISAdmin
    }


# 6. Get all groups where user is admin
@router.get("/group-admin/groups", status_code=status.HTTP_200_OK)
def get_user_admin_groups(
    user: user_dependency,
    db: db_dependency
):
    """Get all groups where the current user is the group admin."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")
    
    groups = db.query(Group).filter(Group.GroupAdminID == user.get("id")).all()
    
    return {
        "user_id": user.get("id"),
        "admin_groups": [
            {
                "group_id": group.GroupID,
                "group_name": group.GroupName,
                "member_count": group.MemberCount
            }
            for group in groups
        ],
        "total_groups_admin": len(groups)
    }


# 7. Check if user is admin of specific group
@router.get("/group-admin/check/{group_id}", status_code=status.HTTP_200_OK)
def check_group_admin(
    group_id: int,
    user: user_dependency,
    db: db_dependency
):
    """Check if current user is admin of a specific group."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")
    
    group = db.query(Group).filter(Group.GroupID == group_id).first()
    
    if group is None:
        raise HTTPException(status_code=404, detail="Group not found")

    is_admin = group.GroupAdminID == user.get("id")
    
    return {
        "user_id": user.get("id"),
        "group_id": group_id,
        "is_group_admin": is_admin,
        "group_name": group.GroupName
    }