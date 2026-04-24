from fastapi import FastAPI
from passlib.context import CryptContext
from dotenv import load_dotenv

# These imports assume you are running the server from the same directory as the 'app' folder
from app.router import auth, badges, destinations, groups, leaderboard, travel_records, trips, users, wishlist
from app.database import engine, SessionLocal
import app.models as models
from app.models import User

# Load environment variables from .env file
load_dotenv()
# Load environment variables from .env file
load_dotenv()

app = FastAPI(title="DisConnect Travel API")
models.Base.metadata.create_all(bind=engine)

# Connect the modular router files
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(groups.router)
app.include_router(destinations.router)
app.include_router(wishlist.router)
app.include_router(travel_records.router)
app.include_router(trips.router)
app.include_router(badges.router)
app.include_router(leaderboard.router)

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
        else:
            # Ensure the admin account has admin rights and the default password
            needs_update = existing_admin.ISAdmin != 1
            if not password_context.verify("admin"[:72], existing_admin.hashed_password):
                needs_update = True
            if needs_update:
                existing_admin.ISAdmin = 1
                existing_admin.hashed_password = password_context.hash("admin"[:72])
                db.add(existing_admin)
                db.commit()
    finally:
        db.close()

@app.get("/")
def root():
    return {"message": "Welcome to the Modular DisConnect API!"}