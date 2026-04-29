from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

# Internal imports
from app.database import SessionLocal
from .auth import get_current_user  # JWT auth helper returns the current logged-in user

router = APIRouter(
    prefix="/features",
    tags=["Features"]
)

# ---------------- Dependencies ----------------

def get_db():
    db = SessionLocal()  # create a new DB session for each request
    try:
        yield db
    finally:
        db.close()  # always close the session after the request


db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]  # current user from JWT token


# ---------------- Routes ----------------

@router.get("/destinations", status_code=status.HTTP_200_OK)
def get_destinations(db: db_dependency):
    """List all available destinations from the Destination table."""
    query = text(
        "SELECT DestinationID, Name, Region, RecordID FROM Destination ORDER BY DestinationID"
    )  # raw SQL selects the destination rows
    result = db.execute(query)  # execute the SQL without ORM models
    return {"destinations": [dict(row) for row in result.mappings().all()]}  # return JSON serializable rows


@router.get("/wishlist", status_code=status.HTTP_200_OK)
def get_wishlist(user: user_dependency, db: db_dependency):
    """Show current user's wishlist by joining WishdFor and Destination."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    sql = text(
        "SELECT d.DestinationID, d.Name, d.Region, d.RecordID "
        "FROM WishdFor w "
        "JOIN Destination d ON w.DestinationID = d.DestinationID "
        "WHERE w.UserID = :user_id "
        "ORDER BY d.Name"
    )  # join wishlist entries to destination metadata
    rows = db.execute(sql, {"user_id": user["id"]}).mappings().all()
    return {
        "user_id": user["id"],
        "wishlist": [dict(row) for row in rows],
    }


@router.post("/wishlist/{destination_id}", status_code=status.HTTP_201_CREATED)
def add_to_wishlist(destination_id: int, user: user_dependency, db: db_dependency):
    """Add one destination into the current user's wishlist."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    check_sql = text(
        "SELECT 1 FROM Destination WHERE DestinationID = :destination_id"
    )
    destination_exists = db.execute(check_sql, {"destination_id": destination_id}).first()
    if not destination_exists:
        raise HTTPException(status_code=404, detail="Destination not found")

    insert_sql = text(
        "INSERT INTO WishdFor (UserID, DestinationID) VALUES (:user_id, :destination_id)"
    )
    try:
        db.execute(insert_sql, {"user_id": user["id"], "destination_id": destination_id})
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=400, detail="Could not add destination to wishlist")

    return {"message": "Destination added to wishlist", "destination_id": destination_id}


@router.delete("/wishlist/{destination_id}", status_code=status.HTTP_200_OK)
def remove_from_wishlist(destination_id: int, user: user_dependency, db: db_dependency):
    """Remove one destination from the current user's wishlist."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    delete_sql = text(
        "DELETE FROM WishdFor WHERE UserID = :user_id AND DestinationID = :destination_id"
    )
    result = db.execute(
        delete_sql,
        {"user_id": user["id"], "destination_id": destination_id},
    )
    db.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Wishlist item not found")

    return {"message": "Destination removed from wishlist", "destination_id": destination_id}


@router.get("/travel-records", status_code=status.HTTP_200_OK)
def get_travel_records(user: user_dependency, db: db_dependency):
    """Show travel records for the current user together with linked destination info."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    sql = text(
        "SELECT r.RecordID, r.Description, r.TimeStamp, r.UserID, "
        "d.DestinationID AS DestinationID, d.Name AS DestinationName, d.Region AS DestinationRegion "
        "FROM TravelRecord r "
        "LEFT JOIN Destination d ON r.RecordID = d.RecordID "
        "WHERE r.UserID = :user_id "
        "ORDER BY r.RecordID DESC"
    )
    rows = db.execute(sql, {"user_id": user["id"]}).mappings().all()
    return {"travel_records": [dict(row) for row in rows]}


