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

# Dependency Definition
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
            "on_tour": on_tour_users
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

    # 2. Fetch Matches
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

@app.post("/wishlist/add")
def add_to_wishlist(
    destination_id: int, 
    user: dict = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    # Check if it already exists to prevent duplicates
    check_sql = text("SELECT 1 FROM WishdFor WHERE UserID = :uid AND DestinationID = :did")
    exists = db.execute(check_sql, {"uid": user["id"], "did": destination_id}).first()
    
    if not exists:
        # Add to WishdFor table
        insert_sql = text("INSERT INTO WishdFor (UserID, DestinationID) VALUES (:uid, :did)")
        db.execute(insert_sql, {"uid": user["id"], "did": destination_id})
        db.commit()
        
    return {"message": "Added to Wishlist!"}

@app.post("/groups/create") 
def create_group(
    group_name: str = Form(...), # <-- Fixed this line!
    user: dict = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    # 1. CHECK IF GROUP ALREADY EXISTS
    check_sql = text("""
        SELECT GroupID 
        FROM `Group` 
        WHERE GroupName = :group_name AND GroupAdminID = :admin_id
    """)
    existing_group_id = db.execute(check_sql, {
        "group_name": group_name, 
        "admin_id": user["id"]
    }).scalar()
    
    # 2. IF IT EXISTS, STOP AND RETURN IT
    if existing_group_id:
        return {
            "message": "Group already exists!", 
            "GroupID": existing_group_id
        }
        
    # 3. IF IT DOES NOT EXIST, CREATE IT
    insert_sql = text("""
        INSERT INTO `Group` (GroupName, GroupAdminID) 
        VALUES (:group_name, :admin_id)
    """)
    result = db.execute(insert_sql, {
        "group_name": group_name,
        "admin_id": user["id"]
    })
    new_group_id = result.lastrowid 
    
    # Don't forget to add the admin to the GroupMember table too!
    insert_member_sql = text("""
        INSERT INTO GroupMember (GroupID, UserID) 
        VALUES (:group_id, :admin_id)
    """)
    db.execute(insert_member_sql, {
        "group_id": new_group_id, 
        "admin_id": user["id"]
    })
    
    db.commit()
    
    return {"message": "New group created successfully!", "GroupID": new_group_id}

@app.get("/trips-page", response_class=HTMLResponse)
def get_trips_page(
    request: Request, 
    user: dict = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    # This SQL combines actual Trips AND Wishlist items into one list!
    sql = text("""
        SELECT DISTINCT 
            t.TripID, 
            t.Status, 
            CAST(t.Arival AS CHAR) AS Arival, 
            t.Estimated_cost, 
            t.GroupID, 
            g.GroupName, 
            g.GroupAdminID,
            'RealTrip' AS RecordType
        FROM TRIP t
        JOIN `Group` g ON t.GroupID = g.GroupID
        LEFT JOIN GroupMember gm ON g.GroupID = gm.GroupID
        WHERE g.GroupAdminID = :user_id OR gm.UserID = :user_id
        
        UNION ALL
        
        SELECT 
            0 AS TripID, 
            'Planned' AS Status, 
            'Matches Pending...' AS Arival, 
            0.0 AS Estimated_cost, 
            0 AS GroupID, 
            d.Name AS GroupName, 
            :user_id AS GroupAdminID,
            'Wishlist' AS RecordType
        FROM WishdFor w
        JOIN Destination d ON w.DestinationID = d.DestinationID
        WHERE w.UserID = :user_id
    """)
    
    trips = [dict(row) for row in db.execute(sql, {"user_id": user["id"]}).mappings().all()]

    return templates.TemplateResponse(
        request=request, 
        name="trips.html", 
        context={
            "trips": trips,
            "current_user_id": user["id"]
        }
    )

@app.post("/trips/{trip_id}/start")
def start_trip(
    trip_id: int, 
    user: dict = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    # Update the status to Ongoing
    sql = text("""
        UPDATE TRIP 
        SET Status = 'Ongoing' 
        WHERE TripID = :trip_id
    """)
    
    db.execute(sql, {"trip_id": trip_id})
    db.commit()
    
    return {"message": "Trip started successfully!"}

@app.post("/trips/{trip_id}/complete")
def complete_trip(
    trip_id: int, 
    user: dict = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    # 1. Update the trip status to Completed
    update_trip_sql = text("""
        UPDATE TRIP 
        SET Status = 'Completed' 
        WHERE TripID = :trip_id
    """)
    db.execute(update_trip_sql, {"trip_id": trip_id})
    
    # 2. Find the GroupID associated with this trip
    get_group_sql = text("""
        SELECT GroupID 
        FROM TRIP 
        WHERE TripID = :trip_id
    """)
    group_id = db.execute(get_group_sql, {"trip_id": trip_id}).scalar()
    
    # 3. Add +1 to the group's score
    if group_id:
        update_score_sql = text("""
            UPDATE `Group` 
            SET TravelScore = TravelScore + 1 
            WHERE GroupID = :group_id
        """)
        db.execute(update_score_sql, {"group_id": group_id})
        
    # 4. Save all changes to the database
    db.commit()
    
    return {"message": "Trip completed! +1 Travel Score awarded."}