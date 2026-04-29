from typing import Annotated
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import text
from sqlalchemy.orm import Session
from passlib.context import CryptContext
import traceback

# Internal imports
from app.database import SessionLocal
from app.models import User, Group
from .auth import get_current_user # Matches your auth.py filename

router = APIRouter(
    prefix="/users",
    tags=["Users"]
)

templates = Jinja2Templates(directory="app/templates")

# ---------------- Dependencies ----------------

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]
bcrypt_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ---------------- Pydantic Schemas ----------------

class UserVerify(BaseModel):
    password: str 
    new_password: str = Field(min_length=6, max_length=72)

# ---------------- Routes ----------------

# 1. Get All Users (Admin/Debug tool)
@router.get("/all", status_code=status.HTTP_200_OK)
def get_all_users(user: user_dependency,db: db_dependency):
    if user is not None and user.get("is_admin") != 1:
        raise HTTPException(status_code=403, detail="Admin access required")
    users = db.query(User).all()
    return {"users": users}

# 2. Read current logged-in user profile
@router.get("/", status_code=status.HTTP_200_OK)
def read_current_user(user: user_dependency, db: db_dependency):
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")
    
    # Matching your schema's 'ID' column 
    user_model = db.query(User).filter(User.ID == user.get("id")).first()
    
    if user_model is None:
        raise HTTPException(status_code=404, detail="User not found")
        
    return user_model

# 3. Change Password
@router.put("/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    user: user_dependency,
    db: db_dependency,
    user_verification: UserVerify
):
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")
    
    db_user = db.query(User).filter(User.ID == user.get("id")).first()
    
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    # Verify current password
    if not bcrypt_context.verify(user_verification.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect current password")
    
    # Update with new hashed password
    db_user.hashed_password = bcrypt_context.hash(user_verification.new_password[:72])
    
    db.add(db_user)
    db.commit()

# 4. Update Phone Number
@router.put("/phoneNumber/{phone_number}", status_code=status.HTTP_204_NO_CONTENT)
def change_phone_number(
    user: user_dependency,
    db: db_dependency,
    phone_number: str 
):
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")
    
    db_user = db.query(User).filter(User.ID == user.get("id")).first()
    
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    # Matching your schema's 'PhoneNumber' column 
    db_user.PhoneNumber = phone_number
    
    db.add(db_user)
    db.commit()


# 5. Get user's group admin status
@router.get("/group-admin/status", status_code=status.HTTP_200_OK)
def get_group_admin_status(
    user: user_dependency,
    db: db_dependency
):
    """Check if current user is a group admin."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")
    
    db_user = db.query(User).filter(User.ID == user.get("id")).first()
    
    if db_user is None:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "user_id": db_user.ID,
        "username": db_user.Username,
        "is_group_admin": db_user.IsGroupAdmin,
        "is_system_admin": db_user.ISAdmin
    }


# 6. Get all groups where user is admin
@router.get("/group-admin/groups", status_code=status.HTTP_200_OK)
def get_user_admin_groups(
    user: user_dependency,
    db: db_dependency
):
    """Get all groups where the current user is the group admin."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")
    
    groups = db.query(Group).filter(Group.GroupAdminID == user.get("id")).all()
    
    return {
        "user_id": user.get("id"),
        "admin_groups": [
            {
                "group_id": group.GroupID,
                "group_name": group.GroupName,
                "member_count": group.MemberCount
            }
            for group in groups
        ],
        "total_groups_admin": len(groups)
    }
