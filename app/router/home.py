# app/router/home.py
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.router.auth import get_db

router = APIRouter(tags=["Home"])
templates = Jinja2Templates(directory="app/templates")

@router.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    feed_query = text("""
        SELECT tr.RecordID, tr.Description, tr.TimeStamp, tr.UserID, u.Username, d.Name AS DestinationName
        FROM TravelRecord tr
        LEFT JOIN Destination d ON tr.DestinationID = d.DestinationID
        LEFT JOIN User u ON tr.UserID = u.ID
        ORDER BY tr.TimeStamp DESC LIMIT 10
    """)
    recent_records = [dict(row) for row in db.execute(feed_query).mappings().all()]
    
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
        request=request, name="home.html", 
        context={"records": recent_records, "trending_destinations": trending_dests, "on_tour": on_tour_users}
    )