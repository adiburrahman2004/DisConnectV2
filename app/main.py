from fastapi import FastAPI, Request, Form, Depends, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from dotenv import load_dotenv
from typing import Annotated
from datetime import timedelta
from sqlalchemy import text
# Internal imports
import app.models as models
from app.database import engine, SessionLocal
from app.models import User
from app.router import auth, badges, destinations, groups, leaderboard, travel_records, trips, users, wishlist
# Ensure these match your auth.py logic
from app.router.auth import authenticate_user, create_access_token, get_db
from app.router.auth import get_current_user

load_dotenv()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
app = FastAPI(title="DisConnect Travel API")
models.Base.metadata.create_all(bind=engine)

app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

# Routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(groups.router)
app.include_router(destinations.router)
app.include_router(wishlist.router)
app.include_router(travel_records.router)
app.include_router(trips.router)
app.include_router(badges.router)
app.include_router(leaderboard.router)

# --- FIX 1: Dependency Definition ---
# Use the Annotated type directly in the function arguments later
DbSession = Annotated[Session, Depends(get_db)]

@app.get("/login", response_class=HTMLResponse, include_in_schema=False)
def get_login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html")
@app.post("/login", response_class=HTMLResponse, include_in_schema=False)
def post_login(
    request: Request, 
    username: str = Form(...), 
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = authenticate_user(db, username, password)
    
    if not user:
        # Pass request, name, AND the extra context explicitly
        return templates.TemplateResponse(
            request=request, 
            name="login.html", 
            context={"error": "Invalid username or password"}
        )

    access_token = create_access_token(
        username=user.Username,
        is_admin=user.ISAdmin,
        user_id=user.ID,
        expires_delta=timedelta(minutes=30)
    )

    response = RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    response.set_cookie(
        key="access_token", 
        value=f"Bearer {access_token}", 
        httponly=True, 
        max_age=1800,
        samesite="lax"
    )
    
    return response
@app.get("/register", response_class=HTMLResponse, include_in_schema=False)
def get_register_page(request: Request):
    return templates.TemplateResponse(request=request, name="register.html")
@app.post("/register", response_class=HTMLResponse, include_in_schema=False)
def post_register(
    request: Request,
    email: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    phone_number: str = Form(...),
    gender: str = Form(...),
    db: Session = Depends(get_db)
):
    # 1. Check if user already exists
    existing_user = db.query(User).filter(
        (User.Email == email) | (User.Username == username)
    ).first()
    
    if existing_user:
        # Re-render the form and pass an error message
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "A user with this Email or Traveller ID already exists."}
        )

    # 2. Hash the password
    hashed_pw = pwd_context.hash(password[:72])

    # 3. Create the new user object
    new_user = User(
        Email=email,
        Username=username,
        Gender=gender,
        PhoneNumber=phone_number,
        hashed_password=hashed_pw,
        ISAdmin=0
    )

    # 4. Save to the database
    db.add(new_user)
    db.commit()

    # 5. Redirect the user to the login page so they can sign in
    return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

@app.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    # 1. Fetch the Travel Records (Feed)
    feed_query = text("""
        SELECT 
            tr.RecordID, 
            tr.Description, 
            tr.TimeStamp, 
            tr.UserID, 
            u.Username,
            d.Name AS DestinationName
        FROM TravelRecord tr
        LEFT JOIN Destination d ON tr.DestinationID = d.DestinationID
        LEFT JOIN User u ON tr.UserID = u.ID
        ORDER BY tr.TimeStamp DESC
        LIMIT 10
    """)
    recent_records = [dict(row) for row in db.execute(feed_query).mappings().all()]
    
    # 2. Fetch the Trending Destinations
    trending_query = text("""
        SELECT d.DestinationID, d.Name, d.Region, 
        COUNT(w.UserID) AS wish_count 
        FROM Destination d 
        LEFT JOIN WishdFor w ON d.DestinationID = w.DestinationID 
        GROUP BY d.DestinationID, d.Name, d.Region 
        ORDER BY wish_count DESC, d.Name
        LIMIT 5
    """)
    trending_dests = [dict(row) for row in db.execute(trending_query).mappings().all()]

    # 3. Fetch "On Tour" (Most recent unique travelers)
    # We use MAX(RecordID) to ensure we only get ONE location per user (their latest one)
    on_tour_query = text("""
        SELECT u.Username, d.Name AS DestinationName
        FROM TravelRecord tr
        JOIN User u ON tr.UserID = u.ID
        JOIN Destination d ON tr.DestinationID = d.DestinationID
        WHERE tr.RecordID IN (
            SELECT MAX(RecordID) 
            FROM TravelRecord 
            GROUP BY UserID
        )
        ORDER BY tr.TimeStamp DESC
        LIMIT 4
    """)
    on_tour_users = [dict(row) for row in db.execute(on_tour_query).mappings().all()]
    
    # 4. Pass ALL THREE variables to the template
    return templates.TemplateResponse(
        request=request, 
        name="home.html", 
        context={
            "records": recent_records, 
            "trending_destinations": trending_dests,
            "on_tour": on_tour_users  # <--- New context variable
        }
    )