# Server-rendered profile page
@router.get("/profile", response_class=HTMLResponse, include_in_schema=False)
def profile_page(request: Request, user: user_dependency, db: db_dependency):
    try:
        if user is None:
            raise HTTPException(status_code=401, detail="Authentication Failed")
        db_user = db.query(User).filter(User.ID == user.get("id")).first()
        if db_user is None:
            raise HTTPException(status_code=404, detail="User not found")

        badge_rows = db.execute(text(
            "SELECT b.BadgeID, b.Name, b.Description "
            "FROM Earns e "
            "JOIN Badge b ON e.BadgeID = b.BadgeID "
            "WHERE e.ID = :user_id "
            "ORDER BY b.BadgeID"
        ), {"user_id": db_user.ID}).mappings().all()

        badge_list_html = ""
        if badge_rows:
            for badge in badge_rows:
                badge_list_html += f'<li><strong>{badge.Name}</strong> — {badge.Description}</li>'
        else:
            badge_list_html = '<li>No earned badges yet.</li>'

        # Build HTML response manually
        phone = db_user.PhoneNumber or ""
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Disconnect – Profile</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    :root {{
      --sky: #7dd3ed; --sky-dark: #4ab0d8; --sky-btn: #3ab5c8; --white: #ffffff; --surface: #eef7fb; --card-bg: #f4fafd;
      --border: #d6eef7; --text-dark: #1a2a30; --text-muted: #6b8fa0; --sidebar-w: 195px;
    }}
    body {{ font-family: 'DM Sans', sans-serif; background: var(--surface); color: var(--text-dark); min-height: 100vh; display: flex; }}
    .sidebar-left {{ width: var(--sidebar-w); background: var(--sky); padding: 1.5rem; display: flex; flex-direction: column; height: 100vh; position: sticky; top: 0; }}
    .brand img {{ width: 175px; }}
    .nav-menu {{ display: flex; flex-direction: column; gap: 0.25rem; margin-top: 1rem; }}
    .nav-item {{ display: flex; align-items: center; gap: .6rem; padding: .6rem .8rem; border-radius: 10px; color: var(--text-dark); text-decoration: none; font-weight: 600; }}
    .nav-item.active {{ background: rgba(255,255,255,.45); }}
    .main-content {{ flex: 1; padding: 2rem; overflow: auto; max-width: 600px; }}
    .page-title {{ font-size: 1.8rem; margin-bottom: 1rem; }}
    .section-card {{ background: var(--card-bg); border-radius: 16px; overflow: hidden; box-shadow: 0 2px 12px rgba(58,181,200,0.10); margin-bottom: 1.5rem; }}
    .section-card-header {{ background: var(--sky-dark); padding: 1rem 1.5rem; }}
    .section-card-header h2 {{ color: var(--white); font-size: 1.15rem; font-weight: 700; }}
    .form-content {{ background: var(--white); padding: 1.5rem; }}
    .form-group {{ margin-bottom: 1.25rem; }}
    label {{ display: block; font-weight: 600; margin-bottom: 0.5rem; font-size: 0.9rem; }}
    input {{ width: 100%; padding: 0.75rem; border: 1px solid var(--border); border-radius: 8px; font-family: 'DM Sans'; font-size: 0.95rem; }}
    input:focus {{ outline: none; border-color: var(--sky-dark); box-shadow: 0 0 0 3px rgba(74,176,216,0.1); }}
    .disabled {{ background: var(--surface); cursor: default; color: var(--text-muted); }}
    .form-actions {{ display: flex; justify-content: flex-end; gap: 0.75rem; margin-top: 1.5rem; }}
    button {{ padding: 0.75rem 1.5rem; border: none; border-radius: 8px; font-family: 'DM Sans'; font-weight: 700; cursor: pointer; }}
    .btn-primary {{ background: var(--sky-btn); color: var(--white); }}
    .btn-primary:hover {{ background: #1e9bbf; }}
    .btn-secondary {{ background: var(--border); color: var(--text-dark); }}
    .btn-secondary:hover {{ background: #c8e8f5; }}
    .alert {{ padding: 0.85rem; border-radius: 8px; margin-bottom: 1rem; font-size: 0.9rem; }}
    .alert-success {{ background: #d1fae5; color: #065f46; }}
    .alert-error {{ background: #fee2e2; color: #991b1b; }}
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
      <a href="/reports/leaderboard-page" class="nav-item">Leaderboard</a>
      <a href="/users/profile" class="nav-item active">Profile</a>
      <a href="/auth/logout" class="nav-item" style="margin-top:auto;color:#e53e3e;">Logout</a>
    </nav>
  </aside>

  <main class="main-content">
    <h1 class="page-title">Profile</h1>
    <div id="alertContainer"></div>

    <div class="section-card">
      <div class="section-card-header"><h2>👤 Account Information</h2></div>
      <div class="form-content">
        <div class="form-group">
          <label>Username</label>
          <input type="text" class="disabled" value="{db_user.Username}" disabled>
        </div>
        <div class="form-group">
          <label>Email</label>
          <input type="email" class="disabled" value="{db_user.Email}" disabled>
        </div>
        <div class="form-group">
          <label for="phoneInput">Phone Number</label>
          <input type="text" id="phoneInput" value="{phone}" placeholder="Enter phone number">
        </div>
        <div class="form-group">
          <label>Collected Badges</label>
          <div style="background:#fff;border:1px solid var(--border);border-radius:12px;padding:1rem;">
            <ul style="margin:0;padding-left:1.25rem;color:var(--text-dark);">{badge_list_html}</ul>
          </div>
        </div>
        <div class="form-actions">
          <button class="btn-secondary" onclick="document.getElementById('phoneInput').value=''">Clear</button>
          <button class="btn-primary" onclick="savePhone()">Save Phone</button>
        </div>
      </div>
    </div>

    <div class="section-card">
      <div class="section-card-header"><h2>🔐 Change Password</h2></div>
      <div class="form-content">
        <div class="form-group">
          <label for="currentPassword">Current Password</label>
          <input type="password" id="currentPassword" placeholder="Enter current password">
        </div>
        <div class="form-group">
          <label for="newPassword">New Password</label>
          <input type="password" id="newPassword" placeholder="Enter new password (min. 6 characters)">
        </div>
        <div class="form-group">
          <label for="confirmPassword">Confirm New Password</label>
          <input type="password" id="confirmPassword" placeholder="Confirm new password">
        </div>
        <div class="form-actions">
          <button class="btn-secondary" onclick="clearPw()">Clear</button>
          <button class="btn-primary" onclick="changePassword()">Change Password</button>
        </div>
      </div>
    </div>
  </main>

  <script>
    function showAlert(msg, type) {{
      const div = document.createElement('div');
      div.className = 'alert alert-' + type;
      div.textContent = msg;
      document.getElementById('alertContainer').innerHTML = '';
      document.getElementById('alertContainer').appendChild(div);
      setTimeout(() => div.remove(), 5000);
    }}
    async function savePhone() {{
      const phone = document.getElementById('phoneInput').value.trim();
      if (!phone) {{ showAlert('Enter phone number', 'error'); return; }}
      try {{
        const res = await fetch(`/users/phoneNumber/${{encodeURIComponent(phone)}}`, {{ method: 'PUT' }});
        if (res.ok || res.status === 204) {{ showAlert('Phone saved!', 'success'); setTimeout(() => location.reload(), 1500); }}
        else {{ const data = await res.json(); showAlert(data.detail || 'Failed', 'error'); }}
      }} catch(e) {{ showAlert('Error', 'error'); }}
    }}
    function clearPw() {{
      document.getElementById('currentPassword').value = '';
      document.getElementById('newPassword').value = '';
      document.getElementById('confirmPassword').value = '';
    }}
    async function changePassword() {{
      const curr = document.getElementById('currentPassword').value;
      const nw = document.getElementById('newPassword').value;
      const conf = document.getElementById('confirmPassword').value;
      if (!curr || !nw || !conf) {{ showAlert('Fill all fields', 'error'); return; }}
      if (nw.length < 6) {{ showAlert('Min 6 characters', 'error'); return; }}
      if (nw !== conf) {{ showAlert('Passwords don\\'t match', 'error'); return; }}
      try {{
        const res = await fetch('/users/change-password', {{ method: 'PUT', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{ password: curr, new_password: nw }}) }});
        if (res.ok || res.status === 204) {{ showAlert('Password changed!', 'success'); clearPw(); setTimeout(() => location.reload(), 1500); }}
        else {{ const data = await res.json(); showAlert(data.detail || 'Failed', 'error'); }}
      }} catch(e) {{ showAlert('Error', 'error'); }}
    }}
  </script>
</body>
</html>"""
        return HTMLResponse(content=html, status_code=200)
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


# 7. Check if user is admin of specific group
@router.get("/group-admin/check/{group_id}", status_code=status.HTTP_200_OK)
def check_group_admin(
    group_id: int,
    user: user_dependency,
    db: db_dependency
):
    """Check if current user is admin of a specific group."""
    if user is None:
        raise HTTPException(status_code=401, detail="Authentication Failed")
    
    group = db.query(Group).filter(Group.GroupID == group_id).first()
    
    if group is None:
        raise HTTPException(status_code=404, detail="Group not found")

    is_admin = group.GroupAdminID == user.get("id")
    
    return {
        "user_id": user.get("id"),
        "group_id": group_id,
        "is_group_admin": is_admin,
        "group_name": group.GroupName
    }