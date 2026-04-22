from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from database import SessionLocal
from .auth import get_current_user

router = APIRouter(
    prefix="/wishlist",
    tags=["Wishlist"]
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]


# Show wishlist entries for the logged-in user.
@router.get("/", status_code=status.HTTP_200_OK)
def list_wishlist(user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    sql = text(
        "SELECT d.DestinationID, d.Name, d.Region, d.RecordID "
        "FROM WishdFor w "
        "JOIN Destination d ON w.DestinationID = d.DestinationID "
        "WHERE w.UserID = :user_id "
        "ORDER BY d.Name"
    )
    rows = db.execute(sql, {"user_id": user["id"]}).mappings().all()
    return {"wishlist": [dict(row) for row in rows]}


# Add one destination to the logged-in user's wishlist.
@router.post("/{destination_id}", status_code=status.HTTP_201_CREATED)
def add_wishlist(destination_id: int, user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    # Simple insert into WishdFor table.
    sql = text(
        "INSERT INTO WishdFor (UserID, DestinationID) VALUES (:user_id, :destination_id)"
    )
    db.execute(sql, {"user_id": user["id"], "destination_id": destination_id})
    db.commit()
    return {"message": "Added to wishlist", "destination_id": destination_id}


# Remove one destination from the logged-in user's wishlist.
@router.delete("/{destination_id}", status_code=status.HTTP_200_OK)
def remove_wishlist(destination_id: int, user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")

    sql = text(
        "DELETE FROM WishdFor WHERE UserID = :user_id AND DestinationID = :destination_id"
    )
    db.execute(sql, {"user_id": user["id"], "destination_id": destination_id})
    db.commit()
    return {"message": "Removed from wishlist", "destination_id": destination_id}
