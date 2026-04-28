import os
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi import Form
from app.database import SessionLocal
from app.models import User

# Load JWT secret key from the environment.
# If this fallback value is used, update SECRET_KEY for production.
SECRET_KEY = os.getenv("SECRET_KEY", "default_secret_key_replace_me")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 20

# Auth router puts all endpoints under /auth.
router = APIRouter(prefix="/auth", tags=["auth"])

# Password hashing helper.
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# IMPORTANT UPDATE: auto_error=False prevents FastAPI from instantly failing if the header is missing
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token", auto_error=False)
templates = Jinja2Templates(directory="app/templates")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
# Database session dependency.
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

DbSession = Annotated[Session, Depends(get_db)]

# Request body for creating a new user.
class CreateUserRequest(BaseModel):
    email: str
    username: str
    password: str = Field(max_length=72)
    phone_number: str
    gender: str
    is_admin: int = 0

# Response body for user info in the token response.
class UserInfo(BaseModel):
    id: int
    username: str
    email: str
    is_admin: int

# Response body for the access token endpoint.
class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserInfo

# Check a plaintext password against the hashed password.
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(safe_truncate_password(plain_password), hashed_password)
def safe_truncate_password(password: str) -> str:
    """Safely truncates passwords to 72 BYTES to prevent bcrypt 5.0+ crashes."""
    return password.encode('utf-8')[:72].decode('utf-8', 'ignore')
# Confirm the user exists and the password is correct.
def authenticate_user(db: Session, username: str, password: str):
    user = db.query(User).filter(User.Username == username).first()
    if not user:
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user

# Create a JWT access token for the authenticated user.
def create_access_token(username: str, is_admin: int, user_id: int, expires_delta: timedelta = None) -> str:
    # Set a default expiration if none is provided
    if expires_delta is None:
        expires_delta = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        
    payload = {
        "sub": username,
        "id": user_id,
        "is_admin": is_admin,
        "exp": datetime.now(timezone.utc) + expires_delta,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

# Decode the JWT and return the current user payload.
def get_current_user(request: Request, token: str = Depends(oauth2_scheme)):
    # 1. Check if token was provided in the header. If not, check cookies.
    if not token:
        cookie_token = request.cookies.get("access_token")
        if cookie_token:
            # We strip the "Bearer " prefix that we set in main.py
            token = cookie_token.replace("Bearer ", "").strip()
            
    # 2. If STILL no token, reject the request
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. Please log in.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 3. Decode the token
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        user_id: int = payload.get("id")
        is_admin: int = payload.get("is_admin")
        if username is None or user_id is None:
            raise ValueError("Invalid token payload")
        return {"username": username, "id": user_id, "is_admin": is_admin}
    except (JWTError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Create a new user in the database.
@router.post("/", status_code=status.HTTP_201_CREATED)
def create_user(user: CreateUserRequest, db: DbSession):
    existing_user = db.query(User).filter(
        (User.Email == user.email) | (User.Username == user.username)
    ).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email or username already exists",
        )

    hashed_password = pwd_context.hash(safe_truncate_password(user.password))
    new_user = User(
        Email=user.email,
        Username=user.username,
        Gender=user.gender,
        PhoneNumber=user.phone_number,
        hashed_password=hashed_password,
        ISAdmin=user.is_admin,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {"id": new_user.ID, "username": new_user.Username, "email": new_user.Email}

# Login endpoint returns a JWT bearer token.
@router.post("/token", response_model=TokenResponse)
def login_to_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DbSession,
):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        username=user.Username,
        is_admin=user.ISAdmin,
        user_id=user.ID,
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.ID,
            "username": user.Username,
            "email": user.Email,
            "is_admin": user.ISAdmin,
        },
    }


@router.get("/login", response_class=HTMLResponse, include_in_schema=False)
def get_login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html")

@router.post("/login", response_class=HTMLResponse, include_in_schema=False)
def post_login(
    request: Request, username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)
):
    user = authenticate_user(db, username, password)
    if not user:
        return templates.TemplateResponse(request=request, name="login.html", context={"error": "Invalid username or password"})

    access_token = create_access_token(
        username=user.Username, is_admin=user.ISAdmin, user_id=user.ID, expires_delta=timedelta(minutes=30)
    )
    response = RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    response.set_cookie(key="access_token", value=f"Bearer {access_token}", httponly=True, max_age=1800, samesite="lax")
    return response

@router.get("/register", response_class=HTMLResponse, include_in_schema=False)
def get_register_page(request: Request):
    return templates.TemplateResponse(request=request, name="register.html")

@router.post("/register", response_class=HTMLResponse, include_in_schema=False)
def post_register(
    request: Request, email: str = Form(...), username: str = Form(...), password: str = Form(...),
    phone_number: str = Form(...), gender: str = Form(...), db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter((User.Email == email) | (User.Username == username)).first()
    if existing_user:
        return templates.TemplateResponse(request=request, name="register.html", context={"error": "User exists."})

    hashed_pw = pwd_context.hash(safe_truncate_password(password))
    new_user = User(Email=email, Username=username, Gender=gender, PhoneNumber=phone_number, hashed_password=hashed_pw, ISAdmin=0)
    db.add(new_user)
    db.commit()
    return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
@router.get("/logout", include_in_schema=False)
def logout():
    response = RedirectResponse(url="/auth/login", status_code=status.HTTP_302_FOUND)
    response.delete_cookie(key="access_token")
    return response