@router.get("/trips", status_code=status.HTTP_200_OK)
def get_trips(db: db_dependency):
    """List trips with group and travel record references."""
    sql = text(
        "SELECT t.TripID, t.Status, t.Arival, t.Estimated_cost, t.Total_expences, "
        "t.RecordID, t.GroupID, g.GroupName "
        "FROM TRIP t "
        "LEFT JOIN `Group` g ON t.GroupID = g.GroupID "
        "ORDER BY t.TripID"
    )
    rows = db.execute(sql).mappings().all()
    return {"trips": [dict(row) for row in rows]}


@router.get("/badges", status_code=status.HTTP_200_OK)
def get_all_badges(db: db_dependency):
    """List every badge from the Badge table."""
    sql = text("SELECT BadgeID, Name, Description FROM Badge ORDER BY BadgeID")
    rows = db.execute(sql).mappings().all()
    return {"badges": [dict(row) for row in rows]}


@router.get("/badges/earned", status_code=status.HTTP_200_OK)
def get_earned_badges(user: user_dependency, db: db_dependency):
    """Show badges earned by current user with the travel score."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    sql = text(
        "SELECT b.BadgeID, b.Name, b.Description, e.TravelScore "
        "FROM Earns e "
        "JOIN Badge b ON e.BadgeID = b.BadgeID "
        "WHERE e.ID = :user_id "
        "ORDER BY b.BadgeID"
    )
    rows = db.execute(sql, {"user_id": user["id"]}).mappings().all()
    return {"earned_badges": [dict(row) for row in rows]}


@router.get("/leaderboard", status_code=status.HTTP_200_OK)
def get_leaderboard(db: db_dependency):
    """Top users by total travel score."""
    sql = text(
        "SELECT u.ID, u.Username, u.Email, "
        "SUM(e.TravelScore) AS total_travel_score "
        "FROM User u "
        "LEFT JOIN Earns e ON u.ID = e.ID "
        "GROUP BY u.ID, u.Username, u.Email "
        "ORDER BY total_travel_score DESC "
        "LIMIT 10"
    )
    rows = db.execute(sql).mappings().all()
    leaderboard = []
    for row in rows:
        record = dict(row)
        if record.get("total_travel_score") is None:
            record["total_travel_score"] = 0
        leaderboard.append(record)
    return {"leaderboard": leaderboard}


@router.get("/destination-popularity", status_code=status.HTTP_200_OK)
def get_destination_popularity(db: db_dependency):
    """Show destinations ordered by how many users have added them to wishlist."""
    sql = text(
        "SELECT d.DestinationID, d.Name, d.Region, "
        "COUNT(w.UserID) AS wish_count "
        "FROM Destination d "
        "LEFT JOIN WishdFor w ON d.DestinationID = w.DestinationID "
        "GROUP BY d.DestinationID, d.Name, d.Region "
        "ORDER BY wish_count DESC, d.Name"
    )
    rows = db.execute(sql).mappings().all()
    return {"destination_popularity": [dict(row) for row in rows]}


@router.post("/groups/{group_id}/join", status_code=status.HTTP_201_CREATED)
def join_group(
    group_id: int,
    paid_amount: float,
    user: user_dependency,
    db: db_dependency,
):
    """Add the current user into a group with a payment amount."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    group_check = db.execute(
        text("SELECT GroupID FROM `Group` WHERE GroupID = :group_id"),
        {"group_id": group_id},
    ).first()
    if not group_check:
        raise HTTPException(status_code=404, detail="Group not found")

    insert_sql = text(
        "INSERT INTO GroupMember (UserID, GroupID, Paid_amount) "
        "VALUES (:user_id, :group_id, :paid_amount)"
    )
    try:
        db.execute(
            insert_sql,
            {"user_id": user["id"], "group_id": group_id, "paid_amount": paid_amount},
        )
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=400, detail="Could not join group")

    update_sql = text(
        "UPDATE `Group` SET MemberCount = MemberCount + 1 WHERE GroupID = :group_id"
    )
    db.execute(update_sql, {"group_id": group_id})
    db.commit()

    return {"message": "Joined group", "group_id": group_id, "paid_amount": paid_amount}
