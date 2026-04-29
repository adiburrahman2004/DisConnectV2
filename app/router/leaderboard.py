from fastapi import APIRouter, status, Request, HTTPException, Query
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import text
from app.database import SessionLocal
import traceback

templates = Jinja2Templates(directory="app/templates")

router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)


# Server-rendered leaderboard page
@router.get("/leaderboard-page", response_class=HTMLResponse, include_in_schema=False)
def leaderboard_page(
    request: Request,
    min_score: int = Query(0, ge=0),
    sort: str = Query("desc", regex="^(asc|desc)$")
):
    db = SessionLocal()
    try:
        sort = sort.lower()
        order_clause = "ASC" if sort == "asc" else "DESC"

        sql = text(
            "SELECT u.ID, u.Username, u.Email, "
            "SUM(e.TravelScore) AS total_travel_score "
            "FROM User u "
            "LEFT JOIN Earns e ON u.ID = e.ID "
            "GROUP BY u.ID, u.Username, u.Email "
            f"ORDER BY total_travel_score {order_clause} "
            "LIMIT 10"
        )
        rows = db.execute(sql).fetchall()

        dp_sql = text(
            "SELECT d.DestinationID, d.Name, d.Region, "
            "COUNT(w.UserID) AS wish_count "
            "FROM Destination d "
            "LEFT JOIN WishdFor w ON d.DestinationID = w.DestinationID "
            "GROUP BY d.DestinationID, d.Name, d.Region "
            "ORDER BY wish_count DESC, d.Name"
        )
        dp_rows = db.execute(dp_sql).fetchall()
        
        # Build leaderboard HTML
        leaderboard_html = ""
        filtered_rows = []
        for r in rows:
            score = r[3] if r[3] is not None else 0
            if score >= min_score:
                filtered_rows.append((r[1], r[2], score))

        for idx, (username, email, score) in enumerate(filtered_rows, 1):
            leaderboard_html += f"<tr><td>#{idx}</td><td><div>{username}</div><div style='font-size:0.9rem;color:#6b8fa0'>{email}</div></td><td>{score}</td></tr>"
        
        # Build destination popularity HTML
        dest_html = ""
        for r in dp_rows:
            dest_html += f"<tr><td><div>{r[1]}</div></td><td>{r[2]}</td><td style='text-align:right'>{r[3]}</td></tr>"
        
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Disconnect – Leaderboard</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    :root {{
      --sky: #7dd3ed; --sky-dark: #4ab0d8; --white: #ffffff; --surface: #eef7fb; --card-bg: #f4fafd;
      --border: #d6eef7; --text-dark: #1a2a30; --text-muted: #6b8fa0; --sidebar-w: 195px;
    }}
    body {{ font-family: 'DM Sans', sans-serif; background: var(--surface); color: var(--text-dark); min-height: 100vh; display: flex; }}
    .sidebar-left {{ width: var(--sidebar-w); background: var(--sky); padding: 1.5rem; display: flex; flex-direction: column; height: 100vh; position: sticky; top: 0; }}
    .brand img {{ width: 175px; }}
    .nav-menu {{ display: flex; flex-direction: column; gap: 0.25rem; margin-top: 1rem; }}
    .nav-item {{ display: flex; align-items: center; gap: .6rem; padding: .6rem .8rem; border-radius: 10px; color: var(--text-dark); text-decoration: none; font-weight: 600; }}
    .nav-item.active {{ background: rgba(255,255,255,.45); }}
    .main-content {{ flex: 1; padding: 2rem; overflow: auto; }}
    .page-title {{ font-size: 1.8rem; margin-bottom: 1.5rem; font-weight: 700; }}
    .section-card {{ background: var(--card-bg); border-radius: 16px; overflow: hidden; box-shadow: 0 2px 12px rgba(58,181,200,0.10); margin-bottom: 1.5rem; }}
    .section-card-header {{ background: var(--sky-dark); padding: 1rem 1.5rem; }}
    .section-card-header h2 {{ color: var(--white); font-size: 1.15rem; font-weight: 700; }}
    .table-wrapper {{ padding: 1.5rem; }}
    .filter-form {{ display: flex; flex-wrap: wrap; gap: 0.75rem; align-items: center; padding: 1.2rem 1.5rem; background: #f7fbfd; border-bottom: 1px solid var(--border); }}
    .filter-form label {{ font-size: 0.95rem; color: var(--text-dark); }}
    .filter-form select, .filter-form button {{ border: 1px solid var(--border); border-radius: 10px; padding: 0.75rem 1rem; font-family: 'DM Sans', sans-serif; font-size: 0.95rem; }}
    .filter-form select {{ background: #fff; color: var(--text-dark); min-width: 160px; }}
    .filter-form button {{ background: #87CEEB; color: var(--white); cursor: pointer; border: none; }}
    .filter-form button:hover {{ background: #4338ca; }}
    .reset-link {{ color: var(--sky-dark); text-decoration: none; font-weight: 600; margin-left: auto; }}
    table {{ width: 100%; border-collapse: collapse; }}
    th {{ text-align: left; padding: 0.85rem 1rem; border-bottom: 2px solid var(--border); font-weight: 600; color: var(--text-dark); }}
    td {{ padding: 0.85rem 1rem; border-bottom: 1px solid var(--border); }}
    tr:hover {{ background: rgba(58,181,200,0.05); }}
  </style>
</head>
<body>
  <aside class="sidebar-left">
    <div class="brand"><img src="/static/2Logo2.png" alt="Logo"></div>
    <nav class="nav-menu">
      <a href="/" class="nav-item">Home</a>
      <a href="/wishlist-page" class="nav-item">Wishlist</a>
      <a href="/groups/groups-page" class="nav-item">Groups</a>
      <a href="/trips-page" class="nav-item">My Trips</a>
      <a href="/destinations/page" class="nav-item">Destinations</a>
      <a href="/reports/leaderboard-page" class="nav-item active">Leaderboard</a>
      <a href="/users/profile" class="nav-item">Profile</a>
      <a href="/auth/logout" class="nav-item" style="margin-top:auto;color:#e53e3e;">Logout</a>
    </nav>
  </aside>

  <main class="main-content">
    <h1 class="page-title">Leaderboard</h1>
    <div class="section-card">
      <form class="filter-form" method="get" action="/reports/leaderboard-page">
        <label for="min_score">Filter minimum score:</label>
        <select id="min_score" name="min_score">
          <option value="0"{' selected' if min_score == 0 else ''}>Show all scores</option>
          <option value="10"{' selected' if min_score == 10 else ''}>Score ≥ 10</option>
          <option value="20"{' selected' if min_score == 20 else ''}>Score ≥ 20</option>
          <option value="50"{' selected' if min_score == 50 else ''}>Score ≥ 50</option>
        </select>
        <label for="sort">Sort order:</label>
        <select id="sort" name="sort">
          <option value="desc"{' selected' if sort == 'desc' else ''}>Highest first</option>
          <option value="asc"{' selected' if sort == 'asc' else ''}>Lowest first</option>
        </select>
        <button type="submit">Apply</button>
        <a href="/reports/leaderboard-page" class="reset-link">Reset</a>
      </form>
    </div>
    <div class="section-card">
      <div class="section-card-header"><h2>🏆 Top Travelers</h2></div>
      <div class="table-wrapper">
        <table>
          <thead><tr><th>Rank</th><th>User</th><th>Score</th></tr></thead>
          <tbody>{leaderboard_html or '<tr><td colspan="3" style="text-align:center;padding:2rem;color:#6b8fa0">No users on leaderboard yet.</td></tr>'}</tbody>
        </table>
      </div>
    </div>

    <div class="section-card">
      <div class="section-card-header"><h2>📍 Popular Destinations</h2></div>
      <div class="table-wrapper">
        <table>
          <thead><tr><th>Destination</th><th>Region</th><th style="text-align:right">Wishes</th></tr></thead>
          <tbody>{dest_html or '<tr><td colspan="3" style="text-align:center;padding:2rem;color:#6b8fa0">No destinations yet.</td></tr>'}</tbody>
        </table>
      </div>
    </div>
  </main>
</body>
</html>"""
        return HTMLResponse(content=html, status_code=200)
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
    finally:
        db.close()


# Leaderboard shows top users by travel score.
@router.get("/leaderboard", status_code=status.HTTP_200_OK)
def leaderboard():
    db = SessionLocal()
    try:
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
