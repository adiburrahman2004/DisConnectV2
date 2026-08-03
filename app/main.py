import os
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from passlib.context import CryptContext
from dotenv import load_dotenv
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

# Internal imports
import app.models as models
from app.database import engine, SessionLocal
from app.models import User

# Import your routers
from app.router import auth, badges, destinations, groups, leaderboard, travel_records, trips, users, wishlist, home

# New imports for DB wait
import time
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

load_dotenv()
app = FastAPI(title="DisConnect Travel API")

# Wait-for-DB helper
def wait_for_db(engine, retries=10, delay=3):
    for i in range(retries):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except OperationalError:
            print("Waiting for DB... retry", i + 1)
            time.sleep(delay)
    raise RuntimeError("Database not available")

# Ensure DB is ready before creating tables
wait_for_db(engine)

models.Base.metadata.create_all(bind=engine)

# --- Path Configuration ---
# This automatically finds the 'app' directory, no matter where you start the server from
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
static_path = os.path.join(BASE_DIR, "static")
templates_path = os.path.join(BASE_DIR, "templates")

# Mount Static Files and Templates using the absolute paths
app.mount("/static", StaticFiles(directory=static_path), name="static")
templates = Jinja2Templates(directory=templates_path)

# --- Routers ---
app.include_router(home.router) 
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(groups.router)
app.include_router(destinations.router)
app.include_router(wishlist.router)
app.include_router(travel_records.router)
app.include_router(trips.router)
app.include_router(badges.router)
app.include_router(leaderboard.router)

# --- Default Admin Startup ---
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

# --- Routes ---
@app.get("/login", response_class=HTMLResponse)
def get_login_page(request: Request):
    """Serves the login.html page to the browser."""
    return templates.TemplateResponse(
        request=request, 
        name="login.html"
    )
