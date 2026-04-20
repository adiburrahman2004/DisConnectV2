from typing import Annotated
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from passlib.context import CryptContext

# Internal imports
from database import SessionLocal
from models import User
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
def get_all_users(db: db_dependency):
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