# Default Admin Startup
@app.on_event("startup")
def create_default_admin():
    db = SessionLocal()
    try:
        password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        existing_admin = db.query(User).filter(User.Username == "admin").first()
        if existing_admin is None:
            admin = User(
                Email="admin@example.com",
                Username="admin",
                Gender="Admin",
                PhoneNumber="00000000000",
                hashed_password=password_context.hash("admin"[:72]),
                ISAdmin=1,
            )
            db.add(admin)
            db.commit()
    finally:
        db.close()
@app.get("/wishlist-page", response_class=HTMLResponse)
def get_wishlist_page(
    request: Request, 
    user: dict = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    # 1. Fetch ALL destinations and check if the logged-in user has them in their wishlist
    dest_query = text("""
        SELECT d.DestinationID, d.Name, d.Region,
               CASE WHEN w.UserID IS NOT NULL THEN 1 ELSE 0 END AS is_wished
        FROM Destination d
        LEFT JOIN WishdFor w ON d.DestinationID = w.DestinationID AND w.UserID = :user_id
    """)
    all_destinations = [dict(row) for row in db.execute(dest_query, {"user_id": user["id"]}).mappings().all()]

    # 2. Fetch Matches (Using the exact logic from your wishlist.py API)
    match_query = text("""
        SELECT 
            d.DestinationID, d.Name AS DestinationName, 
            COUNT(w2.UserID) AS TotalOtherUsers,
            GROUP_CONCAT(u.Username) AS MatchedUsernames,
            GROUP_CONCAT(u.ID) AS MatchedUserIDs
        FROM WishdFor w1
        JOIN Destination d ON w1.DestinationID = d.DestinationID
        JOIN WishdFor w2 ON w1.DestinationID = w2.DestinationID AND w1.UserID != w2.UserID
        JOIN User u ON w2.UserID = u.ID
        WHERE w1.UserID = :user_id
        GROUP BY d.DestinationID, d.Name
    """)
    match_rows = db.execute(match_query, {"user_id": user["id"]}).mappings().all()
    
    matches = []
    for row in match_rows:
        usernames = row["MatchedUsernames"].split(",") if row["MatchedUsernames"] else []
        matches.append({
            "DestinationID": row["DestinationID"],
            "DestinationName": row["DestinationName"],
            "MatchedCount": row["TotalOtherUsers"],
            "MatchedUsers": [{"Username": uname} for uname in usernames]
        })

    # 3. Sidebar: Fetch Trending & On Tour
    trending_query = text("""
        SELECT d.DestinationID, d.Name, d.Region, COUNT(w.UserID) AS wish_count 
        FROM Destination d LEFT JOIN WishdFor w ON d.DestinationID = w.DestinationID 
        GROUP BY d.DestinationID, d.Name, d.Region ORDER BY wish_count DESC, d.Name LIMIT 5
    """)
    trending_dests = [dict(row) for row in db.execute(trending_query).mappings().all()]

    on_tour_query = text("""
        SELECT u.Username, d.Name AS DestinationName FROM TravelRecord tr
        JOIN User u ON tr.UserID = u.ID JOIN Destination d ON tr.DestinationID = d.DestinationID
        WHERE tr.RecordID IN (SELECT MAX(RecordID) FROM TravelRecord GROUP BY UserID)
        ORDER BY tr.TimeStamp DESC LIMIT 4
    """)
    on_tour_users = [dict(row) for row in db.execute(on_tour_query).mappings().all()]

    return templates.TemplateResponse(
        request=request, 
        name="wishlist.html", 
        context={
            "destinations": all_destinations,
            "matches": matches,
            "trending_destinations": trending_dests,
            "on_tour": on_tour_users
        }
    )