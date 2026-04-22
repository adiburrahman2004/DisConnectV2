from fastapi import APIRouter, status
from sqlalchemy import text
from database import SessionLocal

router = APIRouter(
    prefix="/trips",
    tags=["Trips"]
)


# List all trips and link to group names.
@router.get("/", status_code=status.HTTP_200_OK)
def list_trips():
    db = SessionLocal()
    try:
        sql = text(
            "SELECT t.TripID, t.Status, t.Arival, t.Estimated_cost, t.Total_expences, "
            "t.RecordID, t.GroupID, g.GroupName "
            "FROM TRIP t "
            "LEFT JOIN `Group` g ON t.GroupID = g.GroupID "
            "ORDER BY t.TripID"
        )
        rows = db.execute(sql).mappings().all()
        return {"trips": [dict(row) for row in rows]}
    finally:
        db.close()
