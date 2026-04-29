from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import SessionLocal
from .auth import get_current_user
from pydantic import BaseModel
import traceback

templates = Jinja2Templates(directory="app/templates")

router = APIRouter(
    prefix="/destinations",
    tags=["Destinations"]
)


class DestinationCreate(BaseModel):
    name: str
    region: str
    record_id: int


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]


# Server-rendered destinations page
@router.get("/page", response_class=HTMLResponse, include_in_schema=False)
def destinations_page(request: Request, user: dict | None = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        if user is None:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        # Fetch all destinations from database
        sql = text(
            "SELECT DestinationID, Name, Region "
            "FROM Destination "
            "ORDER BY DestinationID DESC"
        )
        rows = db.execute(sql).fetchall()
        
        # Build table rows HTML dynamically from database results
        dest_rows_html = ""
        for r in rows:
            dest_rows_html += f'<tr><td>{r[1]}</td><td>{r[2]}</td><td><a href="/destinations/{r[0]}/records-page"><button class="btn-view">Show Records</button></a></td></tr>'
        
        # Build complete HTML response with sidebar and styling
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Disconnect – Destinations</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    :root {{
      --sky: #7dd3ed; --sky-dark: #4ab0d8; --sky-btn: #3ab5c8; --white: #ffffff;
      --surface: #eef7fb; --card-bg: #f4fafd; --border: #d6eef7; --text-dark: #1a2a30;
      --text-muted: #6b8fa0; --sidebar-w: 195px;
    }}
    body {{ font-family: 'DM Sans', sans-serif; background: var(--surface); color: var(--text-dark); min-height: 100vh; display: flex; }}
    .sidebar-left {{ width: var(--sidebar-w); background: var(--sky); padding: 1.5rem; display: flex; flex-direction: column; height: 100vh; position: sticky; top: 0; }}
    .brand img {{ width: 160px; }}
    .nav-menu {{ display: flex; flex-direction: column; gap: 0.15rem; margin-top: 1rem; flex: 1; }}
    .nav-item {{ display: flex; align-items: center; gap: 0.75rem; padding: 0.65rem 0.85rem; border-radius: 10px; text-decoration: none; color: var(--text-dark); font-size: 0.95rem; font-weight: 500; }}
    .nav-item.active {{ background: rgba(255,255,255,0.5); font-weight: 600; }}
    .nav-item:hover {{ background: rgba(255,255,255,0.35); }}
    .main-content {{ flex: 1; padding: 2rem; overflow-y: auto; }}
    .page-title {{ font-size: 1.8rem; margin-bottom: 1.5rem; font-weight: 700; }}
    .section-card {{ background: var(--card-bg); border-radius: 16px; overflow: hidden; box-shadow: 0 2px 12px rgba(58,181,200,0.10); }}
    .section-card-header {{ background: var(--sky-dark); padding: 1rem 1.5rem; }}
    .section-card-header h2 {{ color: var(--white); font-size: 1.15rem; font-weight: 700; }}
    .table-wrapper {{ padding: 1.5rem; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th {{ text-align: left; padding: 0.75rem; font-weight: 600; border-bottom: 2px solid var(--border); }}
    td {{ padding: 0.75rem; border-bottom: 1px solid var(--border); }}
    tr:hover {{ background: rgba(58,181,200,0.05); }}
    .btn-view {{ background: var(--sky-btn); color: var(--white); border: none; padding: 0.5rem 1rem; border-radius: 6px; cursor: pointer; font-weight: 600; }}
    .btn-view:hover {{ background: #1e9bbf; }}
  </style>
</head>
<body>
  <aside class="sidebar-left">
    <div class="brand"><img src="/static/2Logo2.png" alt="Disconnect Logo"></div>
    <nav class="nav-menu">
      <a href="/" class="nav-item">Home</a>
      <a href="/wishlist-page" class="nav-item">Wishlist</a>
      <a href="/groups/groups-page" class="nav-item">Groups</a>
      <a href="/trips-page" class="nav-item">My Trips</a>
      <a href="/destinations/page" class="nav-item active">Destinations</a>
      <a href="/reports/leaderboard-page" class="nav-item">Leaderboard</a>
      <a href="/users/profile" class="nav-item">Profile</a>
      <a href="/auth/logout" class="nav-item" style="margin-top:auto;color:#e53e3e;">Logout</a>
    </nav>
  </aside>

  <main class="main-content">
    <h1 class="page-title"> Destinations</h1>
    <div class="section-card">
      <div class="section-card-header"><h2>Browse All Destinations</h2></div>
      <div class="table-wrapper">
        <table>
          <thead>
            <tr>
              <th>Destination Name</th>
              <th>Region</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {dest_rows_html}
          </tbody>
        </table>
      </div>
    </div>
  </main>
</body>
</html>"""
        return HTMLResponse(content=html, status_code=200)
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


@router.get("/{destination_id}/records-page", response_class=HTMLResponse, include_in_schema=False)
def destination_records_page(
    request: Request,
    destination_id: int,
    user: dict | None = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        if user is None:
            raise HTTPException(status_code=401, detail="Not authenticated")

        # Verify destination exists
        dest_sql = text("SELECT DestinationID, Name, Region FROM Destination WHERE DestinationID = :dest_id")
        dest = db.execute(dest_sql, {"dest_id": destination_id}).mappings().first()
        if not dest:
            raise HTTPException(status_code=404, detail="Destination not found")

        # Retrieve travel stories for this destination
        sql = text("""
            SELECT tr.RecordID, tr.Description, tr.TimeStamp, u.Username, u.Email
            FROM TravelRecord tr
            INNER JOIN User u ON tr.UserID = u.ID
            WHERE tr.DestinationID = :dest_id
            ORDER BY tr.TimeStamp DESC
        """)
        records = db.execute(sql, {"dest_id": destination_id}).mappings().all()

        # Build travel story cards and visitor list
        story_html = ""
        visitor_names = set()
        visitor_html = ""
        for r in records:
            story_html += (
                f'<div class="story-card">'
                f'<p class="story-text">{r.Description}</p>'
                f'<div class="story-meta">By {r.Username} • {r.TimeStamp}</div>'
                f'</div>'
            )
            if r.Username not in visitor_names:
                visitor_names.add(r.Username)
                visitor_html += f'<li>{r.Username} <span>({r.Email})</span></li>'

        if not story_html:
            story_html = '<div class="empty-state">No travel stories found for this destination.</div>'
        if not visitor_html:
            visitor_html = '<li>No travelers have recorded this destination yet.</li>'

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Disconnect – {dest['Name']} Records</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    :root {{
      --sky: #7dd3ed; --sky-dark: #4ab0d8; --sky-btn: #3ab5c8; --white: #ffffff;
      --surface: #eef7fb; --card-bg: #f4fafd; --border: #d6eef7; --text-dark: #1a2a30;
      --text-muted: #6b8fa0; --sidebar-w: 195px;
    }}
    body {{ font-family: 'DM Sans', sans-serif; background: var(--surface); color: var(--text-dark); min-height: 100vh; display: flex; }}
    .sidebar-left {{ width: var(--sidebar-w); background: var(--sky); padding: 1.5rem; display: flex; flex-direction: column; height: 100vh; position: sticky; top: 0; }}
    .brand img {{ width: 160px; }}
    .nav-menu {{ display: flex; flex-direction: column; gap: 0.15rem; margin-top: 1rem; flex: 1; }}
    .nav-item {{ display: flex; align-items: center; gap: 0.75rem; padding: 0.65rem 0.85rem; border-radius: 10px; text-decoration: none; color: var(--text-dark); font-size: 0.95rem; font-weight: 500; }}
    .nav-item.active {{ background: rgba(255,255,255,0.5); font-weight: 600; }}
    .nav-item:hover {{ background: rgba(255,255,255,0.35); }}
    .main-content {{ flex: 1; padding: 2rem; overflow-y: auto; }}
    .page-title {{ font-size: 1.8rem; margin-bottom: 1rem; font-weight: 700; }}
    .section-grid {{ display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(240px, 1fr); gap: 1.5rem; }}
    .section-card {{ background: var(--card-bg); border-radius: 16px; overflow: hidden; box-shadow: 0 2px 12px rgba(58,181,200,0.10); }}
    .section-card-header {{ background: var(--sky-dark); padding: 1rem 1.5rem; }}
    .section-card-header h2 {{ color: var(--white); font-size: 1.15rem; font-weight: 700; }}
    .content-wrapper {{ padding: 1.5rem; }}
    .story-card {{ background: #fff; border: 1px solid var(--border); border-radius: 14px; padding: 1rem 1.15rem; margin-bottom: 1rem; }}
    .story-text {{ margin-bottom: 0.85rem; line-height: 1.6; color: var(--text-dark); }}
    .story-meta {{ font-size: 0.88rem; color: var(--text-muted); }}
    .visitor-list {{ list-style: none; padding: 0; margin: 0; }}
    .visitor-list li {{ padding: 0.8rem 0; border-bottom: 1px solid var(--border); font-size: 0.95rem; }}
    .visitor-list li span {{ color: var(--text-muted); font-size: 0.9rem; }}
    .empty-state {{ padding: 1.25rem; color: var(--text-muted); }}
    .back-link {{ display: inline-block; margin-bottom: 1rem; padding: 0.75rem 1rem; background: var(--white); border: 1px solid var(--border); border-radius: 12px; text-decoration: none; color: var(--text-dark); }}
  </style>
</head>
<body>
  <aside class="sidebar-left">
    <div class="brand"><img src="/static/2Logo2.png" alt="Disconnect Logo"></div>
    <nav class="nav-menu">
      <a href="/" class="nav-item"> Home</a>
      <a href="/wishlist-page" class="nav-item"> Wishlist</a>
      <a href="/groups/groups-page" class="nav-item"> Groups</a>
      <a href="/trips-page" class="nav-item">🗺️ My Trips</a>
      <a href="/destinations/page" class="nav-item active"> Destinations</a>
      <a href="/reports/leaderboard-page" class="nav-item"> Leaderboard</a>
      <a href="/users/profile" class="nav-item"> Profile</a>
      <a href="/auth/logout" class="nav-item" style="margin-top:auto;color:#e53e3e;"> Logout</a>
    </nav>
  </aside>
  <main class="main-content">
    <a href="/destinations/page" class="back-link">← Back to Destinations</a>
    <h1 class="page-title">{dest['Name']} • {dest['Region']}</h1>
    <div class="section-grid">
      <div class="section-card">
        <div class="section-card-header"><h2>Travel Stories</h2></div>
        <div class="content-wrapper">
          {story_html}
        </div>
      </div>
      <div class="section-card">
        <div class="section-card-header"><h2>Visitors</h2></div>
        <div class="content-wrapper">
          <ul class="visitor-list">
            {visitor_html}
          </ul>
        </div>
      </div>
    </div>
  </main>
</body>
</html>"""
        return HTMLResponse(content=html, status_code=200)
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


# List all destinations from the database (API)
@router.get("/", status_code=status.HTTP_200_OK)
def list_destinations(db: db_dependency):
    sql = text(
        "SELECT DestinationID, Name, Region "
        "FROM Destination "
        "ORDER BY DestinationID desc"
    )
    rows = db.execute(sql).mappings().all()
    return {"destinations": [dict(row) for row in rows]}


@router.post("/", status_code=status.HTTP_201_CREATED)
def add_destination(
    name: str,
    region: str,
    user: user_dependency,
    db: db_dependency,
):
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")
    # if user.get("is_admin") != 1:
    #     raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin required")
    sql = text(
        "INSERT INTO Destination (Name, Region) "
        "VALUES (:name, :region)"
    )
    try:
        db.execute(sql, {"name": name, "region": region})
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    return {"message": "Destination created", "destination": {"Name": name, "Region": region}}


@router.get("/{destination_id}/records", status_code=status.HTTP_200_OK)
def get_destination_travel_records(
    destination_id: int, 
    db: db_dependency
):
    """Retrieve all user travel records/stories for a specific destination."""
    
    # Check if the destination exists first
    check_sql = text("SELECT Name FROM Destination WHERE DestinationID = :dest_id")
    dest = db.execute(check_sql, {"dest_id": destination_id}).mappings().first()
    
    if not dest:
        raise HTTPException(status_code=404, detail="Destination not found")

    # SQL query to join TravelRecord with User (to see who wrote it)
    # We filter by the DestinationID provided in the URL
    sql = text("""
        SELECT tr.RecordID,tr.Description,tr.TimeStamp,u.Username,u.Email
        FROM TravelRecord tr
        JOIN User u ON tr.UserID = u.ID
        WHERE tr.DestinationID = :dest_id
        ORDER BY tr.TimeStamp DESC
    """)
    
    records = db.execute(sql, {"dest_id": destination_id}).mappings().all()
    travel_stories = [{"RecordID": r.RecordID, "Description": r.Description, "TimeStamp": str(r.TimeStamp), "Username": r.Username, "Email": r.Email} for r in records]

    return {
        "destination_name": dest["Name"],
        "total_records": len(records),
        "travel_stories": travel_stories
    }