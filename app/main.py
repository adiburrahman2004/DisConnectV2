from fastapi import FastAPI
import models
from database import engine
from dotenv import load_dotenv
from router import users, groups, auth

# Load environment variables from .env file
load_dotenv()

app = FastAPI(title="DisConnect Travel API")
models.Base.metadata.create_all(bind=engine)
# Connect the modular router files
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(groups.router)

@app.get("/")
def root():
    return {"message": "Welcome to the Modular DisConnect API!"}