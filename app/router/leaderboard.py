from fastapi import APIRouter, status
from sqlalchemy import text
from env.Disconnect_API.app.database import SessionLocal

router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)

# Leaderboard shows top users by travel score and badge count.
@router.get("/leaderboard", status_code=status.HTTP_200_OK)
def leaderboard():
    db = SessionLocal()
    try:
        sql = text(
            "SELECT u.ID, u.Username, u.Email, "
            "COALESCE(SUM(e.TravelScore), 0) AS total_travel_score, "
            "COUNT(DISTINCT e.BadgeID) AS badge_count "
            "FROM User u "
            "LEFT JOIN Earns e ON u.ID = e.ID "
            "GROUP BY u.ID, u.Username, u.Email "
            "ORDER BY total_travel_score DESC, badge_count DESC "
            "LIMIT 10"
        )
        rows = db.execute(sql).mappings().all()
        return {"leaderboard": [dict(row) for row in rows]}
    finally:
        db.close()


# Destination popularity shows the most wished-for destinations.
@router.get("/destination-popularity", status_code=status.HTTP_200_OK)
def destination_popularity():
    db = SessionLocal()
    try:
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
    finally:
        db.close()
