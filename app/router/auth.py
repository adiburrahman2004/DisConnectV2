import os
from datetime import datetime, timedelta, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from jose import jwt, JWTError

from database import SessionLocal
from models import User

# It's better to load the secret key from your .env file rather than hardcoding it
SECRET_KEY = os.getenv("SECRET_KEY", "default_secret_key_replace_me")
ALGORITHM = "HS256"

# Setup the router
router = APIRouter(
    prefix="/auth",
    tags=["auth"]
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
# Ensure the tokenUrl matches the prefix and endpoint exactly
OAuth2_bearer = OAuth2PasswordBearer(tokenUrl="auth/token")

# --- Dependencies ---
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]

# --- Pydantic Models ---
class CreateUserRequest(BaseModel):
    email: str
    username: str
    password: str = Field(max_length=72)
    phone_number: str
    gender: str
    is_admin: int = 0  # Default to non-admin
    

class TokenResponse(BaseModel):
    access_token: str
    token_type: str

# --- Helper Functions ---
def authenticate_user(db: Session, username: str, password: str):
    user = db.query(User).filter(User.Username == username).first()
    if not user:
        return False
    # Truncate to 72 bytes to avoid the ValueError
    if not pwd_context.verify(password[:72], user.hashed_password):
        return False
    return user

def create_access_token(username: str, is_admin: int, user_id: int, expires_delta: timedelta):
    encode = {"sub": username, "id": user_id, "is_admin": is_admin}
    expires = datetime.now(timezone.utc) + expires_delta
    encode.update({"exp": expires})
    return jwt.encode(encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: Annotated[str, Depends(OAuth2_bearer)]):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        user_id: int = payload.get("id")
        is_admin: int = payload.get("is_admin")
        
        if username is None or user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, 
                detail="Invalid Credentials"
            )
        return {"username": username, "id": user_id, "is_admin": is_admin}
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Invalid Credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

# --- Endpoints ---
@router.post("/", status_code=status.HTTP_201_CREATED)
def create_user(user: CreateUserRequest, db: db_dependency):
    existing_user = db.query(User).filter(
        (User.Email == user.email) | (User.Username == user.username)
    ).first()
    
    if existing_user:
        raise HTTPException(
            status_code=400, 
            detail="User with this email or username already exists"
        )

    new_user = User(
        Email=user.email,
        Username=user.username,
        Gender=user.gender,  # ADD THIS
        PhoneNumber=user.phone_number,  # ADD THIS
        hashed_password=pwd_context.hash(user.password[:72]), 
        ISAdmin=user.is_admin
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"id": new_user.ID, "username": new_user.Username, "email": new_user.Email}  # ADD RETURN
@router.post("/token", response_model=TokenResponse)
def login_to_access_token(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: db_dependency):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = create_access_token(
        username=user.Username, 
        is_admin=user.ISAdmin,
        user_id=user.ID, 
        expires_delta=timedelta(minutes=20)
    )
    return {"access_token": token, "token_type": "bearer"}