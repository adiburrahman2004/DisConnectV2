from typing import Annotated
from fastapi import APIRouter, HTTPException, Depends, status
from sqlalchemy.orm import Session

# Internal imports
from database import SessionLocal
from models import User, Group, GroupMember  # Import your new models
from .auth import get_current_user          # Authentication dependency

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

@router.get("/{group_id}/members", status_code=status.HTTP_200_OK)
def get_group_members(
    group_id: int, 
    db: db_dependency, 
    user: user_dependency # Requires login
):
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")

    # Using SQLAlchemy ORM Join instead of raw SQL text
    results = db.query(
        User.Email, 
        User.PhoneNumber, 
        GroupMember.Paid_amount, 
        Group.GroupName
    ).join(GroupMember, User.ID == GroupMember.UserID)\
     .join(Group, GroupMember.GroupID == Group.GroupID)\
     .filter(Group.GroupID == group_id).all()

    if not results:
        raise HTTPException(
            status_code=404, 
            detail="Group not found or has no members"
        )

    # results is a list of named tuples, FastAPI handles conversion to JSON
    # We can format it to match your previous response structure
    return {
        "group_name": results[0].GroupName,
        "members": [
            {
                "Email": r.Email,
                "PhoneNumber": r.PhoneNumber,
                "Paid_amount": r.Paid_amount
            } for r in results
        ]
    }

@router.post("/", status_code=status.HTTP_201_CREATED)
def create_group(
    group_name: str, 
    db: db_dependency, 
    user: user_dependency
):
    """Example helper route to create a new group."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")

    new_group = Group(
        GroupName=group_name,
        MemberCount=1 # Starting with the creator
    )
    
    db.add(new_group)
    db.commit()
    db.refresh(new_group)
    
    return {"message": "Group created", "group_id": new_group.GroupID}